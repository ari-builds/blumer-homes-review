#!/usr/bin/env python3
"""Surgical HTML editing for Steve's review edits.

Finds the element addressed by a comment (CSS-ish selector captured by
review.js: tag + .class + :nth-of-type chain, id collapses the path) and
splices a change at exact byte offsets so the diff stays small and clean.
Actions: text (plain-text body swap), replace_outer (full element HTML),
attr (single attribute like src/href/style).
"""
import html as html_mod
import json
import re
import sys


class Tag:
    __slots__ = ("name", "start", "tag_end", "body_start", "end", "attrs",
                 "path", "self_closing")


VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
        "meta", "param", "source", "track", "wbr"}


def parse_offsets(text):
    """Walk the HTML recording tag positions + nth-of-type selector paths."""
    tags = []
    stack = []
    pos = 0
    n = len(text)
    while pos < n:
        lt = text.find("<", pos)
        if lt < 0:
            break
        if text.startswith("<!--", lt):
            end = text.find("-->", lt)
            pos = (end + 3) if end >= 0 else n
            continue
        m = re.match(r"<\s*(/?)\s*([a-zA-Z][a-zA-Z0-9-]*)", text[lt:])
        if not m:
            pos = lt + 1
            continue
        closing = m.group(1) == "/"
        name = m.group(2).lower()
        gt = text.find(">", lt)
        if gt < 0:
            break
        raw = text[lt:gt + 1]
        if raw.startswith("<!") or raw.startswith("<?"):
            pos = gt + 1
            continue
        self_closing = raw.rstrip().endswith("/>") or name in VOID
        t = Tag()
        t.name = name
        t.start = lt
        t.tag_end = gt + 1
        t.body_start = gt + 1
        t.self_closing = self_closing
        t.attrs = {}
        for am in re.finditer(
                r'([a-zA-Z_:][-a-zA-Z0-9_:.]*)\s*=\s*("([^"]*)"|\'([^\']*)\')', raw):
            t.attrs[am.group(1).lower()] = \
                am.group(3) if am.group(3) is not None else am.group(4)
        if self_closing:
            t.end = gt + 1
        else:
            t.end = n  # patched when its close tag is seen
            stack.append(t)
        sib = sum(1 for s in tags if s.name == name and s.start < lt)
        # nth-of-type counts only same-parent siblings; parent = current stack top
        sib = sum(1 for s in stack[:-1] if s.name == name) + 1
        if not closing and not self_closing:
            sib = sum(1 for s in stack if s.name == name)  # includes self
        t.path = selector_of(name, t.attrs, sib)
        tags.append(t)
        pos = gt + 1
    for t in stack:
        t.end = n
    return tags


def selector_of(name, attrs, nth):
    if attrs.get("id"):
        return "#" + attrs["id"]
    sel = name
    cls = attrs.get("class")
    if cls:
        sel += "".join("." + c for c in cls.split()[:2])
    return sel + ":nth-of-type(%d)" % nth


def find_element(text, selector, prefer_text=None):
    tags = parse_offsets(text)
    chain = [c.strip() for c in selector.replace(",", ">").split(">") if c.strip()]
    if not chain:
        return None
    last = chain[-1]

    def sel_matches(sel, tag):
        if sel.startswith("#"):
            return tag.attrs.get("id") == sel[1:]
        base = re.match(r"^[a-zA-Z0-9-]+", sel)
        if base and tag.name != base.group(0).lower():
            return False
        for cls in re.findall(r"\.([a-zA-Z0-9_-]+)", sel):
            if cls not in (tag.attrs.get("class") or "").split():
                return False
        m = re.search(r":nth-of-type\((\d+)\)", sel)
        if m:
            tm = re.search(r":nth-of-type\((\d+)\)", tag.path)
            if not tm or tm.group(1) != m.group(1):
                return False
        return True

    cands = []
    for i, t in enumerate(tags):
        if not sel_matches(last, t):
            continue
        score = 1
        # real ancestors: opened before i and closed after i
        anc = [u for u in tags[:i]
               if not u.self_closing and u.body_start <= t.start and u.end >= t.end]
        ci = len(chain) - 2
        for a in reversed(anc):
            if ci < 0:
                break
            if sel_matches(chain[ci], a):
                score += 3
            ci -= 1
        if prefer_text:
            body = re.sub(r"<[^>]+>", " ", text[t.body_start:t.end])
            if prefer_text[:40].lower() in body.lower():
                score += 5
        cands.append((score, i))
    if not cands:
        return None
    cands.sort(key=lambda c: (-c[0], c[1]))
    t = tags[cands[0][1]]
    return {"start": t.start, "tag_end": t.tag_end, "body_start": t.body_start,
            "end": t.end, "outer": text[t.start:t.end],
            "inner": text[t.body_start:t.end], "attrs": t.attrs,
            "path": t.path}


def apply_edit(text, selector, action, value, attribute=None, prefer_text=None):
    m = find_element(text, selector, prefer_text)
    if not m:
        raise SystemExit(json.dumps({"error": "element not found: " + selector}))
    bs, be = m["body_start"], m["body_start"] + len(m["inner"])
    if action == "text":
        if "<" in m["inner"]:
            raise SystemExit(json.dumps({
                "error": "element has child tags; use replace_outer instead",
                "outer": m["outer"][:400]}))
        new_inner = html_mod.escape(value, quote=False)
        new_text = text[:bs] + new_inner + text[be:]
        before = m["inner"].strip()
    elif action == "replace_outer":
        new_text = text[:m["start"]] + value + text[m["end"]:]
        before = m["outer"]
    elif action == "attr":
        if not attribute:
            raise SystemExit(json.dumps({"error": "attr requires attribute"}))
        raw = text[m["start"]:m["tag_end"]]
        pat = re.compile(
            r'(%s)\s*=\s*("([^"]*)"|\'([^\']*)\')' % re.escape(attribute), re.I)
        pm = pat.search(raw)
        if pm:
            new_raw = raw[:pm.start()] + '%s="%s"' % (
                pm.group(1), value.replace('"', "&quot;")) + raw[pm.end():]
            before = "%s=%s" % (attribute, pm.group(2))
        else:
            new_raw = raw[:len(raw) - 1] + ' %s="%s">' % (
                attribute, value.replace('"', "&quot;"))
            before = attribute + "=(none)"
        new_text = text[:m["start"]] + new_raw + text[m["tag_end"]:]
    else:
        raise SystemExit(json.dumps({"error": "unknown action " + action}))
    return new_text, str(before)[:400], str(value)[:400]


if __name__ == "__main__":
    spec = json.load(sys.stdin)
    with open(spec["file"], encoding="utf-8") as fh:
        text = fh.read()
    new_text, before, after = apply_edit(
        text, spec["selector"], spec["action"], spec["value"],
        attribute=spec.get("attribute"), prefer_text=spec.get("prefer_text"))
    with open(spec["file"], "w", encoding="utf-8") as fh:
        fh.write(new_text)
    print(json.dumps({"ok": True, "before": before, "after": after}))
