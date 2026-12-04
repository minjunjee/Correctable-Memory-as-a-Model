"""Gemini 비평 요청문을 만든다: 한국어 안내 + 영어 지시문 + 논문 평문(tools/paper2plain.py).
사용: python3 tools/make_gemini_request.py <번호> > critique/<번호>_full_request.md"""
import datetime, os, subprocess, sys

D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
n = sys.argv[1] if len(sys.argv) > 1 else "10"
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime("%m월 %d일 %H:%M KST")
changes = os.environ.get("CHANGES") or '이번 원고에서 바뀐 것: 실험 21 ~ 25 결과(다른 합치기, "메모를 따르라" 지시, 2B 기억, 사실마다 질문 만들기, 속성 이름만 알기, 자주 묻는 속성 목록만 알기, 문장 사이 전이, 생성기를 Claude Haiku로 바꾸기)를 넣었습니다. 숫자 대조 두 번과 독립 리뷰 세 번(critique/05, 08, 09, 10)도 반영했습니다.'
text = subprocess.run([sys.executable, os.path.join(D, "tools", "paper2plain.py"), os.path.join(D, "main.tex")], capture_output=True, text=True, check=True).stdout

print(f"""# 비평 요청 {n}: 거의 완성된 원고 전체 ({now})

사용 방법: 아래 "Gemini에 붙여 넣을 글" 전체를 Gemini에 붙여 넣고, 받은 답을 채팅으로 주세요. 원고는 회색 메모를 뺀 평문이고 부록까지 들어 있습니다. 표는 '|'로 나눈 줄로 바꿨습니다.

{changes}

---

## Gemini에 붙여 넣을 글

You are a strict senior reviewer for ACL Rolling Review. Below is the full text of a near-final long-paper draft (an analysis paper, not a method paper), including appendices. Tables are given as rows separated by '|'. Please give:
1. A score (soundness 1-5, overall assessment 1-5) and the three weaknesses that most limit the score, each with a concrete fix. Say whether each fix needs a new experiment (and roughly how expensive) or only rewriting.
2. Every sentence whose claim is stronger than the evidence shown in the paper (quote it, and propose a rewording that is not longer).
3. Places where a first-time reader cannot tell exactly what was measured, on which data, or how a number was computed (quote, and say what is missing).
4. Whether the positioning against prior work is fair: Allen-Zhu & Li 2024 (Physics of LMs 3.1), Ovadia et al. 2024, Mecklenburg et al. 2024, Chang et al. 2024, MeMo, WikiBigEdit, Longpre et al. 2021, Xie et al. 2024, ClashEval, CKL. What would a reviewer still call "already known", and what is genuinely new here?
5. Whether the title, abstract and contribution list match what the experiments show. Propose a better title if the current one overstates or understates the findings.
6. Line-level edits for the abstract and introduction: concise, plain English, no vague words.
Answer in English. Be specific and quote the text you refer to.

[PAPER TEXT]
{text}""")
