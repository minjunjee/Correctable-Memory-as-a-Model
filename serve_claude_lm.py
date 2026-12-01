#!/usr/bin/env python
"""MeMo의 평가 코드가 "묻는 모델"로 Claude를 부를 수 있게 해 주는 작은 서버.

평가 코드는 묻는 모델을 OpenAI 형식의 주소(localhost의 /v1/chat/completions)로 부른다. 이 서버가 그 요청을 받아
Anthropic의 공식 SDK로 Claude에 넘기고, 답을 같은 형식으로 돌려준다. 평가 코드는 고치지 않는다.

논문의 묻는 모델은 Qwen2.5-32B다. 이 서버로 돌린 행은 논문의 조건이 아니고, 빨리 돌려 보는 용도의 다른 조건이다.
달라지는 것: 묻는 모델, 그리고 평가 코드가 주는 temperature와 top_p를 보내지 않는다(이 모델은 기본값이 아닌 값을 받지 않는다).
생각(thinking)은 모델의 기본값대로 켜져 있고, 생각에 쓰는 token이 max_tokens에 들어가므로 요청이 준 값에 여유를 더해 보낸다.

쓴 token과 어림한 비용을 파일에 쌓고, --budget(달러)을 넘으면 그 뒤의 요청은 402로 거절한다.

사용 (venv_memo의 python으로, .env의 ANTHROPIC_API_KEY를 환경에 올린 뒤):
  python serve_claude_lm.py --port 4225 --budget 10
  curl -s localhost:4225/stats
"""
import argparse, json, os, re, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import anthropic

PRICE = {"claude-haiku-5-5": (0.10, 0.50), "claude-sonnet-5-5": (2.00, 10.00), "claude-opus-5-5": (4.00, 20.00)}   # 달러 / 100만 token (2026-11-03에 확인된 가격표)
LOCK = threading.Lock()
STATS = {"requests": 0, "ok": 0, "errors": 0, "refusals": 0, "truncated": 0, "rejected_budget": 0, "input_tokens": 0, "output_tokens": 0, "cost": 0.0}
ARGS = None
CLIENT = None
GATE = None


def save():
    tmp = ARGS.usage_file + ".tmp"
    json.dump(STATS, open(tmp, "w"), indent=1)
    os.replace(tmp, ARGS.usage_file)


def normalize_json(text):
    """답이 JSON인데 문자열 안에 줄바꿈 같은 제어 문자가 그대로 들어 있으면, 내용은 그대로 두고 올바른 JSON으로 다시 적는다.
    평가 코드는 그런 답을 읽지 못해 그 문항을 처음부터 다시 돌린다. 그 밖의 답은 건드리지 않는다."""
    t = text.strip()
    if t.startswith("```"):
        t = re.sub(r"^```(?:json)?\s*", "", t)
        t = re.sub(r"\s*```$", "", t).strip()
    try:
        json.loads(t)
        return text
    except Exception:
        pass
    try:
        obj = json.loads(t, strict=False)
    except Exception:
        return text
    with LOCK:
        STATS["json_fixed"] = STATS.get("json_fixed", 0) + 1
    return json.dumps(obj, ensure_ascii=False)


class Handler(BaseHTTPRequestHandler):
    def _send(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.rstrip("/")
        if path == "/v1/models":
            self._send({"object": "list", "data": [{"id": ARGS.model, "object": "model", "owned_by": "anthropic"}]})
        elif path == "/stats":
            with LOCK:
                self._send(dict(STATS, budget=ARGS.budget, model=ARGS.model, thinking=ARGS.thinking))
        else:
            self._send({"error": {"message": "not found"}}, 404)

    def do_POST(self):
        if not self.path.rstrip("/").endswith("/chat/completions"):
            return self._send({"error": {"message": "not found"}}, 404)
        req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        with LOCK:
            STATS["requests"] += 1
            over = STATS["cost"] >= ARGS.budget
            if over:
                STATS["rejected_budget"] += 1
        if over:
            return self._send({"error": {"message": f"BUDGET_EXCEEDED: 정해 둔 금액 ${ARGS.budget}을 넘어 요청을 받지 않는다", "code": 402}}, 402)
        if req.get("stream"):
            return self._send({"error": {"message": "stream은 받지 않는다"}}, 400)
        system = "\n\n".join(str(m.get("content", "")) for m in req.get("messages", []) if m.get("role") == "system")
        messages = [{"role": m["role"], "content": m["content"]} for m in req.get("messages", []) if m.get("role") in ("user", "assistant")]
        kwargs = {"model": ARGS.model, "max_tokens": int(req.get("max_tokens") or 4096) + (ARGS.think_room if ARGS.thinking == "adaptive" else 0),
                  "output_config": {"effort": ARGS.effort}, "messages": messages}
        if ARGS.thinking == "disabled":
            kwargs["thinking"] = {"type": "disabled"}
        if system:
            kwargs["system"] = system
        try:
            with GATE:
                msg = CLIENT.messages.create(**kwargs)
        except anthropic.RateLimitError as e:
            with LOCK:
                STATS["errors"] += 1
            return self._send({"error": {"message": f"rate limit: {e.message}", "code": 429}}, 429)
        except anthropic.APIStatusError as e:
            with LOCK:
                STATS["errors"] += 1
            return self._send({"error": {"message": f"anthropic {e.status_code}: {e.message}", "code": e.status_code}}, e.status_code if 400 <= e.status_code < 600 else 500)
        except anthropic.APIConnectionError as e:
            with LOCK:
                STATS["errors"] += 1
            return self._send({"error": {"message": f"connection: {e}", "code": 503}}, 503)
        text = normalize_json("".join(b.text for b in msg.content if b.type == "text"))
        pi, po = PRICE[ARGS.model]
        with LOCK:
            STATS["ok"] += 1
            STATS["input_tokens"] += msg.usage.input_tokens
            STATS["output_tokens"] += msg.usage.output_tokens
            STATS["cost"] = STATS["input_tokens"] / 1e6 * pi + STATS["output_tokens"] / 1e6 * po
            STATS["refusals"] += int(msg.stop_reason == "refusal")
            STATS["truncated"] += int(msg.stop_reason == "max_tokens")
            if STATS["ok"] % 50 == 0:
                save()
        finish = "length" if msg.stop_reason == "max_tokens" else "stop"
        self._send({"id": msg.id, "object": "chat.completion", "created": int(time.time()), "model": ARGS.model,
                    "choices": [{"index": 0, "message": {"role": "assistant", "content": text}, "finish_reason": finish}],
                    "usage": {"prompt_tokens": msg.usage.input_tokens, "completion_tokens": msg.usage.output_tokens,
                              "total_tokens": msg.usage.input_tokens + msg.usage.output_tokens}})

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=4225)
    ap.add_argument("--model", default="claude-haiku-5-5", choices=sorted(PRICE))
    ap.add_argument("--effort", default="medium")            # claude-haiku-5-5의 기본값
    ap.add_argument("--think_room", type=int, default=4096)   # 생각에 쓸 token의 여유
    ap.add_argument("--thinking", default="adaptive", choices=["adaptive", "disabled"])   # disabled: 생각을 끈다 (더 빠르고 싸다)
    ap.add_argument("--budget", type=float, required=True)    # 달러. 넘으면 요청을 거절한다
    ap.add_argument("--concurrency", type=int, default=64)
    ap.add_argument("--usage_file", default="/data/minjun_dev/Introduction_LLM/Correctable-Memory-as-a-Model/runs/exp14/claude_lm_usage.json")
    ARGS = ap.parse_args()
    if os.path.exists(ARGS.usage_file):   # 앞 실행에서 쓴 것에 이어서 센다
        STATS.update(json.load(open(ARGS.usage_file)))
    CLIENT = anthropic.Anthropic(max_retries=6, timeout=100.0)
    GATE = threading.BoundedSemaphore(ARGS.concurrency)
    print("serving", ARGS.model, "thinking", ARGS.thinking, "on", ARGS.port, "budget", ARGS.budget, "spent so far", round(STATS["cost"], 3), flush=True)
    srv = ThreadingHTTPServer(("localhost", ARGS.port), Handler)
    srv.daemon_threads = True
    try:
        srv.serve_forever()
    finally:
        save()
