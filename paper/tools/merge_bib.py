"""refs.bib에 paper/litcheck/*.bib(본문을 확인한 항목)을 합친다. 같은 키는 litcheck 쪽으로 바꾼다.
사용: python3 tools/merge_bib.py"""
import glob, os, re
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def entries(text):
    out, i = {}, 0
    for m in re.finditer(r"@\w+\s*\{\s*([^,\s]+)\s*,", text):
        start = m.start(); depth = 0; j = text.index("{", start)
        for k in range(j, len(text)):
            if text[k] == "{": depth += 1
            elif text[k] == "}":
                depth -= 1
                if depth == 0:
                    out[m.group(1)] = text[start:k + 1]; break
    return out

base_text = open(os.path.join(D, "refs.bib")).read()
base = entries(base_text)
new = {}
for p in sorted(glob.glob(os.path.join(D, "litcheck", "*.bib"))):
    new.update(entries(open(p).read()))
head = base_text[:base_text.index("@")] if "@" in base_text else ""
keys = list(base) + [k for k in new if k not in base]
with open(os.path.join(D, "refs.bib"), "w") as f:
    f.write(head)
    for k in keys:
        f.write((new.get(k) or base[k]) + "\n\n")
print("기존", len(base), "litcheck", len(new), "바꿈", len(set(base) & set(new)), "더함", len(set(new) - set(base)), "합계", len(keys))
