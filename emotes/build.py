"""Writes emotes/index.html and emotes/versions.json.

index.html: every current destiny.gg emote, searchable by name. The names come from
destiny.gg's live emotes.json, read here because the CDN sends no CORS header. The page
links destiny.gg's own emotes.css, so each emote is drawn and animated as in chat.

versions.json: every picture each emote has had since Oct 2020 (normal, holiday and April
Fools, and removed emotes) and how many days each emote was in the list, from the emote history DGG DVR keeps and serves at
/dgg-dvr/data/emote-history/img/. Credits come from that history's emotes.json files. What a
person worked out once (renames, themes the history gets wrong, sizes of pictures no emotes.json
lists) is in known.json, made by known.py from emotegate's and Age of Emotes' research files.

The deploy job (.forgejo/workflows/site.yml) runs this on every push and once a day, and publishes
what comes out without committing it. So the copies in the repo are only the fallback. By hand:

  python emotes/build.py

EMOTE_HISTORY can point at another copy of the history. Its pictures aren't needed if it has an
img.txt with their names. Python's standard library only. Not deployed (export-ignore in .gitattributes).
"""
import hashlib
import html
import json
import os
import re
import sys
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path


CDN = "https://r2cdn.destiny.gg/emotes/"
HERE = Path(__file__).resolve().parent
WS = HERE.parent.parent  # the strawwaffle workspace
HIST = Path(os.environ.get("EMOTE_HISTORY") or WS / "dgg-dvr" / "site" / "data" / "emote-history")
DEFAULT_DAYS = 1  # the page hides removed emotes that weren't up longer than this, until asked


def fetch(name):
    req = urllib.request.Request(CDN + name, headers={"User-Agent": "strawwaffle.dev emote list build"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


# --- Names: the live list, and history names mapped onto one name per emote ---------------
live_json = json.loads(fetch("emotes.json"))
live = sorted({e["prefix"] for e in live_json}, key=lambda n: (n.lower(), n))
known = load(HERE / "known.json")
clean = [{"name": n, "aliases": a} for n, a in known["names"]]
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


def pictures(css):
    """name -> picture for one emotes.css."""
    return {m.group(1): m.group(2) for m in re.finditer(
        r'(?<![\w.:>+~-] )(?<![\w.:-])\.emote\.([A-Za-z0-9_\-]+)\s*\{[^{}]*?background-image:\s*url\("?\.\./img/([^")]+)', css)}


def px(text, vars={}):
    """The horizontal px of a background-position, or None ("center", a percentage). Reads var(--x) and
    products such as calc(76px * -15)."""
    text = re.sub(r"var\((--[\w-]+)\)", lambda m: vars.get(m.group(1), m.group(0)), text)
    if c := re.match(r"\s*calc\(\s*(-?[\d.]+)(px)?\s*\*\s*(-?[\d.]+)(px)?\s*\)", text):
        return float(c.group(1)) * float(c.group(3))
    m = re.match(r"\s*(-?\d*\.?\d+)(px)?(?=\s|;|$)", text)
    return float(m.group(1)) if m and (m.group(2) or float(m.group(1)) == 0) else None


class Motion:
    """How one emotes.css shows its strips: the frame's size, and which way the picture steps."""

    def __init__(self, css):
        css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
        self.frames = {m.group(1): m.group(2) for m in
                       re.finditer(r"@keyframes\s+([\w-]+)\s*\{((?:[^{}]*\{[^{}]*\})*)", css)}
        self.rules = defaultdict(list)
        for sel, body in RULE.findall(css):
            for name in set(re.findall(r"\.emote\.([A-Za-z0-9_\-]+)", sel)):
                self.rules[name].append(([x.strip() for x in sel.split(",")], body))

    def ends(self, frames, vars):
        """(first, last, frame width or None) background x of a keyframes block; None where it doesn't say."""
        first = last = width = None
        for sel, body in RULE.findall(frames):
            pos = re.search(r"background-position(?:-x)?:([^;]+)", body)
            keys = [k.strip() for k in sel.split(",")]
            if not {"0%", "from", "100%", "to"} & set(keys):
                if pos:
                    return None  # frames placed one by one: not an even walk along the strip
                continue
            x = px(pos.group(1), vars) if pos else None
            if w := re.search(r"(?<![-\w])width:\s*(\d+)px", body):
                width = int(w.group(1))
            if {"0%", "from"} & set(keys):
                first = x
            if {"100%", "to"} & set(keys):
                last = x
        return (first, last, width) if (first, last) != (None, None) else None

    @staticmethod
    def plain_values(body, vars):
        body = re.sub(r"(?<![-\w])(width|height|background-size):[^;]*",
                      lambda m: re.sub(r"var\((--[\w-]+)\)", lambda v: vars.get(v.group(1), v.group(0)), m.group(0)), body)
        return re.sub(r"calc\(\s*(\d*\.?\d+)(ms|s)\s*\*\s*(\d*\.?\d+)\s*\)",
                      lambda m: f"{float(m.group(1)) * float(m.group(3)):g}{m.group(2)}", body)

    def of(self, name):
        me = f".emote.{name}"
        plain, alone = [], []
        for sels, body in self.rules[name]:
            if any(re.fullmatch(r"(?:\.text\s*>\s*)?" + re.escape(me), x) for x in sels):
                plain.append(body)
            elif any(re.sub(r"^\.text\s*>\s*", "", x) in (me + ":only-of-type", ".emote + " + me) for x in sels):
                alone.append(body)  # TeaTime and Chatting only move by such rules
        e, at = {}, 0.0
        vars = dict(re.findall(r"(--[\w-]+):\s*([^;]+)", ";".join(plain)))
        # Sizes can be var(--size) (BlueWave) and durations calc(.035s * 57) (DANKMEMES).
        plain, alone = ([self.plain_values(b, vars) for b in bodies] for bodies in (plain, alone))
        for body in plain:
            if (w := re.search(r"(?<![-\w])width:\s*(\d+)px", body)) and int(w.group(1)) >= 8:
                e["fw"] = min(e.get("fw", 10**6), int(w.group(1)))
            if h := re.search(r"(?<![-\w])height:\s*(\d+)px", body):
                e["fh"] = int(h.group(1))
            if z := re.search(r"background-size:\s*(\d+)px\s+(\d+)px", body):
                e["bs"] = [int(z.group(1)), int(z.group(2))]
            if (p := re.search(r"background-position:([^;]+)", body)) and px(p.group(1), vars) is not None:
                at = px(p.group(1), vars)
        best = None
        for bodies in (plain, alone):
            for body in bodies:
                for a in re.findall(r"(?<![-\w])animation:\s*([^;]+)", body):
                    long = re.search(r"animation-duration:\s*([^;]+)", body)
                    for part in re.split(r",(?![^(]*\))", a):
                        st, t = re.search(r"steps\((\d+)", part), TIME.search(part) or (long and TIME.search(long.group(1)))
                        if not st or not t or int(st.group(1)) < 2:
                            continue
                        n, d = int(st.group(1)), float(t.group(1)) / (1000 if t.group(2) == "ms" else 1)
                        for word in re.findall(r"[A-Za-z_][\w-]*", part):
                            if word in self.frames and (r := self.ends(self.frames[word], vars)):
                                first, last, width = r
                                first, last = at if first is None else first, at if last is None else last
                                if d > 0 and last != first and (best is None or n > best["n"]):
                                    best = {"n": n, "d": round(d, 3), "from": first, "to": last, **({"fw": width} if width else {})}
            if best:
                break
        if best:
            e.update(best)
        elif at:
            e["from"] = at
        return e


index = load(HIST / "index.json")
use = defaultdict(list)  # (emote, img) -> [[from, until], ...]
look = {}  # (emote, img) -> strip details, from the newest CSS that used it
newest = {}  # (emote, img) -> (that CSS file, the name it had there)
names_used = defaultdict(set)
up_s = defaultdict(float)  # emote -> seconds in the list
now = datetime.now(timezone.utc).strftime("%Y-%m-%d")
for v in index["files"]["emotes/emotes.css"]:
    css = (HIST / v["file"]).read_text(encoding="utf-8", errors="replace")
    frm, until = v["from"][:10], (v["until"] or "")[:10] or None
    held = (datetime.fromisoformat(v["until"]) if v["until"] else datetime.now(timezone.utc)) - datetime.fromisoformat(v["from"])
    rules = pictures(css)
    for c in {canonical(name) for name in rules}:
        up_s[c] += held.total_seconds()
    for name, img in rules.items():
        c = canonical(name)
        use[(c, img)].append([frm, until])
        if name != c:
            names_used[(c, img)].add(name)
        newest[(c, img)] = (v["file"], name)
by_file = defaultdict(list)
for key, (file, name) in newest.items():
    by_file[file].append((key, name))
for file, keys in by_file.items():
    motion = Motion((HIST / file).read_text(encoding="utf-8", errors="replace"))
    for key, name in keys:
        look[key] = motion.of(name)

# Themes and credits by image id.
theme_of, credit_of, size_of = dict(known["themes"]), dict(known["credits"]), {k: tuple(v) for k, v in known["sizes"].items()}
for v in index["files"]["emotes/emotes.json"]:  # oldest first, so the newest credit wins
    for e in load(HIST / v["file"]):
        for p in e.get("image", []):
            stem = Path(p["name"]).stem
            if e.get("theme"):
                theme_of.setdefault(stem, int(e["theme"]))
            if (e.get("creator") or "").strip():
                credit_of[stem] = e["creator"].strip()
            if p.get("width") and p.get("height"):
                size_of.setdefault(stem, (p["width"], p["height"]))
for e in live_json:  # newer than the research data
    for p in e["image"]:
        if (e.get("creator") or "").strip():
            credit_of[Path(p["name"]).stem] = e["creator"].strip()

# The credit is free text. Who it names, for the page's filter: joint credits split, one spelling per person.
SAME = {"cybervegan": "cyver", "prsek": "PRSEK", "eerie recolor": "eerie", "fizzylongstockings": "FizzyLongstockings", "charliezouo": "CharlieZOuO"}
NOTES = ("tag @", "don't like this emote", "fuck you", "\u2721")  # written in the field, but nobody's name
IMPORT = re.compile(r"\b(7tv|bttv|ffz)\b", re.I)


def people_in(credit):
    if credit.lower().startswith(NOTES):
        return []
    out = []
    for part in re.split(r"\s*(?:/+|&|,)\s*", credit):
        part = re.sub(r"\([^)]*\)", "", part)
        part = re.sub(r"\s*-?\s*\b(7tv|bttv|ffz)\b\s*$", "", part, flags=re.I).strip()
        if part:
            out.append(SAME.get(part.lower(), part))
    return list(dict.fromkeys(out))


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


names_file = HIST / "img.txt"
have = set(names_file.read_text(encoding="utf-8").split()) if names_file.exists() else {
    p.relative_to(HIST / "img").as_posix() for p in (HIST / "img").rglob("*") if p.is_file()}
versions = defaultdict(list)
for (c, img), spans in use.items():
    stem = Path(img).stem
    if img not in have or stem not in size_of:
        continue
    w, h = size_of[stem]
    spans = merge(spans)
    up = None
    if re.fullmatch(r"[0-9a-f]{13}", stem):
        up = datetime.fromtimestamp(int(stem[:8], 16), timezone.utc).strftime("%Y-%m-%d")
    e = look[(c, img)]
    if "bs" in e and e.get("fh"):  # drawn smaller than the file
        w, h = e["bs"][0], e["fh"]
    fw = e.get("fw") if e.get("fw", w) < w else None
    if fw and e.get("fh", h) < h:  # AngelThump's Halloween strip shows 30 of its 32 px
        h = e["fh"]
    num = lambda x: int(x) if x == int(x) else x
    versions[c].append({
        "img": img,
        # A "holiday" picture that was the everyday one for months is the normal version.
        "t": t if (t := theme_of.get(stem) or guess_theme(spans)) in (1, 5) or off_season_days(spans) < 45 else 1,
        "w": w, "h": h,
        **({"fw": fw} if fw else {}),
        **({"bs": e["bs"]} if fw and "bs" in e else {}),
        **({"n": e["n"], "d": e["d"], "to": num(e["to"])} if fw and e.get("n") else {}),
        **({"from": num(e["from"])} if fw and e.get("from") else {}),
        "spans": spans,
        **({"up": up} if up else {}),
        **({"by": credit_of[stem]} if stem in credit_of else {}),
        **({"as": sorted(names_used[(c, img)])} if names_used[(c, img)] else {}),
    })
for c in versions:
    versions[c].sort(key=lambda v: (v["spans"][0][0], v["t"]))



def year_added(first, ups):
    """The year something was first in the list. Our history starts in Oct 2020 and has few snapshots until
    Aug 2021, so the upload date decides before then."""
    if first < "2021-08-25" and ups:
        first = min(first, *ups)
    return max(int(first[:4]), 2020)  # 2020 stands for "2020 or earlier"


def facts(c):
    """What the one-per-emote view filters on. An April Fools picture mostly carries another emote's
    credit, so those only count for emotes that were never anything else."""
    vs = [v for v in versions[c] if v["t"] != 5] or versions[c]
    return {"who": sorted({p for v in vs for p in v.get("who", [])}), "im": int(any(v.get("im") for v in vs)),
            "cr": int(any("by" in v for v in vs)), "y": year_added(min(v["spans"][0][0] for v in vs), [v["up"] for v in vs if "up" in v]),
            "th": sorted({v["t"] for v in versions[c]})}


for c in versions:
    for v in versions[c]:
        v["y"] = year_added(v["spans"][0][0], [v["up"]] if "up" in v else [])
        if "by" in v:
            if who := people_in(v["by"]):
                v["who"] = who
            if IMPORT.search(v["by"]):
                v["im"] = 1


def days(c):
    """Days an emote was in the list, all its stays added up."""
    return round(up_s[c] / 86400, 2)


live_set = set(live)
# Nobody looks at what the daily job makes before it's published, so stop if it can't be right.
was = load(HERE / "versions.json")["emotes"]
pics = lambda vs: {v["img"] for c in vs for v in vs[c]}
lost = pics(was) - pics(versions)
if len(live) < 150 or len(lost) > 20 or sum(n in versions for n in live) < .9 * len(live):
    sys.exit(f"Not writing: {len(live)} current emotes, {len(lost)} pictures gone since the copy here, e.g. {sorted(lost)[:3]}")
removed = sorted((c for c in versions if c not in live_set), key=str.lower)
(HERE / "versions.json").write_text(
    json.dumps({"base": "/dgg-dvr/data/emote-history/img/", "built": now, "emotes": versions, "removed": removed,
                "days": {c: days(c) for c in versions}, "facts": {c: facts(c) for c in removed}},
               ensure_ascii=False, separators=(",", ":")),
    encoding="utf-8", newline="\n")

# --- The page ----------------------------------------------------------------------------
d = datetime.now(timezone.utc)
today = f"{d.day} {d.strftime('%b %Y')}"
def attrs(n):
    if n not in versions:  # newer than our history
        return f' data-y="{d.year}"'
    f = facts(n)
    return (f' data-y="{f["y"]}" data-th="{" ".join(map(str, f["th"]))}"' + (f' data-who="{html.escape("|".join(f["who"]))}"' if f["who"] else "")
            + (' data-cr="1"' if f["cr"] else "") + (' data-im="1"' if f["im"] else ""))


years = "".join(f'<option value="{y}">Added {y}</option>' for y in range(d.year, 2020, -1))
tiles = "\n".join(
    f'<li><button type="button" data-n="{html.escape(n.lower())}" data-d="{days(n)}"{attrs(n)}><span class="text"><span class="emote" data-e="{html.escape(n)}"></span></span><span class="name">{html.escape(n)}</span></button></li>'
    for n in live
)
page = (HERE / "template.html").read_text(encoding="utf-8")
page = (page.replace("{{COUNT}}", str(len(live))).replace("{{REMOVED}}", str(sum(days(c) > DEFAULT_DAYS for c in removed)))
        .replace("{{REMOVED_DAYS}}", " ".join(str(days(c)) for c in removed)).replace("{{DAYS}}", str(DEFAULT_DAYS))
        .replace("{{DATA}}", hashlib.sha256((HERE / "versions.json").read_bytes()).hexdigest()[:8])
        .replace("{{DATE}}", today).replace("{{YEARS}}", years).replace("{{TILES}}", tiles))
(HERE / "index.html").write_text(page, encoding="utf-8", newline="\n")
nv = sum(len(v) for v in versions.values())
print(f"{len(live)} emotes, {len(removed)} removed, {nv} pictures -> {HERE}")
