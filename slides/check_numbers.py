"""Lists the numbers on the slides (and in the script) that do not appear verbatim in the paper source.
Each such number must be one the slide derives or rounds on purpose; they are listed so a person can confirm them."""
import html, os, re
import deck_a, deck_b, deck_c  # noqa: F401
from notes import NOTES
from parts import SLIDES

HERE = os.path.dirname(os.path.abspath(__file__))
tex = open(os.path.join(HERE, "..", "paper", "main.tex"), encoding="utf-8").read().replace("{,}", ",")
tex_nums = set(re.findall(r"\d[\d,]*\.?\d*", tex))
KNOWN = {  # derived or rounded on the slides, with the reason
    "87": "87.4% old value at alpha 0.5, rounded", "8.9": "DARE, highest of three seeds (docs/exp32)", "9.0": "56.1 - 47.1, memory right and reader wrong (docs/exp29)",
    "64": "ceilings 64.3 to 69.6, rounded", "70": "ceilings 64.3 to 69.6, rounded; retention 69.2 to 69.6", "96": "trained questions 95.7 to 99.7, rounded",
    "78": "retention 78.2 to 79.1, rounded", "79": "retention 78.2 to 79.1, rounded", "69": "retention 69.2 to 69.6, rounded",
    "900": "150 test changes x 6 months", "23": "23% in the paper text", "43": "in the paper text", "58": "in the paper text",
    "1998": "birth year in the example sentence (HoH data)", "27": "birth day in the example sentence (HoH data)", "2024,": "year in a footnote",
    "25.6": "72.7 - 47.1, gain of the targeted memory over the reader alone", "26": "72.7 - 47.1 = 25.6, rounded", "27.3": "100 - 28.7 - 44.0, sentences with two or more such questions", "53.0": "100 - 17.7 - 29.3", "19": "19.0 points gained with attribute names known; also 18.6 rounded", "4": "3.7 rounded", "3": "28.7% of sentences, about 3 in 10", "10": "in 10 sentences", "95": "trained questions reach 95.7 to 99.7, all above 95", "66": "65.8 rounded", "20": "20.0", "40": "axis tick", "80": "axis tick", "6,": "list punctuation",
    "44": "44.3 at k = 1, rounded", "3.1": "section number or paper title", "20.5": "76.6 - 56.1, date filtering minus the chooser ceiling",
    "18": "47.1 - 28.7 = 18.4, rounded", "93": "93.4 rounded", "37": "37.0 rounded", "19": "18.6 rounded", "65": "65.1 rounded", "25": "25.0 rounded", "55": "54.5 rounded", "54": "54.5",  "98": "98.1 rounded", "2": "2.4 rounded", "22": "100 - 47.1 - 31.1 = 21.8, rounded", "47": "47.1 rounded", "31": "31.1 rounded", "9": "9.0 rounded", "78": "78.2 rounded", "96": "95.7 rounded", "100": "99.7 rounded", "35": "93.4 - 58.0 = 35.4, rounded", "31": "78.2 - 46.8 = 31.4, rounded", "5.6": "52.4 - 46.8", "3.8": "80.4 - 76.6",
}
for s in SLIDES:
    text = html.unescape(re.sub(r"<[^>]+>", " ", s["body"] + " " + s["fn"]))
    text = re.sub(r'data-[a-z]+="[^"]*"', " ", text)
    nums = set(re.findall(r"(?<![\w.])\d[\d,]*\.?\d*(?![\w])", text))
    miss = sorted(n for n in nums if n.rstrip(".") not in tex_nums and n.rstrip(".") not in KNOWN and n not in KNOWN and not re.fullmatch(r"\d", n.rstrip(".")))
    if miss:
        print(f"{s['id']:9s} not verbatim in the paper: {miss}")
for k, n in NOTES.items():
    nums = set(re.findall(r"(?<![\w.])\d[\d,]*\.\d+", n))
    miss = sorted(x for x in nums if x not in tex_nums and x not in KNOWN)
    if miss:
        print(f"script {k:9s}: {miss}")
print("done")
