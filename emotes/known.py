"""Writes known.json: what build.py can't read from the emote history itself. Run it on the PC with the
other repos next to this one when emotegate's research changes (a rename, a theme put right). Needs Pillow.

  python emotes/known.py
"""
import json
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
WS = HERE.parent.parent
DATA = WS / "emotegate" / "research" / "data"
HIST = WS / "dgg-dvr" / "site" / "data" / "emote-history"
load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))

names = [[e["name"], e["aliases"]] for f in ("emotes_clean.json", "emotes_brief.json") for e in load(DATA / f)]
themes, credits = {}, {}
for em in load(WS / "age-of-emotes" / "content" / "emote-versions.catalog.json")["emotes"]:
    for p in em["pictures"]:
        themes[p["img"]] = {"normal": 1, "christmas": 2, "halloween": 3, "pride": 4}.get(p["theme"], 1)
for row in load(DATA / "images.json"):
    themes.setdefault(row["img"], int(row["theme"]))
    if row["credits"]:
        credits[row["img"]] = row["credits"][-1].strip()
listed = {}
for v in load(HIST / "index.json")["files"]["emotes/emotes.json"]:
    for e in load(HIST / v["file"]):
        for p in e.get("image", []):
            listed.setdefault(Path(p["name"]).stem, (p.get("width"), p.get("height")))
sizes = {}
for f in sorted((HIST / "img" / "emotes").iterdir()):
    with Image.open(f) as im:
        if listed.get(f.stem) != im.size:
            sizes[f.stem] = im.size
(HERE / "known.json").write_text(json.dumps({"names": names, "themes": themes, "credits": credits, "sizes": sizes},
                                            ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
print(len(names), "names,", len(themes), "themes,", len(credits), "credits,", len(sizes), "sizes")
