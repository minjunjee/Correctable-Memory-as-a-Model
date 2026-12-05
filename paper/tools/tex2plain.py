#!/usr/bin/env python3
"""main.tex의 한 절을 회색 메모 없이 평문으로 뽑는다. Gemini 비평 요청문을 만들 때 쓴다.

사용: python3 tools/tex2plain.py main.tex "Introduction" ["Setting: A Memory Model Whose Facts Change"]
  첫 이름의 \\section부터 다음 \\section(또는 둘째 이름의 \\section) 앞까지를 뽑는다. "abstract"를 주면 abstract 환경을 뽑는다.
인용은 [key]로, \\tbd{...}는 [TBD: ...]로, 수식 기호는 대략 글자로 바꾼다.
"""
import re
import sys


def strip_braced(s, cmd):
    """\\cmd{...}를 중괄호 짝을 맞춰 지운다 (안에 중괄호가 있어도)."""
    out, i, pat = [], 0, "\\" + cmd + "{"
    while True:
        j = s.find(pat, i)
        if j < 0:
            out.append(s[i:])
            return "".join(out)
        out.append(s[i:j])
        k, depth = j + len(pat), 1
        while depth and k < len(s):
            depth += {"{": 1, "}": -1}.get(s[k], 0)
            k += 1
        i = k


def wrap_braced(s, cmd, pre, post):
    """\\cmd{...}를 pre ... post로 바꾼다 (중괄호 짝을 맞춘다)."""
    out, i, pat = [], 0, "\\" + cmd + "{"
    while True:
        j = s.find(pat, i)
        if j < 0:
            out.append(s[i:])
            return "".join(out)
        out.append(s[i:j])
        k, depth = j + len(pat), 1
        while depth and k < len(s):
            depth += {"{": 1, "}": -1}.get(s[k], 0)
            k += 1
        out.append(pre + s[j + len(pat):k - 1] + post)
        i = k


def plain(t):
    t = strip_braced(t, "note")
    t = strip_braced(t, "inote")
    t = re.sub(r"\\label\{[^}]*\}", "", t)
    t = re.sub(r"\\citep\[[^\]]*\]\[\]\{([^}]*)\}", r"[\1]", t)
    t = re.sub(r"\\cite[pt]?\{([^}]*)\}", r"[\1]", t)
    t = re.sub(r"\\citealp\{([^}]*)\}", r"\1", t)
    t = re.sub(r"\\S\\ref\{([^}]*)\}", r"Section <\1>", t)
    t = re.sub(r"(Table|Figure|Appendix)~\\ref\{([^}]*)\}", r"\1 <\2>", t)
    t = wrap_braced(t, "tbd", "[TBD: ", "]")
    t = wrap_braced(t, "footnote", " (footnote: ", ")")
    t = re.sub(r"\\(emph|textit|textbf|texttt)\{", "", t)
    t = re.sub(r"\\paragraph\{([^}]*)\}", r"\n\1 ", t)
    t = re.sub(r"\\(sub)*section\*?\{([^}]*)\}", r"\n## \2\n", t)
    t = t.replace("\\begin{itemize}", "").replace("\\end{itemize}", "").replace("\\item", "-")
    t = t.replace("---", "—").replace("--", "–").replace("``", '"').replace("''", '"')
    t = t.replace("\\%", "%").replace("~", " ").replace("\\&", "&").replace("\\$", "$")
    for a, b in [(r"\theta", "θ"), (r"\alpha", "α"), (r"\rightarrow", "→"), (r"\cap", "∩"), (r"\times", "×"), (r"\,", " ")]:
        t = t.replace(a, b)
    t = t.replace("$", "").replace("{", "").replace("}", "")
    t = re.sub(r"\n(?=[A-Z(\[])", " ", t)          # 한 문장 한 줄로 쓴 것을 문단으로 잇는다
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n\s*\n+", "\n\n", t)
    return t.strip()


def main():
    src = open(sys.argv[1]).read()
    name = sys.argv[2]
    if name == "abstract":
        body = src[src.index("\\begin{abstract}") + 16: src.index("\\end{abstract}")]
    else:
        a = src.index("\\section{" + name)
        nxt = src.find("\\section", a + 9)
        if len(sys.argv) > 3:
            nxt = src.index("\\section{" + sys.argv[3])
        body = src[a:nxt]
    body = re.sub(r"\\begin\{(table|figure)\*?\}.*?\\end\{(table|figure)\*?\}", "", body, flags=re.S)
    print(plain(body))


if __name__ == "__main__":
    main()
