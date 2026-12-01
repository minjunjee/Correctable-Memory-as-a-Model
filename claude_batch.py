#!/usr/bin/env python
"""요청 목록(jsonl)을 Message Batches API로 보내고, 끝날 때까지 기다렸다가 결과(jsonl)를 쓴다.
venv_memo의 python으로 돌린다(그 환경에 anthropic SDK가 있다). exp15_mquake.py가 묻는 모델의 한 걸음마다 부른다.
요청이 많으면 1,500개씩 나눠 묶음 여러 개를 한꺼번에 보낸다. 묶음 하나가 돌아오는 시간은 크기에 따라 늘어서(500개 106초, 3,000개 300초),
나눠 보내면 한 걸음이 빨리 끝난다.
입력 줄: {"id": ..., "params": <Messages API 인자>}   출력 줄: {"id": ..., "text": ..., "in": 입력 token, "out": 출력 token, "error": ...}
사용: python claude_batch.py <입력.jsonl> <출력.jsonl>
"""
import json, sys, time
import anthropic
from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
from anthropic.types.messages.batch_create_params import Request

CHUNK = 1500
src, dst = sys.argv[1], sys.argv[2]
rows = [json.loads(l) for l in open(src, encoding="utf-8")]
client = anthropic.Anthropic(max_retries=8)
ids = []
for s in range(0, len(rows), CHUNK):
    part = rows[s:s + CHUNK]
    b = client.messages.batches.create(requests=[Request(custom_id=r["id"], params=MessageCreateParamsNonStreaming(**r["params"])) for r in part])
    ids.append(b.id)
pending = set(ids)
while pending:
    time.sleep(5)
    for bid in list(pending):
        try:
            if client.messages.batches.retrieve(bid).processing_status == "ended":
                pending.discard(bid)
        except (anthropic.APIStatusError, anthropic.APIConnectionError):
            pass
out = {}
for bid in ids:
    for r in client.messages.batches.results(bid):
        if r.result.type == "succeeded":
            m = r.result.message
            out[r.custom_id] = {"id": r.custom_id, "text": "".join(x.text for x in m.content if x.type == "text"), "stop": m.stop_reason,
                                "in": m.usage.input_tokens, "out": m.usage.output_tokens}
        else:
            out[r.custom_id] = {"id": r.custom_id, "text": "", "error": r.result.type}
with open(dst, "w", encoding="utf-8") as f:
    for r in rows:
        f.write(json.dumps(out.get(r["id"], {"id": r["id"], "text": "", "error": "missing"}), ensure_ascii=False) + "\n")
