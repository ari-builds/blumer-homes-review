#!/usr/bin/env python3
"""Surgical HTML editing for Steve's review edits.

Finds the element addressed by a comment (CSS-ish selector captured by
review.js: tag + .class + :nth-of-type chain, id collapses the path, and
[data-rv-id="..."] anchors to the stable data-rv-id attributes committed into
the HTML) and splices a change at exact byte offsets so the diff stays small
and clean. Every other byte of the HTML file is left untouched.

Actions:
  text      plain-text body swap (refused if the element has child tags)
  replace_outer full element HTML swap
  attr      single attribute like src/href/style
  insert    insert value (raw HTML for a new block) right after the element
  remove    remove the whole matched element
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
    """Walk the HTML recording tag positions + nth-of-type selector paths.

    Close tags are matched to the most recent unclosed open tag of the same
    name, so every element gets true byte offsets (start..end). The previous
    version never closed elements (end always pointed at end of file), which
    made text/outer replacements swallow the rest of the page.
    """
    tags = []
    stack = []  # open (non-void) tags waiting for their close tag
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
        t.end = gt + 1 if self_closing else n
        t.self_closing = self_closing
        t.attrs = {}
        for am in re.finditer(
                r'([a-zA-Z_:][-a-zA-Z0-9_:.]*)\s*=\s*("([^"]*)"|\'([^\']*)\')', raw):
            t.attrs[am.group(1).lower()] = \
                am.group(3) if am.group(3) is not None else am.group(4)
        if closing:
            # Close the most recent unclosed open tag of the same name so its
            # end offset is the position right after this close tag.
            for i in range(len(stack) - 1, -1, -1):
                if stack[i].name == name:
                    open_t = stack.pop(i)
                    open_t.end = gt + 1
                    break
        elif not self_closing:
            stack.append(t)
        tags.append(t)
        # nth-of-type among same-name tags seen so far (document order;
        # self-closing tags never enter the stack).
        sib = sum(1 for s in tags if s.name == name)
        t.path = selector_of(name, t.attrs, sib)
        pos = gt + 1
    # Tags left on the stack were never closed: end stays at end of file.
    return tags


def selector_of(name, attrs, nth):
    if attrs.get("id"):
        return "#" + attrs["id"]
    sel = name
    cls = attrs.get("class")
    if cls:
        sel += "".join("." + c for c in cls.split()[:2])
    return sel + ":nth-of-type(%d)" % nth


def sel_matches(sel, tag):
    if sel.startswith("#"):
        return tag.attrs.get("id") == sel[1:]
    base = re.match(r"^[a-zA-Z0-9-]+", sel)
    if base and tag.name != base.group(0).lower():
        return False
    for cls in re.findall(r"\.([a-zA-Z0-9_-]+)", sel):
        if cls not in (tag.attrs.get("class") or "").split():
            return False
    # Attribute selectors, e.g. [data-rv-id="index-211"] (review.js anchors
    # suggestions to data-rv-id first, cssPath only as a fallback).
    for am in re.finditer(r'\[([A-Za-z_:][-A-Za-z0-9_:.]*)\s*=\s*"([^"]*)"\]', sel):
        if tag.attrs.get(am.group(1).lower()) != am.group(2):
            return False
    for am in re.finditer(r'\[([A-Za-z_:][-A-Za-z0-9_:.]*)\]', sel):
        if am.group(1).lower() not in tag.attrs:
            return False
    m = re.search(r":nth-of-type\((\d+)\)", sel)
    if m:
        tm = re.search(r":nth-of-type\((\d+)\)", tag.path)
        if not tm or tm.group(1) != m.group(1):
            return False
    return True


def find_element(text, selector, prefer_text=None):
    tags = parse_offsets(text)
    chain = [c.strip() for c in selector.replace(",", ">").split(">") if c.strip()]
    if not chain:
        return None
    last = chain[-1]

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
            "end": t.end, "name": t.name, "outer": text[t.start:t.end],
            "inner": text[t.body_start:t.end], "attrs": t.attrs,
            "path": t.path}


def apply_edit(text, selector, action, value, attribute=None, prefer_text=None):
    m = find_element(text, selector, prefer_text)
    if not m:
        raise SystemExit(json.dumps({"error": "element not found: " + selector}))
    if action == "text":
        # True inner content excludes the element's own close tag (when it
        # has one) so the close tag is never deleted and never mistaken for
        # a child tag.
        close = "</%s>" % m["name"]
        content_end = m["end"] - len(close) if m["outer"].endswith(close) else m["end"]
        if re.search(r"<[^/!]", text[m["body_start"]:content_end]):
            raise SystemExit(json.dumps({
                "error": "element has child tags; use replace_outer instead",
                "outer": m["outer"][:400]}))
        bs, be = m["body_start"], content_end
        new_inner = html_mod.escape(value, quote=False)
        new_text = text[:bs] + new_inner + text[be:]
        before = text[bs:be].strip()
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
    elif action == "insert":
        # Insert value (raw HTML for a new block, e.g. a photo block) right
        # after the matched element's closing tag.
        new_text = text[:m["end"]] + value + text[m["end"]:]
        before = ""
    elif action == "remove":
        new_text = text[:m["start"]] + text[m["end"]:]
        before = m["outer"]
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
