"""Writes emotes/index.html: every current destiny.gg emote, searchable by name.

The names come from destiny.gg's live emotes.json, read here because the CDN sends no
CORS header. The page links destiny.gg's own emotes.css, so each emote is drawn and
animated exactly as in chat (holiday versions in season). Run again when emotes change:

  python emotes/build.py

Not deployed (export-ignore in .gitattributes).
"""
import html
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

CDN = "https://r2cdn.destiny.gg/emotes/"
HERE = Path(__file__).resolve().parent


def fetch(name):
    req = urllib.request.Request(CDN + name, headers={"User-Agent": "strawwaffle.dev emote list build"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


emotes = json.loads(fetch("emotes.json"))
names = sorted({e["prefix"] for e in emotes}, key=lambda n: (n.lower(), n))
d = datetime.now(timezone.utc)
today = f"{d.day} {d.strftime('%b %Y')}"

tiles = "\n".join(
    f'<li><button type="button" data-n="{html.escape(n.lower())}"><span class="text"><span class="emote" data-e="{html.escape(n)}"></span></span><span class="name">{html.escape(n)}</span></button></li>'
    for n in names
)

page = (HERE / "template.html").read_text(encoding="utf-8")
page = page.replace("{{COUNT}}", str(len(names))).replace("{{DATE}}", today).replace("{{TILES}}", tiles)
(HERE / "index.html").write_text(page, encoding="utf-8", newline="\n")
print(f"{len(names)} emotes -> {HERE / 'index.html'}")
