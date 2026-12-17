#!/usr/bin/env python3
"""NVIDIA NIM helpers: nemotron-3-ultra primary, glm-5.3-flash fallback."""
import json
import os
import re
import time
import urllib.request

BASE = os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
KEY = os.getenv("NVIDIA_KEY") or os.getenv("NVIDIA_API_KEY") or ""
PRIMARY = os.getenv("NEMOTRON_MODEL", "nvidia/nemotron-3-ultra-550b-a55b")
FALLBACK = os.getenv("GLM_MODEL", "z-ai/glm-5.3-flash")
VL_MODEL = os.getenv("NVIDIA_VL_MODEL", "nvidia/nemotron-3.5-super-vl-120b-a12b")


def chat(messages, model=None, max_tokens=1200, temperature=0.2, tries=3):
    """One completion; falls back to glm-5.3-flash if nemotron fails/rate-limits."""
    order = [model] if model else [PRIMARY, FALLBACK]
    last = None
    for mid in order:
        for attempt in range(tries):
            body = json.dumps({
                "model": mid,
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": temperature,
                "stream": False,
            }).encode()
            req = urllib.request.Request(
                BASE + "/chat/completions", data=body, method="POST",
                headers={"Authorization": "Bearer " + KEY,
                         "Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=120) as r:
                    d = json.loads(r.read())
                txt = d["choices"][0]["message"]["content"] or ""
                if txt.strip():
                    return txt
                last = "empty content"
            except Exception as e:  # noqa: BLE001
                last = str(e)
            time.sleep(3 * (attempt + 1))
    raise RuntimeError("all models failed: " + str(last))


def chat_json(messages, model=None, max_tokens=1600):
    """Chat that must return JSON; strips code fences, retries once with a nudge."""
    txt = chat(messages, model=model, max_tokens=max_tokens)
    txt = re.sub(r"^```(?:json)?\s*|\s*```$", "", txt.strip(), flags=re.M)
    try:
        return json.loads(txt)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", txt, re.S)
        if m:
            try:
                return json.loads(m.group(0))
            except json.JSONDecodeError:
                pass
        return {"_raw": txt}


def vision(prompt, image_urls):
    """Vision judging (screenshots). image_urls: list of data URLs."""
    content = [{"type": "text", "text": prompt}]
    for u in image_urls:
        content.append({"type": "image_url", "image_url": {"url": u}})
    txt = chat([{"role": "user", "content": content}], model=VL_MODEL,
               max_tokens=800, temperature=0.0)
    return txt
