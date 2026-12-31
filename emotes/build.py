"""Writes emotes/index.html and emotes/versions.json.

index.html: every current destiny.gg emote, searchable by name. The names come from
destiny.gg's live emotes.json, read here because the CDN sends no CORS header. The page
links destiny.gg's own emotes.css, so each emote is drawn and animated as in chat.

versions.json: every picture each emote has had since Oct 2020 (normal, holiday and April
Fools, and removed emotes; not the ones that were only up for a few hours, which are tests), from the emote history DGG DVR keeps and serves at
/dgg-dvr/data/emote-history/img/. Themes and credits come from the Age of Emotes catalog
and emotegate's research data. Run again when emotes change (and after DGG DVR's history
has caught up):

  python emotes/build.py

Not deployed (export-ignore in .gitattributes).
"""
import html
import json
import re
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

CDN = "https://r2cdn.destiny.gg/emotes/"
HERE = Path(__file__).resolve().parent
WS = HERE.parent.parent  # the strawwaffle workspace
HIST = WS / "dgg-dvr" / "site" / "data" / "emote-history"
CLEAN = WS / "emotegate" / "research" / "data" / "emotes_clean.json"
IMAGES = WS / "emotegate" / "research" / "data" / "images.json"
CATALOG = WS / "age-of-emotes" / "content" / "emote-versions.catalog.json"
THEMES = {"normal": 1, "christmas": 2, "halloween": 3, "pride": 4}  # 5 is April Fools (from emotes.json)
MIN_UP_S = 12 * 3600


def fetch(name):
    req = urllib.request.Request(CDN + name, headers={"User-Agent": "strawwaffle.dev emote list build"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


# --- Names: the live list, and history names mapped onto one name per emote ---------------
live = sorted({e["prefix"] for e in json.loads(fetch("emotes.json"))}, key=lambda n: (n.lower(), n))
clean = load(CLEAN) + load(CLEAN.with_name("emotes_brief.json"))  # the second: up for a day or two, April Fools
canon = {}
for e in clean:
    for a in [e["name"], *e["aliases"]]:
        canon.setdefault(a.lower(), e["name"])
for n in live:  # the live spelling wins
    canon[n.lower()] = n
    for e in clean:
        if e["name"].lower() == n.lower() or n.lower() in (a.lower() for a in e["aliases"]):
            for a in [e["name"], *e["aliases"]]:
                canon[a.lower()] = n


def canonical(name):
    return canon.get(name.lower(), name)


# --- Pictures per emote from every emotes.css in the history ------------------------------
RULE = re.compile(r"([^{}]+)\{([^{}]*)\}")
TIME = re.compile(r"(\d*\.?\d+)(ms|s)\b")


def parse(css):
    """name -> {img, fw, n, d} for one emotes.css."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    out = defaultdict(dict)
    for sel, body in RULE.findall(css):
        m = re.fullmatch(r"\s*(?:\.text\s*>\s*)?\.emote\.([A-Za-z0-9_\-]+)\s*", sel)
        if not m:
            continue
        e = out[m.group(1)]
        img = re.search(r'background-image:\s*url\("?\.\./img/([^")]+)', body)
        if img:
            e["img"] = img.group(1)
            continue
        w = re.search(r"(?<![-\w])width:\s*(\d+)px", body)
        if w and int(w.group(1)) >= 8:
            e["fw"] = min(e.get("fw", 10**6), int(w.group(1)))
        a = re.search(r"(?<![-\w])animation:\s*([^;]+)", body)
        if a and "steps(" in a.group(1):
            st = re.search(r"steps\((\d+)", a.group(1))
            t = TIME.search(a.group(1))
            e["n"] = int(st.group(1))
            if t:
                e["d"] = float(t.group(1)) / (1000 if t.group(2) == "ms" else 1)
    return {k: v for k, v in out.items() if "img" in v}


index = load(HIST / "index.json")
use = defaultdict(list)  # (emote, img) -> [[from, until], ...]
look = {}  # img -> strip details, from the newest CSS that used it
names_used = defaultdict(set)
up_s = defaultdict(float)  # emote -> seconds in the list, to leave out tests
now = datetime.now(timezone.utc).strftime("%Y-%m-%d")
for v in index["files"]["emotes/emotes.css"]:
    css = (HIST / v["file"]).read_text(encoding="utf-8", errors="replace")
    frm, until = v["from"][:10], (v["until"] or "")[:10] or None
    held = (datetime.fromisoformat(v["until"]) if v["until"] else datetime.now(timezone.utc)) - datetime.fromisoformat(v["from"])
    rules = parse(css)
    for c in {canonical(name) for name in rules}:
        up_s[c] += held.total_seconds()
    for name, e in rules.items():
        c = canonical(name)
        use[(c, e["img"])].append([frm, until])
        if name != c:
            names_used[(c, e["img"])].add(name)
        look[e["img"]] = e

# Themes and credits by image id.
theme_of, credit_of = {}, {}
for em in load(CATALOG)["emotes"]:
    for p in em["pictures"]:
        theme_of[p["img"]] = THEMES.get(p["theme"], 1)
for row in load(IMAGES):
    theme_of.setdefault(row["img"], int(row["theme"]))
    if row["credits"]:
        credit_of[row["img"]] = row["credits"][-1]


def merge(spans):
    spans = sorted(spans, key=lambda s: (s[0], s[1] or "9999"))
    out = []
    for a, b in spans:
        if out and (out[-1][1] is None or out[-1][1] >= a):
            if out[-1][1] is not None and (b is None or b > out[-1][1]):
                out[-1][1] = b
            continue
        out.append([a, b])
    return out


def off_season_days(spans):
    """Days a picture was in use outside every holiday season (from Aug 2021, when the
    history's snapshots get close together). Halloween pictures stayed up from Oct 2024
    to 4 Apr 2025, so that stretch doesn't count either."""
    from datetime import date, timedelta
    n = 0
    for a, b in spans:
        if a < "2021-08-25":
            continue
        d, end = date.fromisoformat(a), date.fromisoformat(b or now)
        while d < end:
            if d.month not in (6, 10, 11, 12, 1) and not ("2024-10-02" <= d.isoformat() < "2025-04-04"):
                n += 1
            d += timedelta(days=1)
    return n


def guess_theme(spans):
    m = spans[0][0][5:7]
    return {"06": 4, "10": 3, "11": 3, "12": 2, "01": 2}.get(m, 1)


sizes = {}
versions = defaultdict(list)
for (c, img), spans in use.items():
    if up_s[c] < MIN_UP_S and c not in live:
        continue
    f = HIST / "img" / img
    if not f.exists():
        continue
    if img not in sizes:
        with Image.open(f) as im:
            sizes[img] = im.size
    w, h = sizes[img]
    spans = merge(spans)
    stem = Path(img).stem
    up = None
    if re.fullmatch(r"[0-9a-f]{13}", stem):
        up = datetime.fromtimestamp(int(stem[:8], 16), timezone.utc).strftime("%Y-%m-%d")
    e = look.get(img, {})
    fw = e.get("fw") if e.get("fw", w) < w else None
    versions[c].append({
        "img": img,
        # A "holiday" picture that was the everyday one for months is the normal version.
        "t": t if (t := theme_of.get(stem) or guess_theme(spans)) in (1, 5) or off_season_days(spans) < 45 else 1,
        "w": w, "h": h,
        **({"fw": fw} if fw else {}),
        **({"n": e["n"], "d": round(e.get("d") or e["n"] * 0.05, 3)} if fw and e.get("n") else {}),
        "spans": spans,
        **({"up": up} if up else {}),
        **({"by": credit_of[stem]} if stem in credit_of else {}),
        **({"as": sorted(names_used[(c, img)])} if names_used[(c, img)] else {}),
    })
for c in versions:
    versions[c].sort(key=lambda v: (v["spans"][0][0], v["t"]))

live_set = set(live)
removed = sorted((c for c in versions if c not in live_set), key=str.lower)
(HERE / "versions.json").write_text(
    json.dumps({"base": "/dgg-dvr/data/emote-history/img/", "built": now, "emotes": versions, "removed": removed},
               ensure_ascii=False, separators=(",", ":")),
    encoding="utf-8", newline="\n")

# --- The page ----------------------------------------------------------------------------
d = datetime.now(timezone.utc)
today = f"{d.day} {d.strftime('%b %Y')}"
tiles = "\n".join(
    f'<li><button type="button" data-n="{html.escape(n.lower())}"><span class="text"><span class="emote" data-e="{html.escape(n)}"></span></span><span class="name">{html.escape(n)}</span></button></li>'
    for n in live
)
page = (HERE / "template.html").read_text(encoding="utf-8")
page = (page.replace("{{COUNT}}", str(len(live))).replace("{{REMOVED}}", str(len(removed)))
        .replace("{{DATE}}", today).replace("{{TILES}}", tiles))
(HERE / "index.html").write_text(page, encoding="utf-8", newline="\n")
nv = sum(len(v) for v in versions.values())
print(f"{len(live)} emotes, {len(removed)} removed, {nv} pictures -> {HERE}")
