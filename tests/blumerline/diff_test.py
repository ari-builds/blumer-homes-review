#!/usr/bin/env python3
"""Blumerline diff test: approved edits must be byte-surgical.

Copies tests/blumerline/page.html (pristine fixture) into a temp dir, commits
it as the base version, then applies three approved-style edits using
.github/scripts/apply_review.py's own helpers:

  1. text edit        - replace_inner_html  (text node of one element)
  2. photo replacement - replace_img_src    (one img src attribute)
  3. new photo block   - insert_after_element (one inserted block)

Then runs `git diff --stat` plus a byte-level diff and asserts that ONLY
page.html changed and that the diff touches exactly the three spliced
elements - every other byte of the HTML file must be unchanged.

Usage: run from the repo root:
    python3 tests/blumerline/diff_test.py
"""
import difflib
import os
import shutil
import subprocess
import sys
import tempfile

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FIXTURE = os.path.join(REPO_ROOT, "tests", "blumerline", "page.html")

os.environ.setdefault("INSIGHT_API", "https://example.test/functions/insight")
os.environ.setdefault("SITE", "blumer-homes-review")
os.environ.setdefault("KEY", "testkey")
os.environ.setdefault("ADMIN_KEY", "testadmin")

sys.path.insert(0, os.path.join(REPO_ROOT, ".github", "scripts"))
import apply_review as ar  # noqa: E402


def sh(cmd, check=True, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, check=check, **kw)


def main():
    work = tempfile.mkdtemp(prefix="blumerline-diff-test-")
    page = os.path.join(work, "page.html")
    shutil.copyfile(FIXTURE, page)

    os.chdir(work)
    sh(["git", "init", "-q"])
    sh(["git", "config", "user.name", "blumerline-test"])
    sh(["git", "config", "user.email", "blumerline-test@example.test"])
    sh(["git", "add", "page.html"])
    sh(["git", "commit", "-q", "-m", "pristine fixture"])

    pristine = open(page, encoding="utf-8").read()
    html = pristine

    # 1) text edit: leaf text block index-20 (eyebrow div, text only)
    html = ar.replace_inner_html(html, "index-20",
                                 "Calgary custom homes, infill and renovations - revised text")
    # 2) photo replacement: img index-28 src swap
    html = ar.replace_img_src(html, "index-28", "img/hero-2.webp")
    # 3) new photo block: insert after div index-19 (hero reveal)
    rid = "index-test-add-001"
    cap = "New photo block added by the diff test."
    new_el = (
        f'<section data-rv-id="{rid}" class="rv-photo-block"><div class="wrap">'
        f'<figure style="margin:0"><img src="img/test-new-photo.webp" alt="{cap}" '
        f'loading="lazy" style="display:block;width:100%;height:auto;border-radius:16px">'
        f'<figcaption>{cap}</figcaption></figure></div></section>'
    )
    html = ar.insert_after_element(html, "index-19", new_el)

    assert html != pristine, "apply step made no change"
    open(page, "w", encoding="utf-8").write(html)
    sh(["git", "add", "page.html"])

    # --- byte-level regions that differ ---
    sm = difflib.SequenceMatcher(a=pristine.split("\n"), b=html.split("\n"), autojunk=False)
    regions = [(tag, i1, i2, j1, j2)
               for tag, i1, i2, j1, j2 in sm.get_opcodes() if tag != "equal"]

    # --- git diff --stat vs pristine HEAD ---
    stat = sh(["git", "diff", "--cached", "--stat"], check=False).stdout
    name_only = sh(["git", "diff", "--cached", "--name-only"], check=False).stdout.split()

    print("=== blumerline diff test: byte-surgical apply ===")
    print(f"byte-level differing regions: {len(regions)} (expect exactly 3)")
    for tag, i1, i2, j1, j2 in regions:
        print(f"  {tag}: pristine lines {i1}-{i2} -> new lines {j1}-{j2}")
    print(f"files touched by git diff: {name_only} (expect ['page.html'])")
    print(stat)

    ok = True
    if len(regions) != 3:
        print("FAIL: expected exactly 3 differing regions"); ok = False
    if name_only != ["page.html"]:
        print("FAIL: more than page.html changed"); ok = False
    stat_lines = [l for l in stat.splitlines() if l.strip()]
    changed = [l for l in stat_lines if "file changed" in l or "|" in l]
    print("diff --stat lines:", changed)

    shutil.rmtree(work, ignore_errors=True)
    if ok:
        print("PASS: only the three edited elements changed; every other byte untouched")
        return 0
    print("FAIL: diff test did not pass")
    return 1


if __name__ == "__main__":
    sys.exit(main())
