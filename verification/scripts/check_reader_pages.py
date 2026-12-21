# -*- coding: utf-8 -*-
"""독자용 안내 페이지(docs/practice-1.md, practice-2.md, errata.md)와 README 의 링크를 검사한다.

usage: python -X utf8 check_reader_pages.py REPO OUT.json [--online BRANCH]
  1) 상대 링크가 가리키는 파일이 Git 이 추적하는(또는 추가할) 파일로 실제로 있는가
  2) README.md 안의 #앵커가 README 의 제목과 맞는가 (GitHub 방식으로 만든 앵커)
  3) 장 ↔ 파일 대응: 실습 1권 1~25장 = 01~25, 실습 2권 1~19장 = 26~44 — 빠짐·중복·제목 불일치가 없는가
  4) 필수 안내(환경 설정, 전체 내려받기, 정오표)가 두 페이지에 있는가
  5) README 머리에서 두 페이지로 가는 링크가 따로 있는가
  --online BRANCH : GitHub 에서 그 브랜치의 페이지·노트북 주소가 200 으로 열리는지도 본다 (공개 저장소, 인증 없이)
"""
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

REPO = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2])
ONLINE = sys.argv[sys.argv.index("--online") + 1] if "--online" in sys.argv else None
GH = "https://github.com/dit-project/ai-practice"
LINK = re.compile(r"(?<!!)\[([^\]]*)\]\(([^)\s]+)\)")
AUTOLINK = re.compile(r"<(https?://[^>\s]+)>")
R = []


def rec(cid, desc, ok, detail=""):
    R.append({"id": cid, "check": desc, "result": "PASS" if ok else "FAIL", "detail": detail})
    print(f"[{'PASS' if ok else 'FAIL'}] {cid} {desc} {detail}")


def slug(heading):
    """GitHub 의 제목 앵커: 소문자, 글자·숫자·공백·하이픈·밑줄만 남기고 공백을 하이픈으로."""
    h = heading.strip().lower()
    h = re.sub(r"[^\w\- ]", "", h, flags=re.UNICODE)
    return h.replace(" ", "-")


def anchors(md_path):
    text = md_path.read_text(encoding="utf-8")
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    return {slug(re.sub(r"[`*]", "", m.group(2))) for m in re.finditer(r"^(#{1,6}) (.+)$", text, flags=re.M)}


tracked = set(subprocess.run(["git", "-C", str(REPO), "ls-files", "--cached", "--others", "--exclude-standard"],
                             capture_output=True, text=True, encoding="utf-8").stdout.split("\n"))
pages = {n: REPO / "docs" / n for n in ("practice-1.md", "practice-2.md", "errata.md")}
for n, p in pages.items():
    rec(f"exists:{n}", "파일이 있다", p.is_file() and f"docs/{n}" in tracked)

# ── 1·2) 링크 ──
external = set()
n_rel = n_anchor = 0
for md in list(pages.values()) + [REPO / "README.md"]:
    text = md.read_text(encoding="utf-8")
    bad = []
    for m in LINK.finditer(text):
        target = m.group(2)
        if target.startswith(("http://", "https://")):
            external.add(target)
            continue
        if target.startswith("mailto:"):
            continue
        path, _, frag = target.partition("#")
        dest = (md.parent / path).resolve() if path else md
        rel = dest.relative_to(REPO).as_posix() if dest.is_relative_to(REPO) else None
        n_rel += 1
        if rel is None or not (dest.is_file() or dest.is_dir()) or (dest.is_file() and rel not in tracked):
            bad.append(f"{target} (없는 경로)")
            continue
        if frag:
            n_anchor += 1
            if dest.suffix != ".md" or frag not in anchors(dest):
                bad.append(f"{target} (없는 앵커)")
    external.update(AUTOLINK.findall(text))
    rec(f"links:{md.relative_to(REPO).as_posix()}", "상대 링크·앵커가 모두 실재한다", not bad, "; ".join(bad[:5]))

# ── 3) 장 ↔ 파일 대응 ──
titles = {}
for p in sorted(REPO.glob("part*/[0-9][0-9]_*.ipynb")):
    first = "".join(json.loads(p.read_text(encoding="utf-8"))["cells"][0]["source"]).split("\n")[0]
    m = re.match(r"# (\d+)\. (.+)$", first)
    titles[int(p.name[:2])] = (m.group(2).replace(" ★", "").strip(), p.relative_to(REPO).as_posix())
rec("notebooks:44", "실습 노트북이 01~44 로 44개 있다", sorted(titles) == list(range(1, 45)))
for vol, lo, hi, offset in ((1, 1, 25, 0), (2, 26, 44, 25)):
    text = pages[f"practice-{vol}.md"].read_text(encoding="utf-8")
    rows = {}
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not line.startswith("|") or not re.fullmatch(r"\d+장", cells[0]):
            continue
        chap = int(cells[0][:-1])
        title_cell, link_cell = cells[-2], cells[-1]
        file_no = int(cells[1]) if vol == 2 else chap
        lm = LINK.search(link_cell)
        rows.setdefault(chap, []).append((file_no, title_cell.replace(" · API 키 선택", ""), lm.group(2) if lm else None))
    want_ch = list(range(1, hi - lo + 2))
    rec(f"chapters:{vol}", f"실습 {vol}권 {want_ch[0]}~{want_ch[-1]}장이 한 번씩 있다",
        sorted(rows) == want_ch and all(len(v) == 1 for v in rows.values()), f"{len(rows)}장")
    wrong = []
    for chap in want_ch:
        if chap not in rows:
            continue
        file_no, title, href = rows[chap][0]
        t, rel = titles[chap + offset]
        if file_no != chap + offset or title != t or href != f"../{rel}":
            wrong.append(f"{chap}장: {file_no}, {title!r}, {href}")
    rec(f"mapping:{vol}", f"장 번호·파일 번호({lo:02d}~{hi:02d})·제목·링크가 노트북과 맞다", not wrong, "; ".join(wrong[:3]))
    other = [n for n in range(1, 45) if not (lo <= n <= hi) and re.search(rf"/{n:02d}_[a-z0-9_]+\.ipynb", text)]
    rec(f"scope:{vol}", "다른 권의 노트북 링크가 섞이지 않았다", not other, str(other))
    need = {"환경 설정": "setup_check.ipynb", "설치": "setup.sh", "전체 내려받기": "archive/refs/heads/main.zip",
            "git clone": "git clone", "정오표": "errata.md", "최신 수정사항": "commits/main", "주소 고정 안내": "바꾸지 않는다"}
    miss = [k for k, v in need.items() if v not in text]
    rec(f"sections:{vol}", "환경 설정·설치·전체 내려받기·정오표·최신 수정사항 안내가 있다", not miss, str(miss))

# ── 5) README 머리 ──
readme = (REPO / "README.md").read_text(encoding="utf-8")
head = "\n".join(readme.splitlines()[:40])
rec("readme:top", "README 머리(40줄 안)에 두 페이지 링크가 따로 있다",
    "(docs/practice-1.md)" in head and "(docs/practice-2.md)" in head and "(docs/errata.md)" in head)

# ── 6) 온라인 ──
online = []
if ONLINE:
    urls = [f"{GH}/blob/{ONLINE}/docs/practice-1.md", f"{GH}/blob/{ONLINE}/docs/practice-2.md",
            f"{GH}/blob/{ONLINE}/docs/errata.md", f"{GH}/archive/refs/heads/{ONLINE}.zip"]
    urls += [f"{GH}/blob/{ONLINE}/{rel}" for _, rel in titles.values()]
    urls += [f"{GH}/blob/{ONLINE}/setup_check.ipynb", f"{GH}/blob/{ONLINE}/setup.sh"]
    for u in urls:
        try:
            req = urllib.request.Request(u, method="HEAD", headers={"User-Agent": "link-check"})
            code = urllib.request.urlopen(req, timeout=30).status
        except Exception as e:
            code = getattr(e, "code", None) or repr(e)[:80]
        online.append({"url": u, "status": code})
    bad = [o for o in online if o["status"] != 200]
    rec(f"online:{ONLINE}", f"GitHub 에서 {len(urls)}개 주소가 200 으로 열린다", not bad, str(bad[:3]))

summary = {"repo_head": subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(),
           "checks": len(R), "pass": sum(r["result"] == "PASS" for r in R), "fail": sum(r["result"] == "FAIL" for r in R),
           "relative_links_checked": n_rel, "anchors_checked": n_anchor, "external_urls_listed": sorted(external),
           "online_branch": ONLINE, "online": online, "results": R}
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"checks {summary['checks']} PASS {summary['pass']} FAIL {summary['fail']} · 상대 링크 {n_rel} · 앵커 {n_anchor}")
sys.exit(1 if summary["fail"] else 0)
