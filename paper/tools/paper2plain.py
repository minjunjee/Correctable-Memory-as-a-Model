"""main.tex 전체(초록, 본문, Limitations, 부록)를 Gemini 등에 붙여 넣을 평문으로 바꾼다. 표는 '|'로 나눈 줄로, 그림은 캡션만 남긴다.
회색 메모(\\note{...})는 뺀다. 사용: python3 tools/paper2plain.py main.tex > /tmp/paper.txt"""
import re, sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from tex2plain import plain  # noqa: E402


def strip_notes(t):
    out, i = [], 0
    while True:
        j = t.find("\\note{", i)
        if j < 0:
            out.append(t[i:]); break
        out.append(t[i:j])
        d, k = 0, j + 5
        while k < len(t):
            if t[k] == "{": d += 1
            elif t[k] == "}":
                d -= 1
                if d == 0: break
            k += 1
        i = k + 1
    return "".join(out)


def table_text(env):
    cap = re.search(r"\\caption\{(.*)\}\s*\\label", env, flags=re.S)
    lab = re.search(r"\\label\{([^}]*)\}", env)
    body = re.search(r"\\begin\{tabular\}\{[^}]*\}(.*?)\\end\{tabular\}", env, flags=re.S)
    rows = []
    if body:
        for line in body.group(1).split("\\\\"):
            line = re.sub(r"\\(toprule|midrule|bottomrule|cmidrule\([^)]*\)\{[^}]*\}|cmidrule\{[^}]*\})", "", line).strip()
            line = re.sub(r"\\multicolumn\{\d+\}\{[^}]*\}\{([^}]*)\}", r"\1", line)
            if line:
                rows.append("- " + " | ".join(c.strip() for c in line.split("&")))
    txt = "== TABLE " + (lab.group(1) if lab else "") + "\n" + "\n".join(rows) + "\n- Caption: " + (cap.group(1) if cap else "")
    return "\n\n" + txt + "\n\n"


def main():
    s = strip_notes(open(sys.argv[1]).read())
    a = s.index("\\begin{abstract}")
    s = s[a:s.index("\\end{document}")]
    s = s.replace("\\begin{abstract}", "## Abstract\n").replace("\\end{abstract}", "")
    s = re.sub(r"\\begin\{table\*?\}.*?\\end\{table\*?\}", lambda m: table_text(m.group(0)), s, flags=re.S)
    s = re.sub(r"\\begin\{figure\*?\}.*?\\caption\{(.*?)\}\s*\\label\{([^}]*)\}.*?\\end\{figure\*?\}",
               lambda m: f"\n\n== FIGURE {m.group(2)}: {m.group(1)}\n\n", s, flags=re.S)
    s = s.replace("\\appendix", "\n\n# APPENDIX\n")
    s = re.sub(r"\\section\*?\{([^}]*)\}", r"\n\n## \1\n", s)
    s = re.sub(r"\\subsection\*?\{([^}]*)\}", r"\n\n### \1\n", s)
    print(plain(s))


if __name__ == "__main__":
    main()
