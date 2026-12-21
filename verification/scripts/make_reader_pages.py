# -*- coding: utf-8 -*-
"""독자용 소스코드 안내 페이지(책의 QR 코드가 가리키는 곳)를 만든다.

usage: python -X utf8 make_reader_pages.py REPO
  → REPO/docs/practice-1.md  실습 1권 1~25장 = 파일 01~25
  → REPO/docs/practice-2.md  실습 2권 1~19장 = 파일 26~44
장 제목은 각 노트북 첫 셀의 제목 줄에서 읽는다. 두 페이지의 경로는 출판 뒤에도 바꾸지 않는다.
"""
import json
import re
import sys
from pathlib import Path

REPO = Path(sys.argv[1])
GH = "https://github.com/dit-project/ai-practice"
PARTS = {
    "part1": "제1부 — 환경과 기초 도구", "part2": "제2부 — 머신러닝과 신경망", "part3": "제3부 — 딥러닝 학습 기법",
    "part4": "제4부 — 딥러닝 아키텍처", "part5": "제5부 — Transformer와 LLM", "part6": "제6부 — 검색·RAG·파인튜닝",
    "part7": "제7부 — 정렬·Agent·운영", "part8": "제8부 — 종합 프로젝트",
}
API_NBS = {25, 28, 29, 35, 37, 39, 43, 44}


def notebooks():
    out = []
    for p in sorted(REPO.glob("part*/[0-9][0-9]_*.ipynb")):
        nb = json.loads(p.read_text(encoding="utf-8"))
        first = "".join(nb["cells"][0]["source"]).split("\n")[0]
        m = re.match(r"# (\d+)\. (.+)$", first)
        assert m and int(m.group(1)) == int(p.name[:2]), (p, first)
        out.append({"num": int(p.name[:2]), "title": m.group(2).replace(" ★", "").strip(),
                    "rel": p.relative_to(REPO).as_posix(), "part": p.parent.name})
    return out


def table(nbs, volume):
    lines = []
    part = None
    for nb in nbs:
        if nb["part"] != part:
            part = nb["part"]
            lines += ["", f"### {PARTS[part]}", ""]
            if volume == 1:
                lines += ["| 장 | 실습 제목 | 노트북 (파일 번호 = 장 번호) |", "|---:|---|---|"]
            else:
                lines += ["| 책의 장 | 파일 번호 | 실습 제목 | 노트북 |", "|---:|---:|---|---|"]
        note = " · API 키 선택" if nb["num"] in API_NBS else ""
        link = f"[`{nb['rel']}`](../{nb['rel']})"
        if volume == 1:
            lines.append(f"| {nb['num']}장 | {nb['title']}{note} | {link} |")
        else:
            lines.append(f"| {nb['num'] - 25}장 | {nb['num']} | {nb['title']}{note} | {link} |")
    return "\n".join(lines).strip("\n")


def page(volume, nbs):
    if volume == 1:
        name, sub, rng = "실습으로 배우는 인공지능 1", "손으로 만드는 딥러닝, NumPy에서 Transformer까지", "1~25장 → 파일 01~25"
        other = "[실습 2권 안내 페이지](practice-2.md) — 1~19장, 파일 26~44"
        numbering = "실습 1권은 **책의 장 번호와 파일 번호가 같다** (3장 → `03_…`)."
    else:
        name, sub, rng = "실습으로 배우는 인공지능 2", "LLM에서 에이전트까지, 측정하며 만든다", "1~19장 → 파일 26~44"
        other = "[실습 1권 안내 페이지](practice-1.md) — 1~25장, 파일 01~25"
        numbering = ("실습 2권은 **책의 장 번호 + 25 = 파일 번호**다 (7장 → `32_…`). "
                     "노트북 안의 「○○장」 표기는 파일 번호 기준이다 — 예: 노트북의 「41장」은 실습 2권 16장.")
    api = ("\n- 「API 키 선택」이라고 적힌 장은 외부 LLM API 를 부르는 부분이 있다. 키가 없어도 안내를 출력하고 끝까지 실행된다. "
           "키를 쓰려면 [`.env.example`](../.env.example) 을 `.env` 로 복사해 채운다 "
           "([외부 API 사용 조건](../README.md#외부-api-사용-조건)).")
    return f"""# {name} — 소스코드 안내

**{sub}** · {rng}

> 책의 QR 코드가 가리키는 페이지다. **이 주소는 출판 뒤에도 바꾸지 않는다.**
> 책과 이 저장소의 코드가 다르면 저장소가 최신이다 — 맨 아래 「정오표와 최신 수정사항」을 본다.

## 1. 먼저 할 일 — 공통 환경 설정

| 순서 | 할 일 | 어디에 |
|---:|---|---|
| 1 | 저장소 전체를 받는다 (한 권만 보더라도 전체를 받는다 — `utils/`·`data/` 를 함께 쓴다) | 아래 「3. 전체 소스코드 내려받기」 |
| 2 | 패키지를 설치한다 — `bash setup.sh` (Windows 는 Git Bash·WSL, PowerShell 이면 실습 1권 1장의 수동 절차) | [`setup.sh`](../setup.sh) · [README 빠른 시작](../README.md#빠른-시작) |
| 3 | 환경을 점검한다 — Python·패키지·GPU·한글 폰트 | [`setup_check.ipynb`](../setup_check.ipynb) |
| 4 | 장별로 더 필요한 패키지·내려받는 모델을 확인한다 | [장별 추가 설치](../README.md#장별-추가-설치) · [다운로드하는 모델·데이터](../README.md#다운로드하는-모델데이터) |

- PyTorch 는 `requirements.txt` 에 없다. `setup.sh` 가 GPU 유무에 맞춰 따로 설치한다 ([`requirements.txt`](../requirements.txt) 머리말).
- GPU 가 없어도 기본 실습은 CPU 로 실행된다 ([실행 환경](../README.md#실행-환경)).{api}
- 실행이 안 되면 [문제가 생기면](../README.md#문제가-생기면) 을 먼저 본다.

## 2. 장별 노트북

{numbering}
노트북 이름을 누르면 GitHub 에서 바로 열린다. 실행하려면 저장소를 받아 Jupyter 나 VS Code 로 연다.

{table(nbs, volume)}

## 3. 전체 소스코드 내려받기

| 방법 | 주소·명령 |
|---|---|
| ZIP 파일 | <{GH}/archive/refs/heads/main.zip> (압축을 풀면 `ai-practice-main` 폴더) |
| Git | `git clone {GH}.git` — 이후 갱신은 `git pull` |
| 저장소 첫 화면 | <{GH}> → **Code** → **Download ZIP** |

## 4. 정오표와 최신 수정사항

| 무엇을 | 어디에 |
|---|---|
| 인쇄 뒤에 고친 코드와 적용 방법 | [`docs/errata.md`](errata.md) |
| 책과 저장소가 일부러 다른 곳 (API 호출 함수, 글꼴 설정 등) | [README 「책과 저장소가 다를 때」](../README.md#책과-저장소가-다를-때) |
| 바뀐 내용 전체 | [커밋 기록]({GH}/commits/main) |
| 오류 제보 | [이슈]({GH}/issues) |

---

다른 권: {other} · 저장소 전체 안내: [README](../README.md)
"""


nbs = notebooks()
assert [n["num"] for n in nbs] == list(range(1, 45)), "노트북 44개가 01~44 로 있어야 한다"
docs = REPO / "docs"
docs.mkdir(exist_ok=True)
for vol, sel in ((1, [n for n in nbs if n["num"] <= 25]), (2, [n for n in nbs if n["num"] >= 26])):
    text = page(vol, sel)
    (docs / f"practice-{vol}.md").write_bytes(text.encode("utf-8"))
    print(f"docs/practice-{vol}.md", len(sel), "chapters", len(text.splitlines()), "lines")
