#!/usr/bin/env python
"""MeMo의 평가 코드가 "묻는 모델"로 Claude를 부를 수 있게 해 주는 작은 서버.

평가 코드는 묻는 모델을 OpenAI 형식의 주소(localhost의 /v1/chat/completions)로 부른다. 이 서버가 그 요청을 받아
Anthropic의 공식 SDK로 Claude에 넘기고, 답을 같은 형식으로 돌려준다.

논문의 묻는 모델은 Qwen2.5-32B다. 이 서버로 돌린 행은 논문의 조건이 아니고, 빨리 돌려 보는 용도의 다른 조건이다.
달라지는 것: 묻는 모델, 그리고 평가 코드가 주는 temperature와 top_p를 보내지 않는다(이 모델은 기본값이 아닌 값을 받지 않는다).
생각(thinking)은 모델의 기본값대로 켜져 있고, 생각에 쓰는 token이 max_tokens에 들어가므로 요청이 준 값에 여유를 더해 보낸다.

요청을 넘기는 방식이 둘이다.
  바로 보내기 (기본)     : 요청마다 Messages API를 부른다. 이 계정은 동시에 25개쯤만 받아 준다(12월 1일에 잰 값). 그보다 많이 몰리면 429가 난다.
  묶어 보내기 (--batch)  : --window초 동안 들어온 요청을 모아 Message Batches API로 한 번에 보내고, 끝나면 결과를 나눠 준다.
                           동시 요청 한도에 걸리지 않고 값이 절반이다. 묶음 하나가 돌아오는 데 1분 반에서 2분쯤 걸리므로(50개와 500개가 비슷했다)
                           평가 코드의 120초 제한을 늘린 사본(..._longtimeout.py)과 같이 쓴다.

쓴 token과 어림한 비용을 파일에 쌓고, --budget(달러)을 넘으면 그 뒤의 요청은 402로 거절한다.

사용 (venv_memo의 python으로, .env의 ANTHROPIC_API_KEY를 환경에 올린 뒤):
  python serve_claude_lm.py --port 4225 --budget 10 [--batch --window 12]
  curl -s localhost:4225/stats
"""
import argparse, itertools, json, os, re, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import anthropic
from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
from anthropic.types.messages.batch_create_params import Request

PRICE = {"claude-haiku-5-5": (0.10, 0.50), "claude-sonnet-5-5": (2.00, 10.00), "claude-opus-5-5": (4.00, 20.00)}   # 달러 / 100만 token (2026-11-03에 확인된 가격표). 묶어 보내면 절반
LOCK = threading.Lock()
STATS = {"requests": 0, "ok": 0, "errors": 0, "refusals": 0, "truncated": 0, "rejected_budget": 0, "input_tokens": 0, "output_tokens": 0, "cost": 0.0,
         "json_fixed": 0, "batches": 0, "batch_requests": 0, "batch_sec_sum": 0.0, "batch_sec_max": 0.0}
PENDING = []          # 묶어 보내기에서, 아직 보내지 않은 요청
IDS = itertools.count()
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
        STATS["json_fixed"] += 1
    return json.dumps(obj, ensure_ascii=False)


def account(msg):
    """쓴 token을 더하고 답의 글을 돌려준다."""
    text = normalize_json("".join(b.text for b in msg.content if b.type == "text"))
    pi, po = PRICE[ARGS.model]
    k = 0.5 if ARGS.batch else 1.0
    with LOCK:
        STATS["ok"] += 1
        STATS["input_tokens"] += msg.usage.input_tokens
        STATS["output_tokens"] += msg.usage.output_tokens
        STATS["cost"] += k * (msg.usage.input_tokens / 1e6 * pi + msg.usage.output_tokens / 1e6 * po)
        STATS["refusals"] += int(msg.stop_reason == "refusal")
        STATS["truncated"] += int(msg.stop_reason == "max_tokens")
        if STATS["ok"] % 50 == 0:
            save()
    return text


def run_batch(items):
    """모아 둔 요청을 묶음 하나로 보내고, 끝날 때까지 기다렸다가 결과를 요청마다 돌려준다."""
    t0 = time.time()
    try:
        b = CLIENT.messages.batches.create(requests=[Request(custom_id=it["id"], params=MessageCreateParamsNonStreaming(**it["kwargs"])) for it in items])
    except (anthropic.APIStatusError, anthropic.APIConnectionError) as e:
        for it in items:
            it["error"] = (503, f"batch create failed: {e}")
            it["event"].set()
        with LOCK:
            STATS["errors"] += len(items)
        return
    while True:
        time.sleep(4)
        try:
            b = CLIENT.messages.batches.retrieve(b.id)
        except (anthropic.APIStatusError, anthropic.APIConnectionError):
            continue   # 잠깐의 오류는 다음에 다시 묻는다
        if b.processing_status == "ended":
            break
    by = {it["id"]: it for it in items}
    for r in CLIENT.messages.batches.results(b.id):
        it = by.pop(r.custom_id, None)   # 결과는 보낸 순서로 오지 않는다. custom_id로 맞춘다
        if it is None:
            continue
        if r.result.type == "succeeded":
            it["msg"] = r.result.message
        else:
            it["error"] = (500, f"batch result {r.result.type}")
        it["event"].set()
    for it in by.values():
        it["error"] = (500, "batch 결과에 없다")
        it["event"].set()
    dt = time.time() - t0
    with LOCK:
        STATS["batches"] += 1
        STATS["batch_requests"] += len(items)
        STATS["batch_sec_sum"] += dt
        STATS["batch_sec_max"] = max(STATS["batch_sec_max"], dt)
    print(f"batch {b.id}: 요청 {len(items)}개, {dt:.0f}초, {b.request_counts}", flush=True)


def flusher():
    while True:
        time.sleep(ARGS.window)
        with LOCK:
            items = PENDING[:ARGS.max_batch]
            del PENDING[:ARGS.max_batch]
        if items:
            threading.Thread(target=run_batch, args=(items,), daemon=True).start()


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
                self._send(dict(STATS, pending=len(PENDING), budget=ARGS.budget, model=ARGS.model, thinking=ARGS.thinking, batch=ARGS.batch))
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
        if ARGS.batch:
            it = {"id": f"r{next(IDS)}", "kwargs": kwargs, "event": threading.Event()}
            with LOCK:
                PENDING.append(it)
            it["event"].wait()
            if "error" in it:
                with LOCK:
                    STATS["errors"] += 1
                return self._send({"error": {"message": it["error"][1], "code": it["error"][0]}}, it["error"][0])
            msg = it["msg"]
        else:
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
        text = account(msg)
        finish = "length" if msg.stop_reason == "max_tokens" else "stop"
        self._send({"id": msg.id, "object": "chat.completion", "created": int(time.time()), "model": ARGS.model,
                    "choices": [{"index": 0, "message": {"role": "assistant", "content": text}, "finish_reason": finish}],
                    "usage": {"prompt_tokens": msg.usage.input_tokens, "completion_tokens": msg.usage.output_tokens,
                              "total_tokens": msg.usage.input_tokens + msg.usage.output_tokens}})

    def log_message(self, *a):
        pass


class Server(ThreadingHTTPServer):
    request_queue_size = 4096   # 문항 수백 개가 한꺼번에 붙는다
    daemon_threads = True


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=4225)
    ap.add_argument("--model", default="claude-haiku-5-5", choices=sorted(PRICE))
    ap.add_argument("--effort", default="medium")            # claude-haiku-5-5의 기본값
    ap.add_argument("--think_room", type=int, default=4096)   # 생각에 쓸 token의 여유
    ap.add_argument("--thinking", default="adaptive", choices=["adaptive", "disabled"])   # disabled: 생각을 끈다
    ap.add_argument("--budget", type=float, required=True)    # 달러. 넘으면 요청을 거절한다
    ap.add_argument("--concurrency", type=int, default=20)    # 바로 보내기에서 동시에 보낼 요청 수. 이 계정의 한도가 25개쯤이다
    ap.add_argument("--batch", action="store_true")           # 요청을 모아 Message Batches API로 보낸다
    ap.add_argument("--window", type=float, default=12.0)     # 묶어 보내기에서 요청을 모으는 시간(초)
    ap.add_argument("--max_batch", type=int, default=20000)   # 묶음 하나에 넣을 요청 수의 한도 (API의 한도는 10만 개 또는 256MB)
    ap.add_argument("--usage_file", default="/data/minjun_dev/Introduction_LLM/Correctable-Memory-as-a-Model/runs/exp14/claude_lm_usage.json")
    ARGS = ap.parse_args()
    if os.path.exists(ARGS.usage_file):   # 앞 실행에서 쓴 것에 이어서 센다
        STATS.update(json.load(open(ARGS.usage_file)))
    CLIENT = anthropic.Anthropic(max_retries=6, timeout=100.0)
    GATE = threading.BoundedSemaphore(ARGS.concurrency)
    if ARGS.batch:
        threading.Thread(target=flusher, daemon=True).start()
    print("serving", ARGS.model, "thinking", ARGS.thinking, "batch", ARGS.batch, "on", ARGS.port, "budget", ARGS.budget, "spent so far", round(STATS["cost"], 3), flush=True)
    srv = Server(("localhost", ARGS.port), Handler)
    try:
        srv.serve_forever()
    finally:
        save()
