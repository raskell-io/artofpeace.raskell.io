"""Draw a social card for every chapter, the opening and the closing, in all three editions.

Reads the built pages in public/ (run `mise run build` first) for each section's eyebrow, title, description, and
line drawing, lays them out on a 1200 x 630 card in the style of scripts/social.html, and screenshots it with
headless Chrome into static/social/<slug>.png (English) and static/social/<slug>.<lang>.png (Korean, Chinese).
The cards are committed; CI does not draw them. Run `mise run social` after changing a chapter's title,
description, or drawing. Set CHROME to the browser binary if it is not in the default macOS location.
"""

import html
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "public"
OUT = ROOT / "static" / "social"
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

EDITIONS = {
    "en": {"lang": "en", "book": "The Art of Peace", "by": "Raffael Schneider",
           "font": "Georgia, 'Times New Roman', serif", "title_size": 92, "tracking": "-4px"},
    "ko": {"lang": "ko", "book": "평화의 기술", "by": "Raffael Schneider 지음",
           "font": "'AppleMyungjo', 'Noto Serif CJK KR', serif", "title_size": 84, "tracking": "-2px"},
    "zh": {"lang": "zh-Hans", "book": "和平之艺", "by": "Raffael Schneider 著",
           "font": "'Songti SC', 'Noto Serif CJK SC', serif", "title_size": 84, "tracking": "-1px"},
}

CARD = """<!doctype html>
<html lang="{lang}"><meta charset="utf-8">
<style>
*{{box-sizing:border-box}}
body{{margin:0;width:1200px;height:630px;overflow:hidden;background:#f5f1e8;color:#263332;font-family:{font};padding:52px 70px;position:relative}}
.meta{{font:17px Arial,sans-serif;letter-spacing:2px;text-transform:uppercase;color:#626b63}}
h1{{font-size:{title_size}px;line-height:1.02;font-weight:normal;letter-spacing:{tracking};margin:30px 0 18px;color:#263332}}
p{{font-size:23px;line-height:1.42;margin:0;max-width:1000px;color:#3d4a48;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}}
.art{{position:absolute;left:190px;right:190px;bottom:96px;color:#35665f}}
.art svg{{display:block;width:100%;height:auto;overflow:visible}}
.art .art-faint{{opacity:.35}}
footer{{position:absolute;bottom:40px;left:70px;right:70px;display:flex;justify-content:space-between;border-top:1px solid #c9cec1;padding-top:16px;font:14px Arial,sans-serif;color:#626b63}}
</style>
<div class="meta">{book} · {eyebrow}</div>
<h1>{title}</h1>
<p>{description}</p>
<div class="art">{art}</div>
<footer><span>{by}</span><span>{url}</span></footer>
"""


def read_page(path):
    text = path.read_text()
    eyebrow = re.search(r'<p class="eyebrow"[^>]*>(.*?)</p>', text, re.S)
    title = re.search(r"<h1[^>]*>(.*?)</h1>", text, re.S)
    description = re.search(r'<meta name="description" content="([^"]*)"', text)
    art = re.search(r'<div class="chapter-art"[^>]*>(.*?</svg>)', text, re.S)
    if not (eyebrow and title and description and art):
        sys.exit(f"{path}: missing eyebrow, title, description, or drawing; build the site first")
    strip = lambda s: re.sub(r"<[^>]+>", "", s).strip()
    return {
        "eyebrow": html.escape(html.unescape(strip(eyebrow.group(1)))),
        "title": html.escape(html.unescape(strip(title.group(1)))),
        "description": html.escape(html.unescape(description.group(1))),
        "art": art.group(1),
    }


def png_size(path):
    data = path.read_bytes()[:24]
    return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")


def main():
    if not Path(CHROME).exists():
        sys.exit(f"Chrome not found at {CHROME}; set CHROME to the browser binary")
    OUT.mkdir(parents=True, exist_ok=True)
    slugs = [s["slug"] for s in json.loads((ROOT / "data" / "book.json").read_text())["sections"]]
    count = 0
    with tempfile.TemporaryDirectory() as tmp:
        for code, edition in EDITIONS.items():
            prefix = "" if code == "en" else code + "/"
            for slug in slugs:
                page = read_page(PUBLIC / prefix / slug / "index.html")
                card = Path(tmp) / f"{slug}.{code}.html"
                card.write_text(CARD.format(**edition, **page, url=f"artofpeace.raskell.io/{prefix}{slug}/"))
                target = OUT / (f"{slug}.png" if code == "en" else f"{slug}.{code}.png")
                subprocess.run([CHROME, "--headless=new", "--hide-scrollbars", "--force-device-scale-factor=1",
                                "--window-size=1200,630", f"--screenshot={target}", card.as_uri()],
                               check=True, capture_output=True)
                if png_size(target) != (1200, 630):
                    sys.exit(f"{target}: expected 1200 x 630, got {png_size(target)}")
                count += 1
    print(f"Drew {count} chapter cards in {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
