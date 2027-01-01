import html
import pathlib
import posixpath
import re
import shutil
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parent
REPO = "https://github.com/jon-lange/clank-bot/"
DOWNLOADS = (".uf2", ".3mf")
SITE = {"hardware/build-guide/README.md": "build/", "hardware/soundboard/README.md": "build/soundboard/"}


def words(text):
    text = html.escape(" ".join(text.split()), quote=False)
    text = re.sub(r"`([^`]*)`", r"<code>\1</code>", text)
    return re.sub(r"\*\*([^*]*)\*\*", r"<strong>\1</strong>", text)


def items(text):
    return re.findall(r"^\d+\. (.*?)(?=\n\d+\. |\Z)", text, re.S | re.M)


def listed(found, start="1"):
    return ("<ol>" if start == "1" else f'<ol start="{start}">') + "".join(f"<li>{item}</li>" for item in found) + "</ol>"


class Guide:
    def __init__(self, robot, source, media, place, render):
        self.source, self.file = source, robot / source
        self.folder = SITE[source]
        self.page = ROOT / self.folder / "index.html"
        self.media = ROOT / "media" / media
        self.up = posixpath.relpath("media/" + media, self.folder)
        self.place, self.render = re.compile(place, re.S), render
        self.text = self.file.read_text()
        self.pictures = re.findall(r"\]\((.*?\.png)\)", self.text)

    def address(self, link):
        if link.startswith("https://"):
            return link
        path, _, spot = link.partition("#")
        path = posixpath.normpath(posixpath.join(posixpath.dirname(self.source), path)) if path else self.source
        if path not in SITE:
            view = "raw" if path.endswith(DOWNLOADS) else "blob"
            return f"{REPO}{view}/main/{path}" + (f"#{spot}" if spot else "")
        step = re.match(r"\d+", spot)
        page = "" if path == self.source else posixpath.relpath(SITE[path], self.folder) + "/"
        return page + (f"#step-{step[0]}" if step else "")

    def rich(self, text):
        return re.sub(r"\[([^\]]*)\]\(([^)]*)\)", lambda m: f'<a href="{self.address(m[2])}">{m[1]}</a>', words(text))

    def picture(self, alt, name):
        width, height = struct.unpack(">II", (self.file.parent / name).read_bytes()[16:24])
        image = f'<img src="{self.up}/{name}" width="{width}" height="{height}" loading="lazy" alt="{html.escape(alt)}">'
        return f'<a class="picture" href="{self.up}/{name}">{image}</a>'

    def table(self, text):
        head, _, *rows = [[self.rich(cell) for cell in line.strip("| ").split(" | ")] for line in text.splitlines()]
        top = "".join(f'<th scope="col">{cell}</th>' for cell in head)
        body = "".join("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows)
        return f'<table class="facts"><thead><tr>{top}</tr></thead><tbody>{body}</tbody></table>'

    def block(self, text):
        if found := re.match(r"!\[([^\]]*)\]\((.*?)\)", text):
            return self.picture(*found.groups())
        if found := re.match(r"(\d+)\. ", text):
            return listed([self.rich(item) for item in items(text)], found[1])
        if text.startswith("|"):
            return self.table(text)
        if text.startswith(">"):
            notes = re.sub(r"^> ?", "", text, flags=re.M).split("\n\n")
            return "".join(f'<p class="watch">{self.rich(note)}</p>' for note in notes)
        kind = ' class="need"' if text.startswith("**You need:**") else ""
        return f"<p{kind}>{self.rich(text)}</p>"

    def blocks(self, text):
        return "\n".join(self.block(part) for part in re.split(r"\n{2,}", text.strip()) if part)

    def step(self, part):
        number, title, body = re.match(r"(\d+)\. (.*?)\n(.*)", part, re.S).groups()
        alt, name = re.search(r"!\[([^\]]*)\]\((.*?)\)", body).groups()
        if name.endswith(".gif"):
            clip = f"{self.up}/{name[:-4]}"
            show = f'<video src="{clip}.mp4" poster="{clip}.jpg" width="960" height="540" preload="none" muted loop playsinline controls data-play aria-label="Step {number}: {html.escape(title)}"></video>'
        else:
            show = self.picture(alt, name)
        return f"""<article class="step" id="step-{number}">
{show}
<div><h3>{number}. {html.escape(title, quote=False)}</h3>
{self.blocks(body.replace(f"![{alt}]({name})", ""))}</div>
</article>"""


def contents(groups):
    found = []
    for name, steps in groups:
        links = [f'<a href="#step-{n}">{html.escape(title, quote=False)}</a>' for n, title in steps]
        found.append(f"<div><h3>{name}</h3>{listed(links, steps[0][0])}</div>")
    return "\n".join(['<nav class="toc" aria-label="Steps">', *found, "</nav>"])


def robot_guide(guide):
    intro, rules, *steps = re.split(r"^## ", guide.text, flags=re.M)
    draft = re.search(r"^(\*\*These steps.*?)\n\n", intro, re.S | re.M)
    groups = re.findall(r"^\*\*([^*]+):\*\* (\[\d+\. .*?)\n\n", rules, re.S | re.M)
    kept = re.search(r"^1\. .*?(?=\n\n)", rules, re.S | re.M)[0]
    return "\n".join([
        '<section class="guides" id="guides">',
        "<h2>Step-by-step guides</h2>",
        '<p class="lead">You have the parts and the printed pieces. Start here.</p>',
        *([f"<p>{guide.rich(draft[1])}</p>"] if draft else []),
        '<p>Making the sound board yourself? It has <a href="soundboard/">its own guide</a>.</p>',
        '<ul class="rules">' + "".join(f"<li>{guide.rich(rule)}</li>" for rule in items(kept)) + "</ul>",
        contents((name, re.findall(r"\[(\d+)\. ([^\]]*)\]", links)) for name, links in groups),
        *(guide.step(step) for step in steps),
        "</section>",
    ])


def sound_guide(guide):
    intro, *parts = re.split(r"^## ", guide.text, flags=re.M)
    title, lead, rest = re.match(r"# (.*?)\n\n(.*?)\n\n(.*)", intro, re.S).groups()
    groups, body = [], []
    for part in parts:
        name, text = part.split("\n", 1)
        before, *steps = re.split(r"^### ", text, flags=re.M)
        if steps:
            groups.append((name, [re.match(r"(\d+)\. (.*)", step).groups() for step in steps]))
        body += [f"<h2>{name}</h2>", *filter(None, [guide.blocks(before)]), *(guide.step(step) for step in steps)]
    return "\n".join([
        '<main id="main">',
        '<section class="plain">',
        f"<h1>{title}</h1>",
        f'<p class="lead">{guide.rich(lead)}</p>',
        guide.blocks(rest),
        "</section>",
        '<section class="guides" id="guides">',
        contents(groups),
        *body,
        "</section>",
        "</main>",
    ])


robot = pathlib.Path(sys.argv[1]).resolve().parents[2]
check = "--check" in sys.argv
differs = False
for guide in (
    Guide(robot, "hardware/build-guide/README.md", "guide", r'<section class="guides".*?</section>', robot_guide),
    Guide(robot, "hardware/soundboard/README.md", "soundboard", r'<main id="main">.*?</main>', sound_guide),
):
    old = guide.page.read_text()
    new = guide.place.sub(lambda _: guide.render(guide), old)
    pairs = [(guide.file.parent / name, guide.media / name) for name in guide.pictures]
    if check:
        same = new == old and all(there.is_file() and here.read_bytes() == there.read_bytes() for here, there in pairs)
        print(f"{guide.folder}: " + ("matches the robot's repo" if same else "differs from the robot's repo, run guide.py"))
        differs |= not same
        continue
    guide.page.write_text(new)
    guide.media.mkdir(exist_ok=True)
    for here, there in pairs:
        shutil.copyfile(here, there)
sys.exit(differs)
