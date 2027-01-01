import html
import pathlib
import posixpath
import re
import shutil
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parent
PAGE = ROOT / "build/index.html"
REPO = "https://github.com/jon-lange/clank-bot/blob/main/"
GUIDE = pathlib.Path(sys.argv[1])
STILLS = ROOT / "media/guide"
SECTION = re.compile(r'<section class="guides".*?</section>', re.S)


def address(link):
    if link.startswith("https://"):
        return link
    if link.startswith("#"):
        return "#step-" + re.match(r"#(\d+)", link)[1]
    return REPO + posixpath.normpath("hardware/build-guide/" + link)


def rich(text):
    text = html.escape(" ".join(text.split()), quote=False)
    text = re.sub(r"`([^`]*)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]*)\*\*", r"<strong>\1</strong>", text)
    return re.sub(r"\[([^\]]*)\]\(([^)]*)\)", lambda m: f'<a href="{address(m[2])}">{m[1]}</a>', text)


def numbered(text):
    return [rich(item) for item in re.findall(r"^\d+\. (.*?)(?=\n\d+\. |\n\n|\Z)", text, re.S | re.M)]


def listed(items, start=""):
    return f"<ol{start}>" + "".join(f"<li>{item}</li>" for item in items) + "</ol>"


def still(alt, name):
    width, height = struct.unpack(">II", (GUIDE.parent / name).read_bytes()[16:24])
    return f'<img src="../media/guide/{name}" width="{width}" height="{height}" loading="lazy" alt="{html.escape(alt)}">'


def step(number, title, body):
    need = re.search(r"\*\*You need:\*\* (.*?)\n\n", body, re.S)[1]
    clip = re.search(r"!\[[^\]]*\]\((.*?)\.gif\)", body)[1]
    warning = re.sub(r"^> ?", "", "\n".join(re.findall(r"^>.*$", body, re.M)), flags=re.M)
    notes = "".join(f'<p class="watch">{rich(note)}</p>' for note in warning.split("\n\n"))
    stills = "".join(still(*found) for found in re.findall(r"!\[([^\]]*)\]\((.*?\.png)\)", body))
    return f"""<article class="step" id="step-{number}">
<video src="../media/guide/{clip}.mp4" poster="../media/guide/{clip}.jpg" width="960" height="540" preload="none" muted loop playsinline controls data-play aria-label="Step {number}: {html.escape(title)}"></video>
<div><h3>{number}. {html.escape(title, quote=False)}</h3>
<p class="need"><strong>You need:</strong> {rich(need)}</p>
{listed(numbered(body.split(".gif)")[1]))}
{stills}{notes}</div>
</article>"""


def section(text):
    intro, *rest = re.split(r"^## ", text, flags=re.M)
    draft = re.search(r"^(\*\*These steps.*?)\n\n", intro, re.S | re.M)
    groups = re.findall(r"^\*\*([^*]+):\*\* (\[\d+\. .*?)\n\n", rest[0], re.S | re.M)
    rules = [rich(rule) for rule in re.findall(r"^\d+\. (.*)$", rest[0], re.M)]
    contents = []
    for name, links in groups:
        steps = re.findall(r"\[(\d+)\. ([^\]]*)\]", links)
        items = [f'<a href="#step-{n}">{html.escape(title, quote=False)}</a>' for n, title in steps]
        start = f' start="{steps[0][0]}"'
        contents.append(f"<div><h3>{name}</h3>{listed(items, start)}</div>")
    steps = [re.match(r"(\d+)\. (.*?)\n(.*)", part, re.S).groups() for part in rest[1:]]
    return "\n".join([
        '<section class="guides" id="guides">',
        "<h2>Step-by-step guides</h2>",
        '<p class="lead">You have the parts and the printed pieces. Start here.</p>',
        *([f"<p>{rich(draft[1])}</p>"] if draft else []),
        '<ul class="rules">' + "".join(f"<li>{rule}</li>" for rule in rules) + "</ul>",
        '<nav class="toc" aria-label="Steps">', *contents, "</nav>",
        *(step(*parts) for parts in steps),
        "</section>",
    ])


old = PAGE.read_text()
new = SECTION.sub(lambda _: section(GUIDE.read_text()), old)
if "--check" in sys.argv:
    print("the guide matches the robot's repo" if new == old else "run guide.py: the guide differs from the robot's repo")
    sys.exit(new != old)
PAGE.write_text(new)
for name in re.findall(r"\]\((.*?\.png)\)", GUIDE.read_text()):
    shutil.copyfile(GUIDE.parent / name, STILLS / name)
