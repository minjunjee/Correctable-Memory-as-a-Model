#!/usr/bin/env python
"""실험 14: 저장된 답 기록을 Claude로 채점한다.

MeMo의 채점(deepeval_utils.run_evaluation_multi_answer: DeepEval의 GEval, 채점 지시문 일곱 줄, 맞음/틀림만 매김)을 그대로 부르고,
채점 모델을 부르는 class 하나만 Claude용으로 바꿔 끼운다. 채점 지시문, 문항을 넣는 꼴, 요약을 만드는 방식은 MeMo의 평가 코드와 같다.

논문의 채점 모델은 Gemini-2.5-Flash-Lite다. 12월 1일 10:40 KST에 OpenRouter의 잔액이 떨어져 그것으로 채점할 수 없게 됐고,
사용자가 Claude Console의 key를 주어 Claude Haiku 5.5로 채점한다. 논문의 채점이 아니라 대신 쓰는 채점이다.
결과는 runs/exp14/repro_claude/ 에만 쓴다 (Gemini의 것은 repro/, 32B 임시 채점은 repro_local/).

채점 요청이 하나라도 실패하면 요약 파일을 남기지 않는다. MeMo의 코드는 실패한 요청을 0점으로 넘기는데, 그러면 점수가 조용히 내려간다.

사용 (venv_memo의 python으로, .env의 ANTHROPIC_API_KEY를 환경에 올린 뒤):
  python judge_claude.py <runs/exp14/repro_local 아래의 답 기록 .json> ...
  python judge_claude.py --limit 20 <답 기록>      # 앞의 20문항만 채점해 보고 결과는 쓰지 않는다
"""
import argparse, json, os, re, sys, time
from collections import defaultdict

D = "/data/minjun_dev/Introduction_LLM/Correctable-Memory-as-a-Model"
sys.path.insert(0, os.path.join(D, "third_party", "MeMo", "evaluation_pipeline"))
os.environ.setdefault("DEEPEVAL_TELEMETRY_OPT_OUT", "YES")

import anthropic
import deepeval_utils as du

MODEL = "claude-haiku-5-5"
PRICE_IN, PRICE_OUT = 0.10, 0.50   # 달러 / 100만 token. 2026-11-03에 확인된 가격표의 값 (입력 10만 token 이하일 때)
STATS = defaultdict(int)


class ClaudeJudge(du.DeepEvalBaseLLM):
    """MeMo의 HedgingVLLMJudge 자리에 끼우는 채점 모델. 받는 글(prompt)과 돌려주는 글의 꼴은 같다."""

    def __init__(self, client=None, model_name=None, num_hedges=1):
        self.client = anthropic.AsyncAnthropic(max_retries=8)   # 429와 5xx는 SDK가 다시 시도한다
        self.model_name = MODEL

    def load_model(self):
        return self.client

    def generate(self, prompt: str) -> str:
        return "Synchronous generation not implemented. Use async."

    async def a_generate(self, prompt: str) -> str:
        STATS["calls"] += 1
        try:
            # 생각은 기본값(adaptive)대로 켜 두고 effort는 이 모델의 기본값인 medium을 적어 둔다. 생각에 쓰는 token이 max_tokens에 들어가므로
            # MeMo의 512보다 넉넉히 준다. temperature와 top_p는 이 모델이 받지 않아 보내지 않는다.
            msg = await self.client.messages.create(
                model=MODEL, max_tokens=4096, output_config={"effort": "medium"},
                messages=[{"role": "user", "content": prompt}],
            )
        except anthropic.RateLimitError as e:
            STATS["errors"] += 1
            print(f"JUDGE_ERROR 요청 한도: {e.message}")
            return json.dumps({"score": 0, "reason": "JUDGE_ERROR rate limit"})
        except anthropic.APIStatusError as e:
            STATS["errors"] += 1
            print(f"JUDGE_ERROR API {e.status_code}: {e.message}")
            return json.dumps({"score": 0, "reason": f"JUDGE_ERROR api {e.status_code}"})
        except anthropic.APIConnectionError as e:
            STATS["errors"] += 1
            print(f"JUDGE_ERROR 연결: {e}")
            return json.dumps({"score": 0, "reason": "JUDGE_ERROR connection"})
        STATS["in"] += msg.usage.input_tokens
        STATS["out"] += msg.usage.output_tokens
        if msg.stop_reason == "refusal":
            STATS["refusals"] += 1
            STATS["errors"] += 1
            print("JUDGE_ERROR 거절")
            return json.dumps({"score": 0, "reason": "JUDGE_ERROR refusal"})
        text = "".join(b.text for b in msg.content if b.type == "text")
        if msg.stop_reason == "max_tokens" or not text.strip():
            STATS["errors"] += 1
            print(f"JUDGE_ERROR 답이 잘렸거나 비었다 (stop_reason {msg.stop_reason})")
            return json.dumps({"score": 0, "reason": "JUDGE_ERROR truncated or empty"})
        return du.parse_content_string(text, du.PromptSetting.SemanticSimilarity)   # MeMo와 같은 방식으로 JSON을 다듬는다

    def get_model_name(self):
        return MODEL


def judge(trace_path, limit):
    output = json.load(open(trace_path, encoding="utf-8"))
    output = [x for x in output if x is not None]
    if limit:
        output = output[:limit]
    # 아래는 MeMo의 eval_msq_trng_structured_multi_step.py에서 채점과 요약을 하는 부분과 같다
    question_to_no = {item["question"]: item.get("question_no", "") for item in output}
    # 최종 답이 빈 문항은 DeepEval이 받지 않아 채점 전체가 멈춘다. MeMo의 코드는 이 경우를 막지 않는다. "No answer"로 바꿔 넣어 틀린 것으로 채점되게 한다
    empty = sum(1 for item in output if not str(item.get("model_final_response") or "").strip())
    if empty:
        print(f"최종 답이 빈 문항 {empty}개를 'No answer'로 바꿔 채점한다", flush=True)
    data_pairs = [{"question": item["question"], "ans1": str(item.get("model_final_response") or "").strip() or "No answer", "ans2": item["groundtruth"]} for item in output]
    eval_results = du.run_evaluation_multi_answer(client=None, client_model_name=MODEL, data_pairs=data_pairs, run_id="eval-msq-multi-turn-v2")
    eval_output = []
    for res in eval_results:
        _, results = res
        for test_result in results:
            try:
                metric = test_result.metrics_data[0]
                eval_output.append({"question_no": question_to_no.get(test_result.input, ""), "score": metric.score, "input": test_result.input,
                                    "actual_output": test_result.actual_output, "expected_output": test_result.expected_output, "reason": metric.reason})
            except Exception as e:
                print(f"Warning: failed to extract metric for a test result: {e}")
        break
    hop_correct, hop_total = defaultdict(int), defaultdict(int)
    for entry in eval_output:
        m = re.match(r"(\d+hop)", str(entry.get("question_no", "")))
        hop = m.group(1) if m else "unknown"
        hop_total[hop] += 1
        hop_correct[hop] += int(entry.get("score", 0.0) == 1.0)
    total, correct = len(eval_output), sum(1 for e in eval_output if e.get("score", 0.0) == 1.0)
    return {"summary": {"total_evaluated": total, "total_correct": correct, "overall_accuracy": correct / total if total else 0.0,
                        "hop_accuracy": {h: {"correct": hop_correct[h], "total": hop_total[h], "accuracy": hop_correct[h] / hop_total[h]} for h in sorted(hop_total)},
                        "judge_model": MODEL},
            "logged_output": eval_output}, len(output)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("traces", nargs="+")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--same_dir", action="store_true")   # 요약을 답 기록과 같은 폴더에 쓴다 (Claude가 물은 행: runs/exp14/hk/)
    args = ap.parse_args()
    du.HedgingVLLMJudge = ClaudeJudge   # MeMo의 채점 함수가 만드는 채점 모델을 Claude용으로 바꿔 끼운다
    for path in args.traces:
        name = os.path.basename(os.path.dirname(path))
        tag = os.path.basename(path)[:-len(".json")]
        before = dict(STATS)
        t0 = time.time()
        out, n = judge(path, args.limit)
        d = {k: STATS[k] - before.get(k, 0) for k in ("calls", "errors", "in", "out")}
        cost = d["in"] / 1e6 * PRICE_IN + d["out"] / 1e6 * PRICE_OUT
        line = (f"{tag}: Claude Haiku 5.5 채점 {100 * out['summary']['overall_accuracy']:.1f}% ({out['summary']['total_correct']}/{out['summary']['total_evaluated']}) | "
                f"문항 {n}, 요청 {d['calls']}, 실패 {d['errors']}, 입력 {d['in']:,} token, 출력 {d['out']:,} token, 어림한 비용 ${cost:.3f}, {time.time() - t0:.0f}초")
        if args.limit:
            print("RESULT (시험, 저장하지 않음)", line, flush=True)
            loc = path[:-len(".json")] + "deepeval_summary.json"   # 같은 문항의 32B 임시 채점과 견줘 본다
            if os.path.exists(loc):
                L = {r["input"]: float(r["score"]) >= 0.5 for r in json.load(open(loc, encoding="utf-8"))["logged_output"]}
                both = [(float(r["score"]) >= 0.5, L[r["input"]]) for r in out["logged_output"] if r["input"] in L]
                print(f"RESULT   32B 임시 채점과 같은 판정 {sum(a == b for a, b in both)}/{len(both)}", flush=True)
            for r in out["logged_output"][:3]:
                print("RESULT   예:", r["score"], "|", str(r["actual_output"])[:70], "| 정답:", str(r["expected_output"])[:50], "| 이유:", str(r["reason"])[:110], flush=True)
            continue
        dst = os.path.dirname(path) if args.same_dir else os.path.join(D, "runs", "exp14", "repro_claude", name)
        os.makedirs(dst, exist_ok=True)
        if d["errors"] or out["summary"]["total_evaluated"] != n:
            print("RESULT 실패한 요청이 있어 요약을 남기지 않는다:", line, flush=True)
            continue
        json.dump(out, open(os.path.join(dst, tag + "deepeval_summary.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
        print("RESULT", line, flush=True)


if __name__ == "__main__":
    main()
