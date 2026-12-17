#!/usr/bin/env python3
"""Steve review auto-apply loop.

Runs every 10 min (GitHub Actions cron in ari-builds/blumer-homes-review).

Reads new comments via the keyed read API, and for each comment NVIDIA
(nemotron-3-ultra, fallback glm-5.3-flash) decides:

  a. clear + low-risk edit  -> apply in review repo, checker (iPhone 13
     WebKit + desktop), ONE commit "Steve #<id>: <summary>", reply on the
     thread "Done, have a look (version <sha>). Like it? Tap Approve, or
     tell me what to change."
  b. risky ask (pricing, fees, guarantees, legal, deleting a page or
     service, claims/stats, Text Steve links) -> do NOT apply; reply asking
     Steve for his reasoning. When he answers, re-evaluate: apply if now
     clear and safe, else mark "Needs Ariana".
  c. unclear ask -> reply with one short clarifying question.

Approvals (Steve taps Approve or clearly likes it) push the EXACT commit
(cherry-pick) to the official repo ari-builds/blumer-homes-preview after
the checker passes, then notify Ariana (GitHub issue, steve-edits-log.md).

System commands (author=System/Ariana, text prefix):
  RESTORE <sha>          revert working tree to that version (no force-push)
  UNDO                   restore previous version
  REVERT-OFFICIAL <sha>  revert that commit on the official repo
  KEEP-EDIT <issue>      close the Ariana issue (keep the change)

State lives in .review/state.json (committed) so the version panel can
show who asked / approval status / official pushes.
"""
import base64
import io
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from nvidia import chat, chat_json  # noqa: E402
import edit as editor  # noqa: E402

API = "https://superagent-bd01ce0e.base44.app/functions/insight"
SITE = "blumer-homes"
KEY = os.environ["REVIEW_KEY"]
REVIEW_REPO = "ari-builds/blumer-homes-review"
OFFICIAL_REPO = "ari-builds/blumer-homes-preview"
REVIEW_URL = "https://ari-builds.github.io/blumer-homes-review/"
OFFICIAL_URL = "https://ari-builds.github.io/blumer-homes-preview/"
JOBS_REPO = "ari-builds/netclicks-jobs"
TOKEN = os.environ.get("STEVE_TOKEN", "")
RISKY = ("pricing", "price", "cost", "fee", "guarantee", "warranty", "legal",
         "terms", "contract", "deposit", "refund", "insurance", "permit cost",
         "delete", "remove the page", "take down", "remove this service",
         "claims", "faster than", "cheapest", "best builder", "#1", "stats",
         "text steve", "phone number", "sms", "403-923")

STATE_PATH = Path(".review/state.json")
MIRROR = os.environ.get("REVIEW_COMMENTS_URL", "")


def http_json(url, data=None, method=None, headers=None, timeout=60):
    h = {"Accept": "application/vnd.github+json"}
    if TOKEN and "github" in url:
        h["Authorization"] = "Bearer " + TOKEN
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def post_text(url, data, headers=None, timeout=60):
    h = {"Content-Type": "application/json"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, data=data, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def sh(cmd, cwd=None, check=True):
    r = subprocess.run(cmd, cwd=cwd, shell=isinstance(cmd, str),
                       capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError("cmd failed: %s\n%s\n%s" % (cmd, r.stdout[-2000:], r.stderr[-2000:]))
    return r


def load_comments():
    """Primary: keyed read API. Fallback: mirror URL (JSON {comments:[...]})."""
    try:
        j = http_json("%s?action=comments&site=%s&key=%s" % (API, SITE, KEY))
        if isinstance(j, dict) and "comments" in j:
            return j["comments"]
        raise RuntimeError("no comments key: %s" % str(j)[:200])
    except Exception as e:  # noqa: BLE001
        print("keyed read failed (%s)" % str(e)[:200])
        if MIRROR:
            j = http_json(MIRROR)
            return j.get("comments", [])
        raise


def post_reply(parent, text, extra=None):
    ev = {
        "site": SITE, "sessionId": "loop-" + str(int(time.time())),
        "type": "comment", "timestamp": int(time.time() * 1000),
        "pathname": parent.get("page", "/"), "title": "loop reply",
        "userAgent": "netclicks-review-loop/1.0 (+https://ari-builds.github.io)",
        "referrer": REVIEW_URL,
        "text": text[:400],
        "extra": {
            "page": parent.get("page", "/"),
            "selector": parent.get("selector", ""),
            "offsetX": parent.get("offsetX", 0.5),
            "offsetY": parent.get("offsetY", 0.1),
            "text": text[:400],
            "author": "NetClicks",
            "reply_to": parent["id"],
            "suggested_text": (extra or {}).get("suggested_text", ""),
            "status": (extra or {}).get("status"),
        },
    }
    return post_text(API + "?action=events",
                     json.dumps({"events": [ev]}).encode(),
                     headers={"Content-Type": "text/plain",
                              "X-NC-Test": "1"})


def load_state():
    if STATE_PATH.exists():
        return json.loads(STATE_PATH.read_text())
    return {"comments": {}, "official": [], "runs": 0}


def save_state(st):
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(st, indent=1))


# ---------------- classification ----------------

CLASSIFY_PROMPT = """You triage feedback comments from Steve (the client, a home builder)
about his website preview. Decide ONE category.

RISKY (do not auto-apply): anything about pricing, fees, deposits, guarantees,
warranties, legal or terms text, deleting a page or a whole service, claims or
statistics (fastest/cheapest/best/#1/years of experience numbers), or anything
touching the "Text Steve" links/phone number.

CLEAR (safe to auto-apply): simple text changes, photo swaps, reordering items,
colour tweaks, adding or removing a small item (headline, bullet, card),
fixing a typo, changing a button label, adding a section heading.

UNCLEAR: you cannot tell what exactly should change or where.

Reply ONLY JSON: {"category": "clear|risky|unclear",
 "summary": "<=8 word summary of the change",
 "edit": null or {"selector": "<css selector from the comment>",
                  "action": "text|replace_outer|attr",
                  "attribute": "src|href|style or null",
                  "value": "<new text/html/attr value>"},
 "question": "<only for unclear: one short clarifying question>",
 "reason": "<one line why>"}"""

ASK_WHY_PROMPT = """Steve was asked WHY he wants a change (it looked risky: pricing,
legal, deletion, stats, or Text Steve link). He replied. Decide if his answer
makes the change clear and safe now.

Still risky if it changes prices/fees/guarantees/legal wording, deletes a page
or service, adds claims/stats, or touches Text Steve links - even with a
reason (those need Ariana: mark "ariana").

Reply ONLY JSON: {"category": "clear|risky|ariana|unclear",
 "summary": "<=8 word summary",
 "edit": null or {"selector": "...", "action": "text|replace_outer|attr",
                  "attribute": null, "value": "..."},
 "question": "<only if still unclear>",
 "reason": "<one line>"}"""

APPROVAL_PROMPT = """Steve was shown an applied change and asked to Approve or ask
for changes. His reply follows. Is this an approval (he likes it / approve /
looks good / perfect) or a change request or something else?
Reply ONLY JSON: {"verdict": "approve|change|other", "reason": "<one line>"}"""


def classify(comment, thread):
    """comment: top-level; thread: list including replies."""
    steve_replies = [r["text"] for r in thread
                     if r.get("author") == "Steve" and r["id"] != comment["id"]]
    asked_before = comment["id"] in STATE["comments"] and \
        STATE["comments"][comment["id"]].get("status") == "asked"
    prompt = (ASK_WHY_PROMPT if asked_before else CLASSIFY_PROMPT) + "\n\n"
    prompt += "Page: %s\nCommented element selector: %s\n" % (
        comment.get("page", "/"), comment.get("selector", ""))
    if comment.get("suggested_text"):
        prompt += "Steve's suggested new text: %r\n" % comment["suggested_text"]
    prompt += "Steve's comment: %r\n" % comment["text"]
    if steve_replies:
        prompt += "Steve's follow-up answers: %s\n" % json.dumps(steve_replies)
    if comment.get("page"):
        page_file = page_to_file(comment["page"])
        if Path(page_file).exists():
            src = Path(page_file).read_text()
            sel = comment.get("selector") or ""
            ctx = element_context(src, sel)
            prompt += ("Current element HTML (if found):\n%s\n" % ctx)
    res = chat_json([{"role": "user", "content": prompt}])
    if "_raw" in res:
        return {"category": "unclear", "question":
                "Could you tell me a bit more about what you'd like changed here?",
                "reason": "model output unparsable"}
    return res


def element_context(src, sel):
    try:
        m = editor.find_element(src, sel)
        return m["outer"][:1200] if m else "(not found)"
    except Exception:  # noqa: BLE001
        return "(selector parse failed)"


def page_to_file(page):
    p = (page or "/").lstrip("/")
    if not p or p == "/" or p.endswith("/"):
        p = (p or "") + "index.html"
    if not p.endswith(".html"):
        p += ".html"
    return p


# ---------------- applying ----------------

def apply_and_commit(comment, edit_spec, summary):
    page_file = page_to_file(comment.get("page", "/"))
    if not Path(page_file).exists():
        return None, "page file %s not found" % page_file
    src = Path(page_file).read_text()
    try:
        new_src, before, after = editor.apply_edit(
            src, edit_spec["selector"], edit_spec["action"], edit_spec["value"],
            attribute=edit_spec.get("attribute"),
            prefer_text=(comment.get("suggested_text") or comment["text"])[:60])
    except SystemExit as e:
        return None, "edit refused: %s" % e
    Path(page_file).write_text(new_src)
    msg = "Steve #%s: %s" % (comment["id"], summary)
    sh(["git", "add", page_file])
    sh(["git", "-c", "user.name=netclicks-runner",
        "-c", "user.email=runner@netclicksbyari.tech", "commit", "-m", msg])
    sha = sh(["git", "rev-parse", "HEAD"]).stdout.strip()
    return {"sha": sha, "file": page_file, "before": before, "after": after,
            "summary": summary, "msg": msg}, None


def git_push():
    r = sh(["git", "push", "origin", "main"], check=False)
    if r.returncode != 0:
        # pull-rebase in case the mirror loop raced us, then retry
        sh(["git", "pull", "--rebase", "origin", "main"], check=False)
        sh(["git", "push", "origin", "main"])
    return sh(["git", "rev-parse", "origin/main"]).stdout.strip()


def wait_pages_deploy(repo, before_sha, max_wait=300):
    """Wait until GitHub Pages built a commit newer than before_sha."""
    url = "https://api.github.com/repos/%s/pages/builds/latest" % repo
    t0 = time.time()
    while time.time() - t0 < max_wait:
        try:
            b = http_json(url)
            if b.get("status") == "built" and b.get("commit") != before_sha:
                return True
        except Exception:  # noqa: BLE001
            pass
        time.sleep(15)
    return False


# ---------------- screenshots ----------------

def shoot(url, out_prefix):
    """Playwright screenshots (iphone13 webkit + desktop) -> base64 list."""
    script = HERE / "shots.py"
    r = subprocess.run([sys.executable, str(script), url, out_prefix],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print("shots failed:", r.stderr[-500:])
        return [], []
    d = json.loads(r.stdout)
    return d["iphone13"], d["desktop"]


# ---------------- official repo ops ----------------

def official_clone():
    work = Path("/tmp/official-" + str(int(time.time())))
    url = "https://x-access-token:%s@github.com/%s.git" % (TOKEN, OFFICIAL_REPO)
    sh(["git", "clone", url, str(work)])
    sh(["git", "config", "user.name", "netclicks-runner"], cwd=str(work))
    sh(["git", "config", "user.email", "runner@netclicksbyari.tech"], cwd=str(work))
    return work


def push_approved(st, cid, c, rec):
    """Cherry-pick the exact review commit onto the official repo."""
    rec_sha = rec["sha"]
    work = official_clone()
    try:
        sh(["git", "remote", "add", "review",
            "https://x-access-token:%s@github.com/%s.git" % (TOKEN, REVIEW_REPO)],
           cwd=str(work))
        sh(["git", "fetch", "review", "main"], cwd=str(work))
        r = sh(["git", "cherry-pick", rec_sha], cwd=str(work), check=False)
        if r.returncode != 0:
            sh(["git", "cherry-pick", "--abort"], cwd=str(work), check=False)
            return None, "cherry-pick conflict on official repo - needs manual"
        sh(["git", "push", "origin", "main"], cwd=str(work))
        osha = sh(["git", "rev-parse", "HEAD"], cwd=str(work)).stdout.strip()
        diff = sh(["git", "show", "--format=", osha], cwd=str(work)).stdout
        return {"sha": osha, "diff": diff}, None
    finally:
        sh(["rm", "-rf", str(work)], check=False)


def open_ariana_issue(c, rec, official, before_shots, after_shots):
    """Issue in netclicks-jobs labeled steve-edit with screenshots + links."""
    title = "Steve edit #%s: %s" % (c["id"], rec["summary"])
    # screenshots into jobs repo so the issue can embed them
    shots_md = ""
    try:
        for name, b64 in (("before", before_shots), ("after", after_shots)):
            for i, s in enumerate(b64[:2]):
                path = "jobs-dec10/screenshots/steve-edit-%s-%s-%d.png" % (c["id"], name, i)
                put_file(JOBS_REPO, path, base64.b64decode(s),
                         "steve-edit #%s %s screenshot" % (c["id"], name))
                shots_md += "![%s %s](https://raw.githubusercontent.com/%s/main/%s)\n" % (
                    name, ["iPhone 13", "desktop"][i], JOBS_REPO, path)
    except Exception as e:  # noqa: BLE001
        print("screenshot upload failed:", e)
    keep_real = "%s?me=ariana&review=%s&keep=%s" % (REVIEW_URL, KEY, c["id"])
    revert_real = "%s?me=ariana&review=%s&revert=%s" % (REVIEW_URL, KEY, official["sha"])
    body = (
        "Steve approved comment #%s and it is now live on %s (commit `%s`).\n\n"
        "### Steve's comment\n> %s\n\n"
        "### Change\n- Page: `%s`\n- Element: `%s`\n- Before: `%s`\n- After: `%s`\n\n"
        "### Diff\n```diff\n%s```\n\n%s\n"
        "### Your call\n- [Keep it](%s) - closes this issue, change stays live.\n"
        "- [Change/undo](%s) - opens the keyed review link that reverts this "
        "commit on the official repo (a revert commit, history kept).\n\n"
        "_Reply in Steve's comment thread #%s if you want to discuss first._"
        % (c["id"], OFFICIAL_URL, official["sha"], c["text"], rec["file"],
           c.get("selector", ""), rec["before"][:120], rec["after"][:120],
           official["diff"][:3000], shots_md, keep_real, revert_real, c["id"]))
    labels = ["steve-edit"]
    try:
        http_json("https://api.github.com/repos/%s/labels" % JOBS_REPO,
                  data=json.dumps({"name": "steve-edit",
                                   "color": "2E7D5B"}).encode(),
                  method="POST")
    except Exception:  # noqa: BLE001
        pass
    d = http_json("https://api.github.com/repos/%s/issues" % JOBS_REPO,
                  data=json.dumps({"title": title, "body": body[:60000],
                                   "labels": labels}).encode(), method="POST")
    return d.get("html_url", "(issue url failed)"), d.get("number")


def put_file(repo, path, content_bytes, msg):
    url = "https://api.github.com/repos/%s/contents/%s" % (repo, path)
    body = {"message": msg, "content": base64.b64encode(content_bytes).decode()}
    try:
        cur = http_json(url + "?ref=main")
        body["sha"] = cur["sha"]
    except Exception:  # noqa: BLE001
        pass
    http_json(url, data=json.dumps(body).encode(), method="PUT")


def revert_official(sha):
    work = official_clone()
    try:
        r = sh(["git", "revert", "--no-edit", sha], cwd=str(work), check=False)
        if r.returncode != 0:
            sh(["git", "revert", "--abort"], cwd=str(work), check=False)
            return None, "revert conflict on official repo"
        sh(["git", "push", "origin", "main"], cwd=str(work))
        return sh(["git", "rev-parse", "HEAD"], cwd=str(work)).stdout.strip(), None
    finally:
        sh(["rm", "-rf", str(work)], check=False)


def append_edit_log(line):
    put_file_text = None
    url = "https://api.github.com/repos/%s/contents/jobs-dec10/steve-edits-log.md" % JOBS_REPO
    try:
        cur = http_json(url + "?ref=main")
        content = base64.b64decode(cur["content"]).decode()
        sha = cur["sha"]
    except Exception:  # noqa: BLE001
        content = "# Steve edits log\n"
        sha = None
    content = content.rstrip("\n") + "\n" + line + "\n"
    body = {"message": "steve-edits-log: " + line[:80], "content":
            base64.b64encode(content.encode()).decode()}
    if sha:
        body["sha"] = sha
    http_json(url, data=json.dumps(body).encode(), method="PUT")


def close_issue(num):
    try:
        http_json("https://api.github.com/repos/%s/issues/%s" % (JOBS_REPO, num),
                  data=json.dumps({"state": "closed"}).encode(), method="PATCH")
    except Exception as e:  # noqa: BLE001
        print("close issue failed:", e)


# ---------------- main ----------------

STATE = load_state()


def thread_for(comments, cid):
    return [c for c in comments if c["id"] == cid or c.get("reply_to") == cid]


def newest_first(comments):
    return sorted(comments, key=lambda c: c.get("ts", 0), reverse=True)


def process():
    global STATE
    comments = load_comments()
    print("loaded %d comments" % len(comments))
    actions = 0
    for c in comments:
        rec = STATE["comments"].get(c["id"])
        if rec and rec.get("done"):
            continue
        # system commands
        if (c.get("author") in ("System", "Ariana", "NetClicks")) and \
                re.match(r"^(RESTORE|UNDO|REVERT-OFFICIAL|KEEP-EDIT)", c["text"]):
            handle_system(c)
            continue
        if c.get("reply_to"):
            handle_reply(comments, c)
            actions += 1
            continue
        # new top-level comment -> triage
        verdict = classify(c, thread_for(comments, c["id"]))
        cat = verdict.get("category", "unclear")
        summary = (verdict.get("summary") or "change")[:80]
        print("comment %s -> %s (%s)" % (c["id"], cat, summary))
        if cat == "clear" and verdict.get("edit"):
            rec = apply_and_reply(c, verdict)
        elif cat == "risky":
            post_reply(c, "Happy to change this. What's the reason behind it, "
                          "so I get it right?")
            STATE["comments"][c["id"]] = {"status": "asked", "done": False,
                                          "ts": time.time(), "page": c.get("page"),
                                          "text": c["text"]}
        elif cat == "ariana":
            STATE["comments"][c["id"]] = {"status": "ariana", "done": True,
                                          "ts": time.time(), "page": c.get("page"),
                                          "text": c["text"],
                                          "reason": verdict.get("reason", "")}
            post_reply(c, "This one needs Ariana. She has the details: %s"
                       % verdict.get("reason", ""))
        else:
            q = verdict.get("question") or \
                "Could you tell me a bit more about what you'd like changed here?"
            post_reply(c, q)
            STATE["comments"][c["id"]] = {"status": "clarify", "done": False,
                                          "ts": time.time(), "page": c.get("page"),
                                          "text": c["text"]}
        actions += 1
        if actions >= 3:  # small pieces per run
            break
    STATE["runs"] = STATE.get("runs", 0) + 1
    save_state(STATE)
    if actions:
        sh(["git", "add", ".review/state.json"])
        if sh(["git", "status", "--porcelain"], check=False).stdout.strip():
            sh(["git", "-c", "user.name=netclicks-runner",
                "-c", "user.email=runner@netclicksbyari.tech",
                "commit", "-m", "loop: state update"])
            git_push()
    print("processed %d comments" % actions)


def apply_and_reply(c, verdict):
    before_head = sh(["git", "rev-parse", "HEAD"]).stdout.strip()
    rec, err = apply_and_commit(c, verdict["edit"], verdict.get("summary", "change"))
    if err:
        post_reply(c, "I couldn't apply that one safely (%s). Want to try "
                      "wording it differently?" % err[:120])
        STATE["comments"][c["id"]] = {"status": "failed", "done": True,
                                      "ts": time.time(), "error": err}
        return rec
    pushed = git_push()
    ok_deploy = wait_pages_deploy(REVIEW_REPO, before_head)
    before_b64 = shoot(REVIEW_URL + page_to_file(c.get("page", "/")) + "?v=" + rec["sha"][:7], "pre")
    after_b64 = shoot(REVIEW_URL + page_to_file(c.get("page", "/")) + "?v=" + rec["sha"][:7], "post")
    ck = checker(c, rec, before_b64, after_b64)
    STATE["comments"][c["id"]] = {
        "status": "applied" if ck.get("pass") else "failed",
        "done": False, "sha": rec["sha"], "ts": time.time(),
        "summary": rec["summary"], "page": c.get("page"), "file": rec["file"],
        "text": c["text"], "before": rec["before"][:200], "after": rec["after"][:200],
        "check": ck.get("reason", "")[:200],
    }
    if ck.get("pass"):
        post_reply(c, "Done, have a look (version %s). Like it? Tap Approve, "
                      "or tell me what to change." % rec["sha"][:7])
    else:
        post_reply(c, "I applied it but the checker flagged something (%s). "
                      "I held off marking it ready - tell me what you see."
                      % ck.get("reason", "")[:120])
    return rec


def checker(c, rec, before, after):
    spec = {"before_shots": before, "after_shots": after,
            "change": rec["summary"] + " on " + rec["file"]}
    r = subprocess.run([sys.executable, str(HERE / "check.py")],
                       input=json.dumps(spec).encode(), capture_output=True)
    try:
        return json.loads(r.stdout.decode() or "{}")
    except json.JSONDecodeError:
        return {"pass": False, "reason": "checker crashed"}


def handle_reply(comments, r):
    """Replies: approvals, change requests, answers to why-questions."""
    top = next((c for c in comments if c["id"] == r["reply_to"]), None)
    if not top:
        return
    rec = STATE["comments"].get(top["id"], {})
    if r.get("author") != "Steve":
        return
    if rec.get("status") == "applied" and not rec.get("done"):
        v = chat_json([{"role": "user", "content": APPROVAL_PROMPT +
                        "\n\nReply: %r" % r["text"]}])
        if v.get("verdict") == "approve":
            go_live(top, rec)
        elif v.get("verdict") == "change":
            # treat as a fresh change request against same element
            verdict = classify(top, thread_for(comments, top["id"]))
            if verdict.get("category") == "clear" and verdict.get("edit"):
                apply_and_reply(top, verdict)
            else:
                post_reply(top, "Got it. " + (verdict.get("question") or
                           "What would you like it to say instead?"))
            STATE["comments"][top["id"]]["done"] = False
    elif rec.get("status") in ("asked", "clarify") and not rec.get("done"):
        verdict = classify(top, thread_for(comments, top["id"]))
        cat = verdict.get("category")
        if cat == "clear" and verdict.get("edit"):
            apply_and_reply(top, verdict)
        elif cat == "ariana":
            STATE["comments"][top["id"]] = dict(rec, status="ariana", done=True,
                                                reasoning=r["text"][:300])
            post_reply(top, "Thanks - that helps me understand it. This one "
                            "still needs Ariana, so I've flagged it for her "
                            "with your reasoning.")
        else:
            post_reply(top, verdict.get("question") or
                       "Thanks. Could you give me one more detail?")
            STATE["comments"][top["id"]] = dict(rec, status="clarify")


def go_live(top, rec):
    """Approve: push exact commit to official repo, notify Ariana."""
    before_b64 = shoot(REVIEW_URL + page_to_file(top.get("page", "/")), "pre")
    official, err = push_approved(STATE, top["id"], top, rec)
    if err:
        post_reply(top, "Almost there - the copy to the live site hit a snag "
                        "(%s). Ariana will sort it shortly." % err[:120])
        STATE["comments"][top["id"]] = dict(rec, status="applied", done=True,
                                            official_error=err)
        return
    after_b64 = shoot(OFFICIAL_URL + page_to_file(top.get("page", "/")), "post")
    issue_url, issue_num = open_ariana_issue(
        top, rec, official, before_b64, after_b64)
    line = ("- %s | #%s %s | review %s -> official %s | %s | approved by Steve %s"
            % (time.strftime("%Y-%m-%d %H:%M"), top["id"], rec["summary"],
               rec["sha"][:7], official["sha"][:7], issue_url,
               time.strftime("%Y-%m-%d %H:%M")))
    append_edit_log(line)
    STATE["comments"][top["id"]] = dict(rec, status="live", done=True,
                                        official_sha=official["sha"],
                                        issue=issue_num, issue_url=issue_url)
    post_reply(top, "Live on the official site (version %s). I let Ariana "
                    "know." % official["sha"][:7])
    STATE["official"].append({"sha": official["sha"], "review_sha": rec["sha"],
                              "id": top["id"], "summary": rec["summary"],
                              "ts": time.time(), "issue": issue_num})


def handle_system(c):
    t = c["text"].strip()
    if t.startswith("RESTORE"):
        sha = t.split()[1] if len(t.split()) > 1 else ""
        restore_to(sha, c)
    elif t.startswith("UNDO"):
        sh(["git", "pull", "--rebase", "origin", "main"], check=False)
        log = sh(["git", "log", "--format=%H %s", "-30"]).stdout.strip().splitlines()
        prev = next((l.split()[0] for l in log[1:]
                     if l.split(" ", 1)[1].startswith(("Steve #", "Restore to"))), None)
        restore_to(prev, c)
    elif t.startswith("REVERT-OFFICIAL"):
        sha = t.split()[1]
        nsha, err = revert_official(sha)
        if err:
            post_reply(c, "Could not revert %s on the official site (%s)."
                       % (sha[:7], err[:100]))
        else:
            post_reply(c, "Reverted %s on the official site (revert commit %s)."
                       % (sha[:7], nsha[:7]))
            STATE["official"].append({"revert_of": sha, "sha": nsha,
                                      "ts": time.time(), "summary": "revert"})
    elif t.startswith("KEEP-EDIT"):
        num = re.search(r"\d+", t)
        if num:
            close_issue(num.group(0))
            post_reply(c, "Kept. Issue closed.")
    STATE["comments"][c["id"]] = {"status": "system", "done": True,
                                  "ts": time.time()}
    save_state(STATE)


def restore_to(sha, c):
    if not sha:
        post_reply(c, "Which version should I restore? Open History and tap "
                      "Restore on one of the versions.")
        return
    sh(["git", "pull", "--rebase", "origin", "main"], check=False)
    r = sh(["git", "checkout", sha, "--", "*.html", "assets", "img", "src",
            "work", "sitemap.xml", "robots.txt"], check=False)
    if r.returncode != 0:
        post_reply(c, "Couldn't restore %s." % sha[:7])
        return
    # keep review mode intact on every page
    inject = HERE / "inject.py"
    subprocess.run([sys.executable, str(inject)], capture_output=True)
    sh(["git", "add", "-A"])
    sh(["git", "-c", "user.name=netclicks-runner",
        "-c", "user.email=runner@netclicksbyari.tech", "commit",
        "-m", "Restore to %s (Steve request #%s)" % (sha[:7], c.get("id", ""))])
    git_push()
    post_reply(c, "Restored to version %s. History is kept, nothing was "
                  "deleted." % sha[:7])
    STATE["comments"][c["id"]] = {"status": "system", "done": True,
                                  "ts": time.time(), "restored": sha}


if __name__ == "__main__":
    process()
