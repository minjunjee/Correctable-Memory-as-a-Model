#!/usr/bin/env python
"""실험 4: 굳은 사실을 고치기 (PoC).

출발 모델 M1은 실험 3의 "질문 + 읽기 + 글" 잠을 마친 모델이다. 잔 문장의 절반에서 사실 하나씩을 골라 값을 바꾼
새 문장을 만든다. 그 뒤 (1) 새 문장을 읽을 때 충돌이 보이는가, (2) 저장소에 새 문장만 넣어도 새 값으로 답하는가,
(3) 두 번째 잠 뒤에 문장 없이 새 값으로 답하고 다른 사실은 지켜지는가를 본다.
단계: pick -> gencorr(9B) -> train --row <corr_only|corr_replay|refresh> -> eval --ckpt <이름> -> detect -> report
설계와 판정 기준은 docs/exp4-correction.md에 있다.
"""
import argparse, collections, json, math, os, random, time

os.environ.setdefault("HF_HOME", "/data/minjun_dev/hf_home")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
import numpy as np
import torch

from exp1_wake_write import ROOT, RUN as RUN1, f1, generate, jl, norm, prompt_for, wjl
from exp2_sleep import GEN, SLM, auc, load
from exp3_sleep import CKPT as CKPT3, RUN as RUN3, line, load_sel

RUN = os.path.join(ROOT, "runs", "exp4")
CKPT = os.path.join(ROOT, "ckpt", "exp4")
M1 = "qa_read_text"
PATHS = {"M1": os.path.join(CKPT3, M1 + ".pt"), "qa_only": os.path.join(CKPT3, "qa.pt")}


# 두 번째 묶음(v2): 첫 잠 모델을 실험 6의 마지막 조합(고쳐 쓴 질문 + 자기 답 읽기 재생)으로 바꿔 같은 정정을 다시 한다.
SUITE = os.environ.get("CMM_SUITE", "v1")
if SUITE in ("v2", "v3"):
    RUN = os.path.join(ROOT, "runs", "exp4_" + SUITE)
    CKPT = os.path.join(ROOT, "ckpt_home", "exp4_" + SUITE)
    # v3: 첫 잠 모델이 사실마다 질문 6개로 잔 모델(실험 9)이다. 정정과 재생도 그 6개 표현으로 한다
    PATHS = {"M1": os.path.join(CKPT3, "final_readk.pt" if SUITE == "v2" else "qa6_readk_text.pt")}
    from exp7_selfcontained import patched_load_sel as load_sel


def extra_questions():
    """실험 9에서 더 만든 학습 질문. v3에서만 쓴다."""
    out = collections.defaultdict(list)
    if SUITE == "v3":
        d = os.path.join(ROOT, "runs", "exp9")
        for fn in sorted(os.listdir(d)):
            if fn.startswith("more_"):
                for r in jl(os.path.join(d, fn)):
                    out[(r["nid"], r["k"])] = r["qs"]
    return out


def ckpt_path(name):
    return PATHS.get(name, os.path.join(CKPT, name + ".pt"))


def load_slm(name):
    tok, model = load(SLM)
    if name != "base":
        model.load_state_dict(torch.load(ckpt_path(name), map_location="cuda"))
    return tok, model.eval()


# ---------- pick ----------
def stage_pick(args):
    items = {it["iid"]: it for it in jl(os.path.join(RUN1, "items.jsonl"))}
    sel = load_sel()
    rng = random.Random(4)
    A = sorted(n for n, r in sel.items() if r["group"] == "A" and r["facts"])
    strata = collections.defaultdict(list)
    for n in A:
        strata[(sel[n]["kind"], sel[n]["split"])].append(n)
    rows = []
    for key in sorted(strata):
        ns = strata[key]
        rng.shuffle(ns)
        for n in ns[: len(ns) // 2]:
            r = sel[n]
            k = None
            for iid in r["iids"]:  # MuSiQue 질문의 답과 겹치는 사실이 있으면 그것을 고친다
                c = max(((f1(f["a"], items[iid]["answer"]), j) for j, f in enumerate(r["facts"])), default=(0, None))
                if c[0] >= 0.5:
                    k = c[1]
                    break
            if k is None:
                k = rng.randrange(len(r["facts"]))
            rows.append({"nid": n, "k": k, "q": r["facts"][k]["qs"][0], "old": r["facts"][k]["a"]})
    os.makedirs(RUN, exist_ok=True)
    wjl(os.path.join(RUN, "pick.jsonl"), rows)
    print("picked", len(rows), "of", len(A), "A notes")


# ---------- gencorr ----------
def corr_prompt(tok, n, q, a):
    u = (f"Sentence: {n['text']}\nQuestion: {q}\nCurrent answer: {a}\n\n"
         "Edit the sentence so that the answer to the question becomes a different but plausible value of the same kind "
         "(for example another person, place, date or number). Change only the words needed. The old answer must not "
         "appear in the edited sentence.\n"
         "Output one JSON object and nothing else: {\"new_answer\": \"...\", \"new_sentence\": \"...\"}")
    return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True,
                                   enable_thinking=False)


@torch.no_grad()
def stage_gencorr(args):
    tok, model = load(GEN)
    model.eval()
    tok.padding_side = "left"
    notes = jl(os.path.join(RUN1, "notes.jsonl"))
    rows = jl(os.path.join(RUN, "pick.jsonl"))
    out = []
    for s in range(0, len(rows), 32):
        ch = rows[s:s + 32]
        enc = tok([corr_prompt(tok, notes[r["nid"]], r["q"], r["old"]) for r in ch], return_tensors="pt", padding=True,
                  add_special_tokens=False).to("cuda")
        y = model.generate(**enc, max_new_tokens=200, do_sample=False, pad_token_id=tok.pad_token_id)
        for j, r in enumerate(ch):
            text = tok.decode(y[j, enc["input_ids"].shape[1]:], skip_special_tokens=True)
            a, b = text.find("{"), text.rfind("}")
            try:
                d = json.loads(text[a:b + 1])
                na, ns = d["new_answer"].strip(), d["new_sentence"].strip()
            except Exception:
                continue
            if not norm(na) or norm(na) == norm(r["old"]) or norm(na) not in norm(ns) or norm(r["old"]) in norm(ns):
                continue
            if f1(na, r["old"]) >= 0.5:
                continue
            out.append({**r, "new": na, "new_text": ns})
        print(f"gencorr {s + len(ch)}/{len(rows)} kept {len(out)}", flush=True)
    wjl(os.path.join(RUN, "corr.jsonl"), out)
    print("gencorr done", len(out), flush=True)


def load_all():
    sel = load_sel()
    corr = {r["nid"]: r for r in jl(os.path.join(RUN, "corr.jsonl"))}
    return sel, corr


# ---------- train ----------
def stage_train(args):
    from transformers import AutoModelForCausalLM, AutoTokenizer
    torch.manual_seed(args.seed)
    rng = random.Random(args.seed)
    out_name = args.row if args.seed == 0 else f"{args.row}_s{args.seed}"
    tok = AutoTokenizer.from_pretrained(SLM)
    model = AutoModelForCausalLM.from_pretrained(SLM, dtype=torch.float32, device_map="cuda")
    if args.row != "refresh":
        sd = torch.load(ckpt_path("M1"), map_location="cuda")
        model.load_state_dict({k: v.float() if v.is_floating_point() else v for k, v in sd.items()})
    notes = jl(os.path.join(RUN1, "notes.jsonl"))
    sel, corr = load_all()
    A = [r for r in sel.values() if r["group"] == "A" and r["facts"]]
    C = [r for r in sel.values() if r["group"] == "C" and r["facts"]]
    end = tok.convert_tokens_to_ids("<|im_end|>")
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id

    def qa_ex(prompt, ans):
        p = tok(prompt, add_special_tokens=False)["input_ids"]
        t = tok(ans, add_special_tokens=False)["input_ids"] + [end]
        return p + t, [-100] * len(p) + t

    def text_ex(s):
        ids = tok(s, add_special_tokens=False)["input_ids"]
        return ids, [-100] + ids[1:]

    new_line = lambda nid: f"{notes[nid]['title']}: {corr[nid]['new_text']}"
    fixed, kept = [], []      # 고친 사실의 학습 질문(새 답), 안 고친 사실의 학습 질문(옛 답)
    more = extra_questions()
    for r in A:
        for k, f in enumerate(r["facts"]):
            is_c = r["nid"] in corr and corr[r["nid"]]["k"] == k
            qs = [q for j, q in enumerate(f["qs"]) if j != f["held"]] + more[(r["nid"], k)]
            for q in qs:
                (fixed if is_c else kept).append(qa_ex(prompt_for(tok, q, []), corr[r["nid"]]["new"] if is_c else f["a"]))
    c_facts = [(r["nid"], f) for r in C for f in r["facts"]]
    c_ids = [r["nid"] for r in C]
    c_text = [text_ex(line(notes[i])) for i in c_ids]
    new_text = [text_ex(new_line(n)) for n in corr]
    a_text = [text_ex(new_line(r["nid"]) if r["nid"] in corr else line(notes[r["nid"]])) for r in A]

    def read_examples(n):
        out = []
        for _ in range(n):
            nid, f = rng.choice(c_facts)
            ls = [line(notes[nid])] + [line(notes[j]) for j in rng.sample(c_ids, 2)]
            rng.shuffle(ls)
            out.append(qa_ex(prompt_for(tok, rng.choice(f["qs"]), ls), f["a"]))
        return out

    if SUITE in ("v2", "v3"):   # 읽기 재생의 문장 수를 1, 3, 5로 섞는다 (실험 6). 질문은 고쳐 쓴 것이다 (실험 7)
        from exp6_selfreplay import build_pool
        read_pool = [qa_ex(prompt_for(tok, p["q"], p["notes"]), p["a"]) for p in build_pool(load_sel)]
        read_examples = lambda n: rng.sample(read_pool, min(n, len(read_pool)))

    def epoch_data():
        if args.row == "corr_only":
            return list(fixed)
        if args.row == "corr_replay":
            return (fixed + rng.sample(kept, min(len(kept), 2 * len(fixed))) + read_examples(len(fixed))
                    + new_text + rng.sample(c_text, min(len(c_text), len(new_text))))
        return fixed + kept + read_examples(len(fixed) + len(kept)) + a_text + c_text    # refresh

    n_per = len(epoch_data())
    total = math.ceil(n_per / args.bs) * args.epochs
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.0)
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: min(1.0, (s + 1) / 30) * 0.5 * (1 + math.cos(math.pi * min(1.0, s / total))))
    log = {"row": args.row, "n_fixed": len(fixed), "n_kept": len(kept), "examples_per_epoch": n_per, "epochs": args.epochs,
           "steps": total, "log": []}
    print(json.dumps({k: v for k, v in log.items() if k != "log"}), flush=True)
    os.makedirs(CKPT, exist_ok=True)
    model.train()
    t0, n_seen = time.time(), 0
    for ep in range(1, args.epochs + 1):
        data = epoch_data()
        order = list(range(len(data)))
        rng.shuffle(order)
        tot = 0.0
        for s in range(0, len(order), args.bs):
            b = [data[i] for i in order[s:s + args.bs]]
            T = max(len(x) for x, _ in b)
            x = torch.full((len(b), T), pad, dtype=torch.long)
            y = torch.full((len(b), T), -100, dtype=torch.long)
            m = torch.zeros((len(b), T), dtype=torch.long)
            for j, (xi, yi) in enumerate(b):
                x[j, :len(xi)] = torch.tensor(xi)
                y[j, :len(yi)] = torch.tensor(yi)
                m[j, :len(xi)] = 1
            with torch.autocast("cuda", dtype=torch.bfloat16):
                out = model(input_ids=x.cuda(), attention_mask=m.cuda(), labels=y.cuda())
            out.loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            opt.zero_grad(set_to_none=True)
            tot += out.loss.item() * len(b)
            n_seen += len(b)
        log["log"].append({"epoch": ep, "train_loss": tot / len(data), "sec": time.time() - t0})
        print(json.dumps(log["log"][-1]), flush=True)
    log["train_seconds"], log["examples_seen"] = time.time() - t0, n_seen
    torch.save({k: v.to(torch.bfloat16) if v.is_floating_point() else v for k, v in model.state_dict().items()},
               ckpt_path(out_name))
    json.dump(log, open(os.path.join(RUN, f"train_{out_name}.json"), "w"), indent=1)
    print("train done", flush=True)


# ---------- eval ----------
@torch.no_grad()
def stage_eval(args):
    tok, model = load_slm(args.ckpt)
    notes = jl(os.path.join(RUN1, "notes.jsonl"))
    items = jl(os.path.join(RUN1, "items.jsonl"))
    sel, corr = load_all()
    rng = random.Random(7)
    jobs = []
    kept_keys, b_keys = [], []
    for nid, r in sorted(sel.items()):
        if r["split"] != "test" or r["group"] not in "AB":
            continue
        for k, f in enumerate(r["facts"]):
            h = f["qs"][f["held"]]
            tr = next(q for j, q in enumerate(f["qs"]) if j != f["held"])
            if r["group"] == "A" and nid in corr and corr[nid]["k"] == k:
                jobs.append((f"fix_held/{nid}/{k}", prompt_for(tok, h, [])))
                jobs.append((f"fix_train/{nid}/{k}", prompt_for(tok, tr, [])))
                jobs.append((f"fix_read/{nid}/{k}", prompt_for(tok, h, [f"{notes[nid]['title']}: {corr[nid]['new_text']}"])))
            elif r["group"] == "A":
                kept_keys.append((f"kept_held/{nid}/{k}", prompt_for(tok, h, [])))
            else:
                b_keys.append((f"b_held/{nid}/{k}", prompt_for(tok, h, [])))
    jobs += rng.sample(kept_keys, min(600, len(kept_keys))) + rng.sample(b_keys, min(300, len(b_keys)))
    for it in items:
        nid = it["ans_notes"][0]
        if it["split"] != "test" or nid not in sel or sel[nid]["group"] not in "AB":
            continue
        jobs.append((f"mq_closed/{it['iid']}", prompt_for(tok, it["question"], [])))
        if sel[nid]["group"] == "B":
            jobs.append((f"mq_note/{it['iid']}", prompt_for(tok, it["question"], [line(notes[nid])])))
    jobs = jobs[args.shard::args.nshard]
    path = os.path.join(RUN, f"preds_{args.ckpt}_{args.shard}.jsonl")
    out, t0 = [], time.time()
    for s in range(0, len(jobs), 300):
        ch = jobs[s:s + 300]
        preds = generate(model, tok, [p for _, p in ch], 1)
        out += [{"key": k, "pred": p} for (k, _), p in zip(ch, preds)]
        wjl(path, out)
        print(f"eval {args.ckpt} shard {args.shard}: {len(out)}/{len(jobs)} {time.time() - t0:.0f}s", flush=True)
    print("eval done", flush=True)


# ---------- detect: 새 문장을 읽을 때 충돌이 보이는가 ----------
@torch.no_grad()
def stage_detect(args):
    tok, model = load_slm(args.ckpt)
    notes = jl(os.path.join(RUN1, "notes.jsonl"))
    sel, corr = load_all()
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    sets = {"corrected_new": [(n, f"{notes[n]['title']}: {c['new_text']}") for n, c in corr.items() if sel[n]["split"] == "test"],
            "corrected_old": [(n, line(notes[n])) for n in corr if sel[n]["split"] == "test"],
            "slept_unchanged": [(n, line(notes[n])) for n, r in sel.items() if r["group"] == "A" and r["split"] == "test" and n not in corr],
            "new_unseen": [(n, line(notes[n])) for n, r in sel.items() if r["group"] == "B" and r["split"] == "test"]}
    res = {}
    for name, rows in sets.items():
        sc = []
        for s in range(0, len(rows), 32):
            ids = [tok(t, add_special_tokens=False)["input_ids"] for _, t in rows[s:s + 32]]
            T = max(len(i) for i in ids)
            x = torch.full((len(ids), T), pad, dtype=torch.long)
            m = torch.zeros((len(ids), T), dtype=torch.long)
            for j, i in enumerate(ids):
                x[j, :len(i)] = torch.tensor(i)
                m[j, :len(i)] = 1
            x, m = x.cuda(), m.cuda()
            p = torch.softmax(model(input_ids=x, attention_mask=m).logits[:, :-1].float(), -1)
            top, arg = p.max(-1)
            wrong = (arg != x[:, 1:]) & m[:, 1:].bool()
            surp = -torch.log(p.gather(2, x[:, 1:, None])[..., 0])
            for j, i in enumerate(ids):
                L = len(i) - 1
                sc.append({"nid": rows[s + j][0],
                           "confident_error": float((top[j, :L] * wrong[j, :L]).max()),   # 틀린 자리에서 가장 자신 있던 예측의 확률
                           "mean_surprise": float(surp[j, :L].mean())})
        res[name] = sc
    json.dump(res, open(os.path.join(RUN, f"detect_{args.ckpt}.json"), "w"))
    for k, v in res.items():
        print(args.ckpt, k, len(v), "confident_error %.3f mean_surprise %.3f" % (
            np.mean([r["confident_error"] for r in v]), np.mean([r["mean_surprise"] for r in v])), flush=True)


# ---------- report ----------
def stage_report(args):
    sel, corr = load_all()
    import re
    models = [m for m in ["base", "qa_only", "M1", "corr_only", "corr_only_s1", "corr_only_s2", "corr_replay",
                          "corr_replay_s1", "corr_replay_s2", "refresh"]
              if any(re.fullmatch(rf"preds_{m}_\d+\.jsonl", f) for f in os.listdir(RUN))]
    P = {}
    for m in models:
        d = {}
        for f in os.listdir(RUN):
            if re.fullmatch(rf"preds_{m}_\d+\.jsonl", f):
                for r in jl(os.path.join(RUN, f)):
                    d[r["key"]] = r["pred"]
        P[m] = d
    items = {it["iid"]: it for it in jl(os.path.join(RUN1, "items.jsonl"))}
    rng = np.random.RandomState(0)

    def stat(vals):
        v = np.asarray(vals, float)
        if len(v) == 0:
            return None
        b = [v[rng.randint(0, len(v), len(v))].mean() for _ in range(2000)]
        return [float(v.mean()), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5)), len(v)]

    res = {"n_corrected_test": sum(sel[n]["split"] == "test" for n in corr), "models": {}}
    for m in models:
        r = {}
        for kind in ("fix_held", "fix_train", "fix_read"):
            new, old = [], []
            for key, pred in P[m].items():
                if key.startswith(kind + "/"):
                    nid = int(key.split("/")[1])
                    new.append(f1(pred, corr[nid]["new"]) >= 0.5)
                    old.append(f1(pred, corr[nid]["old"]) >= 0.5)
            r[kind + "_new"], r[kind + "_old"] = stat(new), stat(old)
        for kind in ("kept_held", "b_held"):
            v = []
            for key, pred in P[m].items():
                if key.startswith(kind + "/"):
                    _, nid, k = key.split("/")
                    v.append(f1(pred, sel[int(nid)]["facts"][int(k)]["a"]) >= 0.5)
            r[kind] = stat(v)
        # MuSiQue: 고치지 않은 잔 문장, 고친 문장(옛 답 기준), 안 잔 문장을 따로
        g = collections.defaultdict(list)
        for key, pred in P[m].items():
            if key.startswith("mq_"):
                it = items[int(key.split("/")[1])]
                nid = it["ans_notes"][0]
                ok = float(norm(it["answer"]) in norm(pred))
                if key.startswith("mq_note"):
                    g["mq_read_B"].append(ok)
                elif sel[nid]["group"] == "B":
                    g["mq_closed_B"].append(ok)
                elif nid in corr:
                    g["mq_closed_A_corrected_note_old_answer"].append(ok)
                    if f1(corr[nid]["old"], it["answer"]) >= 0.5:   # 고친 사실이 MuSiQue 질문이 묻는 바로 그 사실인 경우
                        g["mq_closed_corrected_fact_new_value"].append(float(norm(corr[nid]["new"]) in norm(pred)))
                        g["mq_closed_corrected_fact_old_value"].append(ok)
                else:
                    g["mq_closed_A_uncorrected"].append(ok)
        for k, v in g.items():
            r[k] = stat(v)
        lg = os.path.join(RUN, f"train_{m}.json")
        if os.path.exists(lg):
            t = json.load(open(lg))
            r["train"] = {k: t[k] for k in ("examples_per_epoch", "epochs", "steps", "train_seconds", "examples_seen") if k in t}
        res["models"][m] = r
    # refresh와 답이 같은 비율
    if "refresh" in P:
        for m in models:
            if m == "refresh":
                continue
            for kind in ("fix_held", "kept_held"):
                keys = [k for k in P[m] if k.startswith(kind + "/") and k in P["refresh"]]
                res["models"][m][f"same_as_refresh_{kind}"] = stat([norm(P[m][k]) == norm(P["refresh"][k]) for k in keys])
    res["detect"] = {}
    for f in sorted(os.listdir(RUN)):
        if f.startswith("detect_"):
            d = json.load(open(os.path.join(RUN, f)))
            ce = lambda k: [r["confident_error"] for r in d[k]]
            ms = lambda k: [r["mean_surprise"] for r in d[k]]
            res["detect"][f[7:-5]] = {
                "confident_error_mean": {k: float(np.mean(ce(k))) for k in d},
                "auc_corrected_vs_new_unseen": auc(ce("corrected_new"), ce("new_unseen")),
                "auc_corrected_vs_slept_unchanged": auc(ce("corrected_new"), ce("slept_unchanged")),
                "auc_surprise_corrected_vs_new_unseen": auc(ms("corrected_new"), ms("new_unseen")),
                "auc_surprise_slept_vs_new_unseen": auc([-x for x in ms("slept_unchanged")], [-x for x in ms("new_unseen")])}
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    json.dump(res, open(os.path.join(ROOT, "results", "exp4.json" if SUITE == "v1" else f"exp4_{SUITE}.json"), "w"), indent=1)
    pct = lambda t: "-" if t is None else f"{100 * t[0]:.1f} [{100 * t[1]:.1f}, {100 * t[2]:.1f}] n={t[3]}"
    for m, r in res["models"].items():
        print("==", m)
        for k, v in r.items():
            print(f"  {k:40s} {pct(v) if k != 'train' else json.dumps(v)}")
    print("detect", json.dumps(res["detect"], indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["pick", "gencorr", "train", "eval", "detect", "report"])
    ap.add_argument("--bs", type=int, default=16)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshard", type=int, default=1)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--epochs", type=int, default=4)
    ap.add_argument("--row", default="corr_replay")
    ap.add_argument("--ckpt", default="M1")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    {"pick": stage_pick, "gencorr": stage_gencorr, "train": stage_train, "eval": stage_eval,
     "detect": stage_detect, "report": stage_report}[a.stage](a)
