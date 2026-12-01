"""실험 17 v3.14: 밀집 검색기 (Qwen3-Embedding-4B). BM25와 같은 쓰임새: DenseRet(store).top(queries, k) -> 문장 번호 (torch tensor).

문서는 그대로, 질문은 Qwen3-Embedding의 지시문 형식으로 넣고, 마지막 토큰의 은닉 상태를 정규화해 cosine으로 견준다.
한 프로세스 안에서 문장 임베딩을 문장 글자로 캐시해 달마다 다시 계산하지 않는다.
"""
import torch

EMB = "Qwen/Qwen3-Embedding-4B"
INSTR = "Instruct: Given a question, retrieve Wikipedia sentences that answer the question\nQuery: "
_model = _tok = None
_cache = {}


def _load():
    global _model, _tok
    if _model is None:
        from transformers import AutoModel, AutoTokenizer
        _tok = AutoTokenizer.from_pretrained(EMB, padding_side="left")
        _model = AutoModel.from_pretrained(EMB, dtype=torch.bfloat16, device_map="cuda").eval()
    return _model, _tok


@torch.no_grad()
def embed(texts, bs=128, max_len=256):
    model, tok = _load()
    out = []
    order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
    res = [None] * len(texts)
    for s in range(0, len(order), bs):
        ids = order[s:s + bs]
        enc = tok([texts[i] for i in ids], padding=True, truncation=True, max_length=max_len, return_tensors="pt").to("cuda")
        h = model(**enc).last_hidden_state[:, -1]
        h = torch.nn.functional.normalize(h.float(), dim=-1)
        for j, i in enumerate(ids):
            res[i] = h[j]
    return torch.stack(res)


class DenseRet:
    def __init__(self, docs):
        new = [d for d in dict.fromkeys(docs) if d not in _cache]
        if new:
            for d, e in zip(new, embed(new)):
                _cache[d] = e
        self.E = torch.stack([_cache[d] for d in docs])

    def top(self, queries, k):
        out = []
        for s in range(0, len(queries), 1024):
            q = embed([INSTR + x for x in queries[s:s + 1024]])
            out.append((q @ self.E.T).topk(k, dim=1).indices.cpu())
        return torch.cat(out)
