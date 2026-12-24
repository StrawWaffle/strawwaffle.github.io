"""Writes emotes/stats/index.html from template.html and the numbers emotes/analysis/ made
(story.json, emotes.json, guess.json, atlas.webp), and copies those files here.

  python emotes/stats/build.py [folder with the numbers]

Not deployed (export-ignore in .gitattributes)."""
import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ["LOCALAPPDATA"] + "/strawwaffle/emote-stats/out_site")
s = json.loads((SRC / "story.json").read_text(encoding="utf-8"))
for f in ("emotes.json", "guess.json", "atlas.webp"):
    shutil.copyfile(SRC / f, HERE / f)
MON = "January February March April May June July August September October November December".split()
y, m = s["months"][1].split("-")
n, people = s["camps"]["one"]
g = s["guess"]
em = json.loads((SRC / "emotes.json").read_text(encoding="utf-8"))["emotes"]
fill = {
    "CARD_CSS": (HERE / "card.css").read_text(encoding="utf-8"),
    "DATA": json.dumps(s, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"),
    "LAST": f"{MON[int(m) - 1]} {y}", "MSGS": round(s["n"]["msgs"] / 1e6), "USES": round(s["n"]["uses"] / 1e6), "NEM": s["n"]["emotes"],
    "REG26": s["regular"][-1], "REG14": s["regular"][0], "LN": s["life"]["e"]["n"], "STREAMS": s["streams"],
    "CAMPN": f"{n:,}", "CAMPP": round(people[0] / n * 100), "CAMPY": people[-1], "CAMPM": 100 - round(people[0] / n * 100) - round(people[-1] / n * 100),
    "PM14": s["permsg"][0], "PM26": s["permsg"][-1], "LF20": round(s["laughs"][6]), "LF26": round(s["laughs"][-1]),
    "V14": round(sum(s["variety"][:12]) / 12), "V26": round(sum(s["variety"][-12:]) / 12), "PU14": s["peruser"][0], "PU26": s["peruser"][-1], "LIVEH": f"{s['occ']['livehrs']:,}",
    "RO": round(em["OMEGALUL"]["rc"][0]), "RO2": round(em["OMEGALUL"]["rc"][1]), "RK": round(em["KYEK"]["rc"][0]), "RK2": round(em["KYEK"]["rc"][1]),
    "OR26": em["OverRustle"]["r26"], "GN": f"{g['n26']:,}", "GK": g["k"], "G1": round(g["acc26"][0] * 100),
    "GW5": round(s["guessw"]["acc"][1] * 100),
}
page = (HERE / "template.html").read_text(encoding="utf-8")
for k, v in fill.items():
    page = page.replace("{{" + k + "}}", str(v))
assert "{{" not in page, "a placeholder is left"
(HERE / "index.html").write_text(page, encoding="utf-8", newline="\n")
print({k: v for k, v in fill.items() if k not in ("DATA", "CARD_CSS")}, len(page))
