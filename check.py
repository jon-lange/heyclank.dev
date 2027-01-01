import pathlib
import re
import struct
import sys
from html.parser import HTMLParser

ROOT = pathlib.Path(__file__).resolve().parent
PAGES = [ROOT / "index.html", ROOT / "build/index.html", ROOT / "build/soundboard/index.html", ROOT / "404.html"]
FIRST_LOAD = 400_000
CLIP = 600_000
problems = []


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path, self.ids, self.links, self.loads, self.first = path, set(), [], [], {path}
        self.headings = 0
        self.feed(path.read_text())

    def say(self, text):
        problems.append(f"{self.path.relative_to(ROOT)}: {text}")

    def handle_comment(self, data):
        self.say("has a comment")

    def handle_starttag(self, tag, pairs):
        has = dict(pairs)
        if "id" in has:
            self.ids.add(has["id"])
        self.headings += tag == "h1"
        if tag == "a":
            self.links.append(has.get("href", ""))
        for name in ("src", "poster"):
            if has.get(name):
                self.loads.append(has[name])
        if tag == "link":
            self.loads.append(has["href"])
        if tag in ("img", "video") and not (has.get("width") and has.get("height")):
            self.say(f"{has.get('src')} has no size")
        if tag == "img" and "alt" not in has:
            self.say(f"{has.get('src')} has no alt text")
        if tag == "img" and "media/" in has.get("src", "") and has.get("loading") != "lazy":
            self.say(f"{has['src']} must load only when seen")
        if tag == "video" and (has.get("preload") != "none" or not {"muted", "playsinline", "poster", "aria-label"} <= has.keys() or "autoplay" in has):
            self.say(f"{has.get('src')} must be muted, inline, described, with a poster, and load only when seen")
        if tag != "video" and has.get("loading") != "lazy" and has.get("src"):
            self.first.add(self.file(has["src"]))
        if tag == "link":
            self.first.add(self.file(has["href"]))
        if has.get("poster"):
            self.first.add(self.file(has["poster"]))
        if tag == "img" and has.get("src", "").endswith(".png"):
            real = struct.unpack(">II", self.file(has["src"]).read_bytes()[16:24])
            if real != (int(has["width"]), int(has["height"])):
                self.say(f"{has['src']} is really {real}")

    def file(self, address):
        found = (self.path.parent / address.split("#")[0]).resolve()
        return found / "index.html" if found.is_dir() else found


pages = {path: Page(path) for path in PAGES}
for page in pages.values():
    if page.headings != 1:
        page.say(f"has {page.headings} main headings")
    for address in page.loads:
        if re.match(r"(\w+:|//)", address):
            page.say(f"loads {address} from somewhere else")
        elif not page.file(address).is_file():
            page.say(f"{address} is missing")
    for address in page.links:
        if address.startswith("https://"):
            continue
        if address.startswith("/") or ":" in address:
            page.say(f"{address} must be relative or https")
            continue
        found = page.file(address) if address.split("#")[0] else page.path
        if (ROOT / "media") in found.parents and found.is_file():
            continue
        if found not in pages:
            page.say(f"{address} leads nowhere")
        elif "#" in address and address.split("#")[1] not in pages[found].ids:
            page.say(f"{address} has no such place")
    weight = sum(path.stat().st_size for path in page.first if path.is_file())
    print(f"{page.path.relative_to(ROOT)}: {weight // 1000} kB before any video")
    if weight > FIRST_LOAD:
        page.say(f"weighs {weight} bytes")

for path in ROOT.glob("media/**/*.mp4"):
    if path.stat().st_size > CLIP:
        problems.append(f"{path.name} is too heavy")
for name in ("style.css", "play.js"):
    text = (ROOT / name).read_text()
    if "/*" in text or "http" in text or "@import" in text:
        problems.append(f"{name} has a comment or an outside request")
for name in ("LICENSE", "fonts/OFL.txt", "card.png"):
    if not (ROOT / name).is_file():
        problems.append(f"{name} is missing")

print("\n".join(problems) or "all good")
sys.exit(bool(problems))
