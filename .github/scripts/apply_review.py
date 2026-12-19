"""Apply Ariana-approved review suggestions to this review copy, or restore an old version.
Triggered by unresolved APPLY-APPROVED / RESTORE <sha> comments (admin-key gated in the backend).
Never touches the live site (blumer-homes-preview)."""
import base64, json, os, re, subprocess, sys, urllib.request
from bs4 import BeautifulSoup

API = os.environ["INSIGHT_API"]; SITE = os.environ["SITE"]
KEY = os.environ["KEY"]; ADMIN = os.environ["ADMIN_KEY"]
Q = f"site={SITE}&key={KEY}"

def get(action, extra=""):
    with urllib.request.urlopen(f"{API}?action={action}&{Q}{extra}", timeout=60) as r:
        return json.load(r)

def post(action, body):
    req = urllib.request.Request(f"{API}?action={action}&{Q}", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)

def git(*a):
    return subprocess.run(["git", *a], check=True, capture_output=True, text=True).stdout.strip()

def find(soup, selector):
    m = re.search(r'data-rv-id="([^"]+)"', selector or "")
    if m:
        el = soup.find(attrs={"data-rv-id": m.group(1)})
        if el: return el
    try:
        return soup.select_one(selector)
    except Exception:
        return None

def apply_all():
    sugs = [s for s in get("suggestions", "&status=keep")["suggestions"] if not s["applied"]]
    sugs.sort(key=lambda s: s["ts"] or 0)
    done = []
    for s in sugs:
        page = (s["page"] or "index").strip("/").removesuffix(".html") or "index"
        path = f"{page}.html"
        if not os.path.exists(path):
            print("missing page", path, s["id"]); continue
        soup = BeautifulSoup(open(path, encoding="utf-8").read(), "html.parser")
        el = find(soup, s["selector"])
        if el is None:
            print("element not found", s["id"], s["selector"]); continue
        t = s["type"]
        if t == "text":
            el.clear()
            for node in list(BeautifulSoup(s["after"], "html.parser").contents):
                el.append(node)
        elif t == "image" and s.get("imageBase64"):
            data = s["imageBase64"].split(",", 1)[-1]
            os.makedirs("assets/review-uploads", exist_ok=True)
            out = f"assets/review-uploads/{s['id']}.webp"
            open(out, "wb").write(base64.b64decode(data))
            img = el if el.name == "img" else el.find("img")
            if img is None:
                print("no img for", s["id"]); continue
            depth = page.count("/")
            img["src"] = "../" * depth + out
            for a in ("srcset", "sizes"):
                if img.has_attr(a): del img[a]
            pic = img.find_parent("picture")
            if pic:
                for src in pic.find_all("source"): src.decompose()
        elif t == "add":
            new = soup.new_tag("p"); new["data-rv-id"] = f"{page}-add-{s['id'][-6:]}"
            for node in list(BeautifulSoup(s["after"], "html.parser").contents):
                new.append(node)
            el.insert_after(new)
        elif t == "remove":
            el.decompose()
        else:
            continue
        open(path, "w", encoding="utf-8").write(str(soup))
        done.append(s)
    if done:
        git("add", "-A")
        git("commit", "-m", f"Apply {len(done)} approved review suggestion(s)")
        git("push", "origin", "HEAD:main")
        for s in done:
            post("suggest-update", {"id": s["id"], "status": "keep", "applied": True, "adminKey": ADMIN})
    print("applied", len(done), "of", len(sugs))

def restore(sha):
    if not re.fullmatch(r"[0-9a-f]{7,40}", sha):
        print("bad sha", sha); return
    git("checkout", sha, "--", ".")
    git("checkout", "HEAD", "--", ".github")
    git("add", "-A")
    if git("status", "--porcelain"):
        git("commit", "-m", f"Restore site to {sha}")
        git("push", "origin", "HEAD:main")
    print("restored", sha)

def main():
    cmds = [c for c in get("comments")["comments"]
            if not c["resolved"] and (c["text"] == "APPLY-APPROVED" or c["text"].startswith("RESTORE "))]
    cmds.sort(key=lambda c: c["ts"] or 0)
    if not cmds:
        print("nothing to do"); return
    for c in cmds:
        if c["text"] == "APPLY-APPROVED":
            apply_all()
        else:
            restore(c["text"].split(" ", 1)[1].strip())
        post("comment-update", {"id": c["id"], "resolved": True})

if __name__ == "__main__":
    main()
