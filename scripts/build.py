"""Draws the profile images from live GitHub data. Standard library only.

Needs a GITHUB_TOKEN environment variable. Run: python scripts/build.py
"""
import json
import os
import re
import unicodedata
import urllib.request
from datetime import date
from html import escape
from pathlib import Path

USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "jammula-rithwik")
OUT = Path(__file__).resolve().parent.parent / "assets"
BG, PANEL, LINE, TEXT, DIM, GREEN = "#0d1117", "#161b22", "#30363d", "#e6edf3", "#8b949e", "#78cc64"
LEVELS = ["#1c232c", "#1f4d2b", "#2f7d3b", "#4fa84f", GREEN]
COLORS = {"Kotlin": "#a97bff", "Python": "#3572a5", "JavaScript": "#f1e05a", "CSS": "#8a63d2",
          "PowerShell": "#4d8fd6", "HTML": "#e34c26", "Shell": "#89e051", "Batchfile": "#c1f12e"}
MAX_PROJECTS = 4
FONT = {
    "R": "11110 10001 10001 11110 10100 10010 10001",
    "I": "11111 00100 00100 00100 00100 00100 11111",
    "T": "11111 00100 00100 00100 00100 00100 00100",
    "H": "10001 10001 10001 11111 10001 10001 10001",
    "W": "10001 10001 10001 10101 10101 11011 10001",
    "K": "10001 10010 10100 11000 10100 10010 10001",
}
QUERY = """query($u:String!){user(login:$u){
 repositories(first:100,privacy:PUBLIC,ownerAffiliations:OWNER,isFork:false,orderBy:{field:PUSHED_AT,direction:DESC}){
  nodes{name description url isArchived languages(first:20,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}
 contributionsCollection{contributionCalendar{totalContributions
  weeks{contributionDays{date weekday contributionCount}}}}}}"""


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"u": USER}}).encode(),
        {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "profile-art"})
    with urllib.request.urlopen(req, timeout=30) as r:
        res = json.load(r)
    if res.get("errors"):
        raise SystemExit(res["errors"])
    return res["data"]["user"]


def t(x, y, s, size=14, fill=TEXT, extra=""):
    return f'<text x="{x:g}" y="{y:g}" font-size="{size}" fill="{fill}" {extra}>{escape(str(s))}</text>'


def rect(x, y, w, h, fill, r=0, extra=""):
    return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{r}" fill="{fill}" {extra}/>'


def appear(seconds):
    return f'class="p" style="animation-delay:{seconds:.2f}s"'


def save(name, w, h, body, title, label):
    dots = "".join(f'<circle cx="{22 + i * 18}" cy="19" r="5.5" fill="{c}"/>'
                   for i, c in enumerate(("#ff5f57", "#febc2e", "#28c840")))
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(label)}">
<style>text{{font-family:ui-monospace,SFMono-Regular,Consolas,"Liberation Mono",monospace;white-space:pre}}
.p{{animation:p .4s ease-out backwards}}@keyframes p{{from{{opacity:.35}}}}
.c{{animation:c 1.1s steps(1) infinite}}@keyframes c{{50%{{opacity:0}}}}
@media(prefers-reduced-motion:reduce){{.p,.c{{animation:none}}}}</style>
<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="12" fill="{BG}" stroke="{LINE}"/>
<path d="M1 38V12A11 11 0 0 1 12 1H{w - 12}A11 11 0 0 1 {w - 1} 12V38Z" fill="{PANEL}"/><path d="M1 38H{w - 1}" stroke="{LINE}"/>{dots}
{t(w / 2, 24, title, 13, DIM, 'text-anchor="middle"')}
{body}
</svg>
"""
    (OUT / name).write_text(svg, encoding="utf-8", newline="\n")


def header():
    b = []
    for i, ch in enumerate("RITHWIK"):
        for r, row in enumerate(FONT[ch].split()):
            for c, on in enumerate(row):
                if on == "1":
                    col = i * 6 + c
                    b.append(rect(70 + col * 17.6, 72 + r * 15.6, 15, 13, GREEN, 2, appear(col * .025)))
    b.append(t(70, 226, "> I build Android apps and browser tools.", 22))
    b.append(rect(572, 207, 12, 23, GREEN, 0, 'class="c"'))
    save("header.svg", 860, 262, "".join(b), "rithwik@github: ~", "Rithwik. I build Android apps and browser tools.")


def portrait():
    rows = (Path(__file__).parent / "portrait.txt").read_text(encoding="utf-8").splitlines()
    b = []
    # Each digit is a brightness from 1 to 9, drawn as a dot: brighter means bigger
    for r, row in enumerate(rows):
        paths = ""
        for level in "123456789":
            d = "".join(f"M{20 + c * 3.4:.1f} {46 + r * 3.35:.1f}h0" for c, ch in enumerate(row) if ch == level)
            if d:
                paths += f'<path d="{d}" stroke-width="{0.6 + int(level) * 0.235:.2f}"/>'
        if paths:
            b.append(f'<g stroke="{GREEN}" stroke-linecap="round" {appear(r * .03)}>{paths}</g>')
    save("portrait.svg", 400, 380, "".join(b), "./portrait", "Portrait drawn in green dots")


def stats(user):
    cal = user["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    repos = [r for r in user["repositories"]["nodes"] if r["languages"]["edges"]]
    langs = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    tiles = [("projects with code", len(repos)), ("languages used", len(langs)),
             ("contributions / year", cal["totalContributions"]),
             ("active days / year", sum(d["contributionCount"] > 0 for d in days))]
    b = []
    for i, (k, v) in enumerate(tiles):
        x, y = 20 + (i % 2) * 184, 56 + (i // 2) * 88
        b.append(f"<g {appear(i * .15)}>" + rect(x, y, 176, 78, PANEL, 8, f'stroke="{LINE}"')
                 + t(x + 12, y + 24, k, 12.5, DIM) + t(x + 12, y + 62, v, 30, GREEN, 'font-weight="700"') + "</g>")
    b.append(t(20, 256, "code by language", 13, DIM))
    total, x = sum(langs.values()) or 1, 20
    top = sorted(langs.items(), key=lambda kv: -kv[1])
    for n, s in top:
        b.append(rect(x, 268, 360 * s / total, 10, COLORS.get(n, DIM)))
        x += 360 * s / total
    for i, (n, s) in enumerate(top[:4]):
        x, y = 20 + (i % 2) * 184, 312 + (i // 2) * 30
        b.append(f'<circle cx="{x + 5}" cy="{y - 5}" r="5" fill="{COLORS.get(n, DIM)}"/>')
        b.append(t(x + 18, y, f"{n} {100 * s / total:.1f}%", 13.5))
    save("stats.svg", 400, 380, "".join(b), "./stats", "Project and contribution stats")


def heatmap(user):
    cal, b, last = user["contributionsCollection"]["contributionCalendar"], [], None
    for i, w in enumerate(cal["weeks"]):
        first = date.fromisoformat(w["contributionDays"][0]["date"])
        if first.month != last and first.day <= 7:
            b.append(t(54 + i * 14.8, 66, first.strftime("%b"), 12, DIM))
        last = first.month
        for d in w["contributionDays"]:
            n = d["contributionCount"]
            level = 0 if n == 0 else 1 if n < 2 else 2 if n < 4 else 3 if n < 8 else 4
            b.append(rect(54 + i * 14.8, 76 + d["weekday"] * 14.8, 12, 12, LEVELS[level], 2.5, appear(i * .02)))
    for weekday, n in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        b.append(t(20, 86 + weekday * 14.8, n, 12, DIM))
    b.append(t(54, 206, f'{cal["totalContributions"]} contributions in the last year', 14))
    save("contributions.svg", 860, 226, "".join(b), "./contributions", "Contribution graph for the last year")


def width(s):
    """Width in character cells; Chinese and similar characters take two."""
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)


def clean(s):
    """Removes invisible control characters, which would break the image."""
    return " ".join("".join(c if unicodedata.category(c)[0] != "C" else " " for c in s or "").split())


def clip(s, limit):
    if width(s) <= limit:
        return s
    full = s
    while s and width(s) > limit - 1:
        s = s[:-1]
    # Finish on a whole word when there is one
    if not full[len(s):].startswith(" ") and " " in s:
        s = s.rsplit(" ", 1)[0]
    return s.rstrip(" ,.;:") + "…"


def wrap(text, limit, max_lines):
    lines, line = [], ""
    for word in text.split():
        if line and width(line + " " + word) > limit:
            lines.append(line)
            line = word
        else:
            line = (line + " " + word).strip()
    lines.append(line)
    if len(lines) > max_lines:
        lines = lines[:max_lines - 1] + [" ".join(lines[max_lines - 1:])]
    return [clip(x, limit) for x in lines]


def project(repo):
    langs = [e["node"]["name"] for e in repo["languages"]["edges"]]
    b = [rect(20, 58, 4, 26, COLORS.get(langs[0], DIM), 2),
         t(36, 79, clip(repo["name"], 29), 21, TEXT, 'font-weight="700"')]
    text = repo["description"] or "No description yet."
    b += [t(20, 116 + i * 23, s, 14.5, "#c9d1d9") for i, s in enumerate(wrap(text, 40, 3))]
    x = 20
    for tag in langs[:3]:
        w = width(tag) * 8 + 20
        if x + w > 380:
            break
        b.append(rect(x, 186, w, 26, PANEL, 13, f'stroke="{LINE}"') + t(x + w / 2, 204, tag, 13, DIM, 'text-anchor="middle"'))
        x += w + 8
    fname = f'project-{repo["name"]}.svg'
    save(fname, 400, 232, "".join(b), "project", repo["name"] + ". " + text)
    return fname


def projects(user):
    """Draws a card for each of the newest projects and lists them in the README."""
    shown = [r for r in user["repositories"]["nodes"]
             if r["languages"]["edges"] and not r["isArchived"] and r["name"].lower() != USER.lower()][:MAX_PROJECTS]
    files, links = set(), []
    for r in shown:
        r["description"] = clean(r["description"])
        f = project(r)
        files.add(f)
        alt = escape(r["name"] + (": " + r["description"] if r["description"] else ""))
        links.append(f'<a href="{escape(r["url"])}"><img src="./assets/{f}" width="400" alt="{alt}" /></a>')
    for old in OUT.glob("project-*.svg"):
        if old.name not in files:
            old.unlink()
    readme = OUT.parent / "README.md"
    text = readme.read_text(encoding="utf-8")
    start, end = "<!-- projects:start -->", "<!-- projects:end -->"
    if text.count(start) != 1 or text.count(end) != 1:
        raise SystemExit("README.md is missing its project markers")
    block = start + "\n" + "\n".join(links) + "\n" + end
    text = re.sub(re.escape(start) + ".*?" + re.escape(end), lambda m: block, text, flags=re.S)
    readme.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    data = fetch()
    header()
    portrait()
    stats(data)
    heatmap(data)
    projects(data)
