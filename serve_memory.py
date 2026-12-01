#!/usr/bin/env python
"""우리 기억 모델(Qwen3.5-0.8B)을 MeMo의 평가 코드가 부르는 주소로 답하게 하는 작은 서버.

MeMo의 평가 코드는 기억 모델을 OpenAI 형식(/v1/chat/completions)으로 부른다. vllm 0.10.2는 Qwen3.5를 받지 못해서,
같은 형식으로 답하는 서버를 표준 라이브러리로 만들었다. 요청은 잠깐 모아 한 batch로 생성한다.

평가 코드가 보내는 것: user 메시지 하나. 내용은 MeMo의 지시문으로 감싼 질문이다
  "Answer this question: {질문}\n\n    IMPORTANT: Only provide an answer if you are highly confident. ... Return Strict JSON: ..."
평가 코드는 돌아온 글을 그대로 묻는 모델에게 넘기고, 글에 "i don't know"가 들어 있으면 버린다.

방식(--mode)
  wrapper : 받은 메시지를 그대로 모델에 준다. MeMo가 자기 기억 모델을 쓰는 방식과 같다
  bare    : 감싼 글에서 질문만 꺼내 학습 때와 같은 모양(user = 질문)으로 준다
  hybrid  : 외운 답과, 저장소에서 문단을 찾아 읽은 답을 둘 다 만들고 --rule로 고른다. 읽는 모델은 학습 전의 0.8B다.
            reader_first는 읽은 답의 확신(첫 token의 log 확률)이 --tau_read 이상이면 읽은 답을, 아니면 외운 답을 쓴다.
            mem_first는 외운 답의 확신이 --tau 이상이면 외운 답을, 아니면 읽은 답을 쓴다. both는 둘을 다 돌려준다
  store   : 외운 것을 쓰지 않고 늘 저장소에서 찾아 읽는다
  read    : --ckpt의 모델이 질문마다 저장소에서 문단 --k개를 찾아 읽고 답한다. 읽도록 학습한 모델(exp14_train.py --subset reader)에 쓴다
  readfb  : read와 같되, 읽는 모델이 "I don't know"라고 하면 --mem_ckpt의 외운 모델이 문단 없이 답한다. 우리 방법이다

사용: CUDA_VISIBLE_DEVICES=<UUID> .venv/bin/python serve_memory.py --ckpt ckpt/exp14/<이름>_ep3.pt --mode wrapper --port 4224
"""
import argparse, json, os, queue, re, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

os.environ.setdefault("HF_HOME", "/data/minjun_dev/hf_home")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

import torch

from exp1_wake_write import ROOT, jl
from exp2_sleep import SLM

Q = queue.Queue()
RE_Q = re.compile(r"Answer this question:\s*(.*?)\n\s*\n\s*IMPORTANT:", re.S)
STATS = {"n": 0, "mem": 0, "read": 0, "idk": 0, "server_errors": 0, "t_last": 0.0}


def extract_question(content):
    m = RE_Q.search(content)
    return (m.group(1) if m else content).strip()


class Engine:
    def __init__(self, args):
        from transformers import AutoModelForCausalLM, AutoTokenizer
        self.args = args
        self.tok = AutoTokenizer.from_pretrained(SLM)
        self.tok.padding_side = "left"
        self.pad = self.tok.pad_token_id if self.tok.pad_token_id is not None else self.tok.eos_token_id
        self.end = self.tok.convert_tokens_to_ids("<|im_end|>")
        self.model = None
        if args.mode not in ("store", "idk"):
            self.model = AutoModelForCausalLM.from_pretrained(SLM, dtype=torch.bfloat16, device_map="cuda").eval()
            if args.ckpt != "base":
                self.model.load_state_dict(torch.load(args.ckpt, map_location="cuda"))
        self.reader = self.docs = self.bm = None
        self.mem = None
        if args.mode == "readfb":
            self.mem = AutoModelForCausalLM.from_pretrained(SLM, dtype=torch.bfloat16, device_map="cuda").eval()
            self.mem.load_state_dict(torch.load(args.mem_ckpt, map_location="cuda"))
        if args.mode in ("hybrid", "store", "read", "readfb"):
            from exp13_factcons import BM25
            if args.mode in ("hybrid", "store"):
                self.reader = AutoModelForCausalLM.from_pretrained(SLM, dtype=torch.bfloat16, device_map="cuda").eval()
            self.docs = [d["text"] for d in jl(os.path.join(ROOT, "runs", "exp14", "docs.jsonl"))]
            self.bm = BM25(self.docs)

    @torch.no_grad()
    def gen(self, model, prompts, temperature, max_new):
        """답과, 답의 첫 token에 준 확률의 log를 돌려준다."""
        enc = self.tok(prompts, return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
        kw = {"do_sample": True, "temperature": temperature, "top_p": 1.0} if temperature and temperature > 0 else {"do_sample": False}
        g = model.generate(**enc, max_new_tokens=max_new, pad_token_id=self.pad, eos_token_id=[self.end, self.tok.eos_token_id],
                           output_scores=True, return_dict_in_generate=True, **kw)   # <|im_end|>에서 멈추게 한다. 주지 않으면 답 뒤로 계속 쓴다
        seqs = g.sequences[:, enc["input_ids"].shape[1]:]
        lp = torch.stack([torch.log_softmax(sc.float(), -1).gather(1, seqs[:, t:t + 1]).squeeze(1) for t, sc in enumerate(g.scores)], 1)
        keep = (seqs != self.pad) & (seqs != self.tok.eos_token_id) & (seqs != self.end)
        keep[:, 0] = True
        mean = ((lp * keep).sum(1) / keep.sum(1)).tolist()
        conf = lp[:, 0].tolist() if self.args.conf == "first" else mean
        return [self.tok.decode(s, skip_special_tokens=True).strip() for s in seqs], conf

    def chat(self, content):
        return self.tok.apply_chat_template([{"role": "user", "content": content}], tokenize=False, add_generation_prompt=True)

    def read_prompt(self, q):
        idx = self.bm.top([q], self.args.k)[0].tolist()
        return self.chat("Notes:\n" + "\n".join(f"- {self.docs[i]}" for i in idx) + f"\n\nQuestion: {q}\nAnswer with a short phrase only.")

    def answer(self, contents, temperature, max_new):
        a = self.args
        max_new = min(max_new, a.max_new)
        if a.mode == "idk":   # 기억이 없는 경우의 기준선: 무엇을 물어도 모른다고 답한다. 묻는 모델이 혼자 아는 것만으로 답하게 된다
            return ["I don't know."] * len(contents)
        if a.mode == "wrapper":
            return self.gen(self.model, [self.chat(c) for c in contents], temperature, max_new)[0]
        qs = [extract_question(c) for c in contents]
        if a.mode == "bare":
            return self.gen(self.model, [self.chat(q) for q in qs], temperature, max_new)[0]
        if a.mode in ("read", "readfb"):
            from exp14_train import read_user
            top = self.bm.top(qs, a.k)
            ps = [self.chat(read_user([self.docs[i] for i in idx], q)) for q, idx in zip(qs, top.tolist())]
            out = []
            for s0 in range(0, len(ps), a.read_bs):   # 문단이 붙어 길어서 작은 묶음으로 나눈다
                out += self.gen(self.model, ps[s0:s0 + a.read_bs], temperature, max_new)[0]
            miss = [i for i, o in enumerate(out) if "don't know" in o.lower()] if a.mode == "readfb" else []
            if miss:   # 읽는 모델이 문단에서 답을 못 찾았다: 외운 모델이 답한다
                ans = self.gen(self.mem, [self.chat(contents[i] if a.fb_prompt == "wrapper" else qs[i]) for i in miss], temperature, max_new)[0]
                for i, x in zip(miss, ans):
                    out[i] = x
            STATS["read"] += len(out) - len(miss)
            STATS["mem"] += len(miss)
            return out
        out = [None] * len(qs)
        if a.mode == "store":
            ans, lp = self.gen(self.reader, [self.read_prompt(q) for q in qs], 0.0, 48)
            for i, (x, l) in enumerate(zip(ans, lp)):
                x = x.split("\n")[0].strip()
                out[i] = x if (l >= a.tau_read and x) else "I don't know"
            return out
        # hybrid: 외운 답과 읽은 답을 둘 다 만든 뒤 규칙으로 고른다
        mem, mlp = self.gen(self.model, [self.chat(c if a.mem_prompt == "wrapper" else q) for c, q in zip(contents, qs)], temperature, max_new)
        rd, rlp = self.gen(self.reader, [self.read_prompt(q) for q in qs], 0.0, 48)
        rd = [x.split("\n")[0].strip() for x in rd]
        for i in range(len(qs)):
            if a.rule == "both":
                out[i] = f"From memory: {mem[i]}\nFrom the stored documents: {rd[i]}"
                STATS["mem"] += 1
            elif a.rule == "reader_first":   # 읽은 답에 확신이 있으면 그것을, 아니면 외운 답을 쓴다
                if rlp[i] >= a.tau_read and rd[i]:
                    out[i] = rd[i]
                    STATS["read"] += 1
                else:
                    out[i] = mem[i]
                    STATS["mem"] += 1
            else:                             # mem_first: 외운 답에 확신이 있으면 그것을, 아니면 읽은 답을 쓴다
                if mlp[i] >= a.tau:
                    out[i] = mem[i]
                    STATS["mem"] += 1
                else:
                    out[i] = rd[i] or mem[i]
                    STATS["read"] += 1
        return out


def worker(engine, max_batch):
    while True:
        items = [Q.get()]
        t_end = time.time() + 0.03
        while len(items) < max_batch:
            try:
                items.append(Q.get(timeout=max(0.0, t_end - time.time())))
            except queue.Empty:
                break
        groups = {}
        for it in items:
            groups.setdefault((it["temperature"], it["max_tokens"]), []).append(it)
        for (temp, mx), group in groups.items():
            try:
                outs = engine.answer([g["content"] for g in group], temp, mx)
            except Exception as e:   # 한 batch가 실패해도 서버는 살아 있게 한다
                outs = [f"I don't know (server error: {type(e).__name__})"] * len(group)
                STATS["server_errors"] += len(group)
                print("SERVER_ERROR", type(e).__name__, str(e)[:200], flush=True)
                torch.cuda.empty_cache()
            for g, o in zip(group, outs):
                g["out"] = o
                g["event"].set()
        STATS["n"] += len(items)
        STATS["t_last"] = time.time()


class Handler(BaseHTTPRequestHandler):
    name = "mem_model"

    def _send(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.rstrip("/") == "/v1/models":
            self._send({"object": "list", "data": [{"id": self.name, "object": "model", "owned_by": "local"}]})
        elif self.path.rstrip("/") == "/stats":   # queue: 기다리는 요청 수, idle_for: 마지막으로 답한 뒤 지난 초. 요청이 쌓였는데 오래 답이 없으면 멈춘 것이다
            self._send(dict(STATS, queue=Q.qsize(), idle_for=round(time.time() - STATS["t_last"], 1) if STATS["t_last"] else None))
        else:
            self._send({"error": "not found"}, 404)

    def do_POST(self):
        if not self.path.rstrip("/").endswith("/chat/completions"):
            return self._send({"error": "not found"}, 404)
        req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        user = [m for m in req.get("messages", []) if m.get("role") == "user"]
        item = {"content": user[-1]["content"] if user else "", "temperature": float(req.get("temperature") or 0.0),
                "max_tokens": int(req.get("max_tokens") or 512), "event": threading.Event(), "out": ""}
        Q.put(item)
        item["event"].wait()
        self._send({"id": "chatcmpl-local", "object": "chat.completion", "created": int(time.time()), "model": self.name,
                    "choices": [{"index": 0, "message": {"role": "assistant", "content": item["out"]}, "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}})

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", default="base")
    ap.add_argument("--mode", default="wrapper", choices=["wrapper", "bare", "hybrid", "store", "read", "readfb", "idk"])
    ap.add_argument("--mem_ckpt", default="")   # readfb에서 읽는 모델이 모른다고 할 때 답할, 외운 모델
    ap.add_argument("--port", type=int, default=4224)
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--tau", type=float, default=-0.05)        # 외운 답의 첫 token 확률이 95%쯤보다 낮으면 저장소를 읽는다 (실험 8의 값)
    ap.add_argument("--tau_read", type=float, default=-0.36)   # 읽은 답을 믿을 문턱. 첫 token 확률 70%쯤
    ap.add_argument("--rule", default="reader_first", choices=["reader_first", "mem_first", "both"])
    ap.add_argument("--conf", default="first", choices=["first", "mean"])   # 확신을 답의 첫 token으로 볼지 답 전체의 평균으로 볼지
    ap.add_argument("--mem_prompt", default="wrapper", choices=["wrapper", "bare"])   # hybrid에서 외운 모델에 주는 글
    ap.add_argument("--fb_prompt", default="bare", choices=["bare", "wrapper"])   # readfb에서 외운 모델에 주는 글. wrapper는 MeMo의 지시문을 그대로 준다
    ap.add_argument("--max_new", type=int, default=128)
    ap.add_argument("--max_batch", type=int, default=32)
    ap.add_argument("--read_bs", type=int, default=8)   # 문단을 붙인 글을 한 번에 몇 개씩 넣을지. GPU를 혼자 쓸 때는 키워도 된다
    args = ap.parse_args()
    engine = Engine(args)
    threading.Thread(target=worker, args=(engine, args.max_batch), daemon=True).start()
    print("serving", args.mode, args.ckpt, "on", args.port, flush=True)
    class Server(ThreadingHTTPServer):
        request_queue_size = 2048   # 묻는 모델의 답이 묶음으로 돌아오면 요청 수백 개가 한꺼번에 붙는다
        daemon_threads = True
    Server(("localhost", args.port), Handler).serve_forever()
