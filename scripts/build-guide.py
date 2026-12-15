#!/usr/bin/env python3
"""Build docs/index.html (the one-file guide page) from the kit files.

Usage (from anywhere):  python3 -I scripts/build-guide.py

Reads skills/cockpit/cockpit-template.html, skills/cockpit/SKILL.md, skills/cockpit/check.py,
PROMPTS.md and the shell docs/guide.src.html. The inline text blocks in the output are exact
copies of those files; only "</script" and "<!--" are escaped inside them, and the page reverses
that at load (and warns if a copy does not round-trip to the same length).
"""
import html
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHELL = ROOT / "docs" / "guide.src.html"
OUT = ROOT / "docs" / "index.html"
# key: (path in the repo, download file name, MIME type)
FILES = {
    "tpl": ("skills/cockpit/cockpit-template.html", "cockpit-template.html", "text/html"),
    "skill": ("skills/cockpit/SKILL.md", "SKILL.md", "text/markdown"),
    "check": ("skills/cockpit/check.py", "check.py", "text/x-python"),
    "prompts": ("PROMPTS.md", "PROMPTS.md", "text/markdown"),
}


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def embed(text, name):
    if re.search(r"<\\/script", text, re.I) or "<\\!--" in text:
        sys.exit(f"{name} already contains an escape sequence; the round trip would not be exact")
    out = re.sub(r"</(script)", r"<\\/\1", text, flags=re.I).replace("<!--", "<\\!--")
    assert not re.search(r"</script", out, re.I) and "<!--" not in out
    return out


def utf16_len(text):
    return len(text.encode("utf-16-le")) // 2


def kb(text):
    return f"{len(text.encode('utf-8')) / 1024:.0f} KB"


def prompts_html(md):
    parts = re.split(r"^## ", md, flags=re.M)[1:]
    cards = []
    for i, part in enumerate(parts):
        head, _, rest = part.partition("\n")
        m = re.search(r"```text\n(.*?)\n```", rest, re.S)
        if not m:
            continue
        intro = " ".join(l.strip() for l in rest[: m.start()].strip().splitlines() if l.strip())
        pid = f"prompt-{i}"
        cards.append(
            f'<article class="prompt"><div class="phead"><h3>{html.escape(head.strip())}</h3>'
            f'<button type="button" class="btn" data-copy="{pid}">Copy prompt</button></div>'
            + (f"<p>{html.escape(intro)}</p>" if intro else "")
            + f'<pre id="{pid}" tabindex="0">{html.escape(m.group(1))}</pre></article>'
        )
    return "\n".join(cards)


texts = {k: read(v[0]) for k, v in FILES.items()}
page = SHELL.read_text(encoding="utf-8")
page = page.replace("@@PROMPTS@@", prompts_html(texts["prompts"]))
for k, (rel, name, mime) in FILES.items():
    page = page.replace(f"@@SIZE_{k.upper()}@@", kb(texts[k]))
    block = (
        f'<script type="text/plain" id="src-{k}" data-name="{name}" data-path="{rel}" '
        f'data-mime="{mime}" data-len="{utf16_len(texts[k])}">{embed(texts[k], rel)}</script>'
    )
    page = page.replace(f"@@BLOCK_{k.upper()}@@", block)
left = re.findall(r"@@[A-Z_]+@@", page)
if left:
    sys.exit(f"unfilled placeholders: {left}")
OUT.write_text(page, encoding="utf-8")
print(f"{OUT.relative_to(ROOT)} written: {kb(page)}; blocks: "
      + ", ".join(f"{v[0]} {kb(texts[k])}" for k, v in FILES.items()))
