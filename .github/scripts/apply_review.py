"""Apply Ariana-approved review suggestions to this review copy, or restore an old version.
Triggered by unresolved APPLY-APPROVED / RESTORE <sha> comments (admin-key gated in the backend).
Never touches the live site (blumer-homes-preview)."""
import base64, json, os, re, subprocess, sys, urllib.request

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


def find_element_range(html: str, rv_id: str) -> tuple[int, int, int, int] | None:
    """
    Find an element by data-rv-id in raw HTML.
    Returns (start_tag_start, start_tag_end, end_tag_start, end_tag_end) byte indices,
    or None if not found.
    """
    # Find the data-rv-id attribute
    pattern = rf'data-rv-id\s*=\s*["\']{re.escape(rv_id)}["\']'
    m = re.search(pattern, html)
    if not m:
        return None

    # Find the start of the containing tag (scan backwards for '<')
    tag_start = html.rfind('<', 0, m.start())
    if tag_start == -1:
        return None

    # Find the end of the start tag (scan forwards for '>')
    tag_end = html.find('>', m.end())
    if tag_end == -1:
        return None

    # Extract tag name
    tag_content = html[tag_start:tag_end + 1]
    tag_name_match = re.match(r'<\s*([a-zA-Z][a-zA-Z0-9-]*)', tag_content)
    if not tag_name_match:
        return None
    tag_name = tag_name_match.group(1)

    # Check if self-closing
    if tag_content.rstrip().endswith('/>') or tag_name.lower() in ('img', 'br', 'hr', 'input', 'meta', 'link', 'source', 'track', 'wbr', 'area', 'base', 'col', 'embed', 'param'):
        # Self-closing tag: start_tag_end == end_tag_start == end_tag_end
        return (tag_start, tag_end + 1, tag_end + 1, tag_end + 1)

    # Find matching end tag, accounting for nesting
    search_pos = tag_end + 1
    depth = 1
    end_tag_start = -1
    end_tag_end = -1

    # Regex to find opening or closing tags of the same name
    tag_regex = rf'<\s*/?\s*{re.escape(tag_name)}\b'

    while depth > 0:
        m_tag = re.search(tag_regex, html[search_pos:])
        if not m_tag:
            return None  # No matching end tag found

        abs_pos = search_pos + m_tag.start()
        tag_text = html[abs_pos:html.find('>', abs_pos) + 1]

        if tag_text.lstrip().startswith('</'):
            depth -= 1
            if depth == 0:
                end_tag_start = abs_pos
                end_tag_end = html.find('>', abs_pos) + 1
                break
        else:
            # Opening tag - check if self-closing
            if not (tag_text.rstrip().endswith('/>') or tag_name.lower() in ('img', 'br', 'hr', 'input', 'meta', 'link', 'source', 'track', 'wbr', 'area', 'base', 'col', 'embed', 'param')):
                depth += 1

        search_pos = abs_pos + 1

    return (tag_start, tag_end + 1, end_tag_start, end_tag_end)


def find_img_in_element(html: str, elem_start: int, elem_end: int) -> tuple[int, int, int, int] | None:
    """Find an img tag within an element range. Returns (tag_start, tag_end, src_start, src_end) or None."""
    search_area = html[elem_start:elem_end]
    # Find img tag
    for m in re.finditer(r'<\s*img\b', search_area):
        tag_start = elem_start + m.start()
        tag_end_pos = html.find('>', tag_start)
        if tag_end_pos == -1:
            continue
        tag_end = tag_end_pos + 1
        tag_text = html[tag_start:tag_end]

        # Find src attribute
        src_match = re.search(r'src\s*=\s*(["\'])(.*?)\1', tag_text)
        if src_match:
            src_quote_start = tag_start + src_match.start(2)
            src_quote_end = tag_start + src_match.end(2)
            return (tag_start, tag_end, src_quote_start, src_quote_end)
    return None


def replace_inner_html(html: str, rv_id: str, new_inner: str) -> str | None:
    """Replace the inner HTML of an element identified by data-rv-id."""
    loc = find_element_range(html, rv_id)
    if not loc:
        return None
    tag_start, tag_end, end_tag_start, end_tag_end = loc

    # For self-closing tags, there's no inner HTML
    if tag_end == end_tag_start:
        return None

    # Replace content between tag_end and end_tag_start
    return html[:tag_end] + new_inner + html[end_tag_start:]


def remove_element(html: str, rv_id: str) -> str | None:
    """Remove an entire element identified by data-rv-id."""
    loc = find_element_range(html, rv_id)
    if not loc:
        return None
    tag_start, _, end_tag_start, end_tag_end = loc
    return html[:tag_start] + html[end_tag_end:]


def insert_after_element(html: str, rv_id: str, new_element_html: str) -> str | None:
    """Insert a new element after the element identified by data-rv-id."""
    loc = find_element_range(html, rv_id)
    if not loc:
        return None
    _, _, end_tag_start, end_tag_end = loc
    return html[:end_tag_end] + new_element_html + html[end_tag_end:]


def replace_img_src(html: str, rv_id: str, new_src: str) -> str | None:
    """Replace the src attribute of an img within or at the element identified by data-rv-id."""
    loc = find_element_range(html, rv_id)
    if not loc:
        return None
    tag_start, tag_end, end_tag_start, end_tag_end = loc

    # First check if the element itself is an img
    elem_tag = html[tag_start:tag_end]
    if re.match(r'<\s*img\b', elem_tag):
        src_match = re.search(r'src\s*=\s*(["\'])(.*?)\1', elem_tag)
        if src_match:
            src_start = tag_start + src_match.start(2)
            src_end = tag_start + src_match.end(2)
            return html[:src_start] + new_src + html[src_end:]

    # Otherwise search for img within the element
    if tag_end < end_tag_start:
        img_loc = find_img_in_element(html, tag_end, end_tag_start)
        if img_loc:
            _, _, src_start, src_end = img_loc
            return html[:src_start] + new_src + html[src_end:]

    return None



def image_bytes(v):
    """Suggestion photo: public URL (new) or data URL / base64 (old)."""
    if v.startswith("http"):
        import urllib.request
        return urllib.request.urlopen(urllib.request.Request(v, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
    return base64.b64decode(v.split(",", 1)[-1])

def apply_all():
    sugs = [s for s in get("suggestions", "&status=keep")["suggestions"] if not s["applied"]]
    sugs.sort(key=lambda s: s["ts"] or 0)
    done = []
    for s in sugs:
        page = (s["page"] or "index").strip("/").removesuffix(".html") or "index"
        path = f"{page}.html"
        if not os.path.exists(path):
            print("missing page", path, s["id"]); continue

        html = open(path, encoding="utf-8").read()
        new_html = None
        t = s["type"]
        rv_id = None

        # Extract rv_id from selector
        m = re.search(r'data-rv-id\s*=\s*["\']([^"\']+)["\']', s["selector"] or "")
        if m:
            rv_id = m.group(1)

        if not rv_id:
            print("no rv-id in selector", s["id"]); continue

        if t == "text":
            new_html = replace_inner_html(html, rv_id, s["after"])
        elif t == "image" and s.get("imageBase64"):
            os.makedirs("assets/review-uploads", exist_ok=True)
            out = f"assets/review-uploads/{s['id']}.webp"
            open(out, "wb").write(image_bytes(s["imageBase64"]))
            depth = page.count("/")
            new_src = "../" * depth + out
            new_html = replace_img_src(html, rv_id, new_src)
        elif t == "add" and s.get("imageBase64"):
            os.makedirs("assets/review-uploads", exist_ok=True)
            out = f"assets/review-uploads/{s['id']}.webp"
            open(out, "wb").write(image_bytes(s["imageBase64"]))
            cap = (s.get("after") or "").strip()
            cap = "" if cap == "[photo]" else cap
            esc = cap.replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")
            rid = f'{page}-add-{s["id"][-6:]}'
            figcap = f'<figcaption>{esc}</figcaption>' if esc else ''
            new_el = (f'<section data-rv-id="{rid}" class="rv-photo-block"><div class="wrap"><figure style="margin:0">'
                      f'<img src="{out}" alt="{esc}" loading="lazy" style="display:block;width:100%;height:auto;border-radius:16px">'
                      f'{figcap}</figure></div></section>')
            new_html = insert_after_element(html, rv_id, new_el)
        elif t == "add":
            new_el = f'<p data-rv-id="{page}-add-{s["id"][-6:]}">{s["after"]}</p>'
            new_html = insert_after_element(html, rv_id, new_el)
        elif t == "remove":
            new_html = remove_element(html, rv_id)
        else:
            continue

        if new_html is None:
            print("element not found or no change", s["id"], rv_id); continue

        if new_html == html:
            print("no actual change", s["id"]); continue

        open(path, "w", encoding="utf-8").write(new_html)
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