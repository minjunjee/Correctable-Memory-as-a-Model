"""main.tex의 절/소절 제목(marker) 뒤, 그 절의 첫 회색 메모 다음에 본문을 넣는다. 다른 도구 스크립트에서 import해 쓴다."""
import os
P = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "main.tex")

def load():
    return open(P).read()

def save(s):
    open(P, "w").write(s)

def after_note(s, marker):
    i = s.index(marker) + len(marker)
    j = s.find("\\note{", i)
    ks = [x for x in [s.find("\\subsection", i), s.find("\\section", i), s.find("\\bibliography", i), s.find("\\nocite", i), s.find("\\end{document}", i)] if x > 0]
    k = min(ks)
    if 0 < j < k:
        depth, p = 0, j
        while True:
            c = s[p]
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    break
            p += 1
        return p + 1
    return i

def put(s, marker, text):
    i = after_note(s, marker)
    return s[:i] + "\n" + text.strip("\n") + "\n" + s[i:]
