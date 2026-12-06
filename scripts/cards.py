"""Draws the profile's stat cards as SVG, in the same night-gallery palette as the banner.

Runs daily from .github/workflows/profile.yml with the workflow's GITHUB_TOKEN, so it
needs no outside service (the public stat-card servers are often rate-limited or down).
Run locally:  GITHUB_TOKEN=$(gh auth token) python scripts/cards.py
"""
import datetime as dt
import json
import os
import urllib.request
from html import escape
from pathlib import Path

USER = "SirOsborn"
OUT = Path(__file__).resolve().parent.parent / "assets" / "cards"
PINS = ["tokkatot_ai", "Kampu-Hire", "Smog-Swarms_Hypothesis", "haniphei.ai"]
# Private work has no public repo to read, so its card is written by hand.
STATIC_PINS = {
    "Tokkatot": {"url": "https://tokkatot.com", "lang": "Go · C · TypeScript", "color": "#00ADD8",
                 "desc": "Smart poultry coop: ESP32 sensors and relays, an offline Raspberry Pi gateway, a Khmer-first dashboard. 99.9% uptime over 120 h runs."},
    "Tokkatot FMS": {"url": "https://digitalosborn.me/works/tokkatot-fms/", "lang": "TypeScript · PostgreSQL", "color": "#3178c6",
                     "desc": "Farm management system: offline-first, ledger-based books, row-level security, four roles. 29 decision records."},
}
# One line in my words for each public repo; the repo's own description is the fallback.
DESC = {
    "tokkatot_ai": "Spots sick hens from a photo. EfficientNetB0 + DenseNet121 ensemble with a safety gate: 0.998 disease recall.",
    "Kampu-Hire": "Bias-free hiring: anonymises CVs, then scores candidates with SEA-LION and explains every decision. FastAPI.",
    "Smog-Swarms_Hypothesis": "Does dry-season smoke drive malaria in Cambodia? 240 months of data and a climate-controlled VARX. Paper at CES2026.",
    "haniphei.ai": "Flags risky clauses in contracts, in Khmer and English. Technical lead on a team of five.",
}
SKIP_LANGS = {"Jupyter Notebook", "HTML", "CSS", "Batchfile", "Shell", "Makefile", "Dockerfile", "PowerShell"}

BG, EDGE, GILT, GILT_HI, TEXT, DIM, OX = "#17110C", "#3a2a1a", "#C9A35B", "#E8C77A", "#E9DCC0", "#9c8763", "#8E2A1C"
SERIF = "Georgia, 'Times New Roman', serif"
BAT = "M50 13c-1-3-2-5-3-6l-1 5c-6-6-19-10-36-6 6 3 8 7 7 12 4-2 8-1 10 3 3-3 8-3 11 1 3-3 7-2 9 2l3 5 3-5c2-4 6-5 9-2 3-4 8-4 11-1 2-4 6-5 10-3-1-5 1-9 7-12-17-4-30 0-36 6l-1-5c-1 1-2 3-3 6z"

QUERY = """query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    contributionsCollection {
      totalCommitContributions totalPullRequestContributions totalIssueContributions
      restrictedContributionsCount
      contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes { name stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name color } } } }
    }
  }
}"""


def gql(query, variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if "errors" in body:
        raise SystemExit(body["errors"])
    return body["data"]


def repo(name):
    q = """query($o: String!, $n: String!) { repository(owner: $o, name: $n) {
      name url description stargazerCount forkCount primaryLanguage { name color } } }"""
    return gql(q, {"o": USER, "n": name})["repository"]


def frame(w, h, title, inner):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">
<style>text {{ font-family: {SERIF}; }} .t {{ fill: {GILT_HI}; font-size: 19px; font-style: italic; }}
.l {{ fill: {DIM}; font-size: 13px; }} .v {{ fill: {TEXT}; font-size: 15px; }}
.fade {{ animation: in 600ms ease-out both; }} @keyframes in {{ from {{ opacity: 0; }} }}
@media (prefers-reduced-motion: reduce) {{ .fade {{ animation: none; opacity: 1; }} }}</style>
<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="6" fill="{BG}" stroke="{EDGE}"/>
<rect x="5.5" y="5.5" width="{w - 11}" height="{h - 11}" rx="3" fill="none" stroke="{GILT}" stroke-opacity="0.35"/>
<path d="{BAT}" fill="{GILT}" transform="translate(22 19) scale(0.28)"/>
<text class="t" x="56" y="34">{escape(title)}</text>
{inner}
</svg>
"""


def streaks(days):
    counts = [d["contributionCount"] for d in days]
    longest = run = 0
    for c in counts:
        run = run + 1 if c else 0
        longest = max(longest, run)
    i = len(counts) - 1
    if counts and counts[i] == 0:  # today not started yet: the streak still counts
        i -= 1
    current = 0
    while i >= 0 and counts[i]:
        current += 1
        i -= 1
    return current, longest


def stats_card(u, days):
    c = u["contributionsCollection"]
    current, longest = streaks(days)
    stars = sum(r["stargazerCount"] for r in u["repositories"]["nodes"])
    rows = [
        ("Contributions, last 12 months", f'{c["contributionCalendar"]["totalContributions"]:,}'),
        ("Current streak", f"{current} days"),
        ("Longest streak this year", f"{longest} days"),
        ("Pull requests", f'{c["totalPullRequestContributions"]:,}'),
        ("Public repositories", f'{u["repositories"]["totalCount"]}'),
        ("Stars earned", f"{stars}"),
    ]
    inner = "".join(
        f'<g class="fade" style="animation-delay:{150 * k}ms"><text class="l" x="28" y="{68 + 22 * k}">{escape(a)}</text>'
        f'<text class="v" x="467" y="{68 + 22 * k}" text-anchor="end">{escape(b)}</text></g>'
        for k, (a, b) in enumerate(rows))
    return frame(495, 200, "The night watch, in numbers", inner)


def langs_card(u):
    total = {}
    color = {}
    for r in u["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            n = e["node"]["name"]
            if n in SKIP_LANGS:
                continue
            total[n] = total.get(n, 0) + e["size"]
            color[n] = e["node"]["color"] or GILT
    top = sorted(total.items(), key=lambda x: -x[1])[:6]
    s = sum(v for _, v in top) or 1
    bar, x = [], 28.0
    for n, v in top:
        w = 439 * v / s
        bar.append(f'<rect x="{x:.1f}" y="54" width="{max(w - 2, 1):.1f}" height="10" fill="{color[n]}"/>')
        x += w
    legend = "".join(
        f'<g class="fade" style="animation-delay:{120 * k}ms" transform="translate({28 + (k % 2) * 225} {92 + (k // 2) * 28})">'
        f'<circle cx="5" cy="-4" r="5" fill="{color[n]}"/><text class="v" x="18" y="0">{escape(n)}</text>'
        f'<text class="l" x="200" y="0" text-anchor="end">{100 * v / s:.1f}%</text></g>'
        for k, (n, v) in enumerate(top))
    inner = f'<clipPath id="r"><rect x="28" y="54" width="439" height="10" rx="5"/></clipPath><g clip-path="url(#r)">{"".join(bar)}</g>{legend}'
    inner += f'<text class="l" x="28" y="186" font-size="11">Public repositories, by size of code. Notebooks and markup left out.</text>'
    return frame(495, 200, "Languages I write in", inner)


def activity_card(days):
    last = days[-60:]
    n = len(last)
    peak = max([d["contributionCount"] for d in last] + [1])
    w, h, x0, y0, gw, gh = 1000, 260, 50, 60, 920, 150

    def pt(k, c):
        return x0 + gw * k / (n - 1), y0 + gh - gh * c / peak

    pts = [pt(k, d["contributionCount"]) for k, d in enumerate(last)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"{x0},{y0 + gh} " + line + f" {x0 + gw},{y0 + gh}"
    grid = "".join(
        f'<line x1="{x0}" x2="{x0 + gw}" y1="{y0 + gh * f:.1f}" y2="{y0 + gh * f:.1f}" stroke="{EDGE}"/>'
        f'<text class="l" x="{x0 - 10}" y="{y0 + gh * f + 4:.1f}" text-anchor="end" font-size="11">{round(peak * (1 - f))}</text>'
        for f in (0, 0.5, 1))
    ticks = "".join(
        f'<text class="l" x="{pts[k][0]:.1f}" y="{y0 + gh + 24}" text-anchor="middle" font-size="11">'
        f'{dt.date.fromisoformat(last[k]["date"]).strftime("%d %b")}</text>'
        for k in range(0, n, 10))
    dots = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.5" fill="{GILT_HI}"/>' for x, y in pts)
    inner = f"""<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{GILT}" stop-opacity="0.45"/><stop offset="1" stop-color="{GILT}" stop-opacity="0"/></linearGradient></defs>
{grid}{ticks}<polygon points="{area}" fill="url(#g)"/>
<polyline points="{line}" fill="none" stroke="{GILT}" stroke-width="2" stroke-linejoin="round" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1">
<animate attributeName="stroke-dashoffset" from="1" to="0" dur="2s" fill="freeze"/></polyline>{dots}"""
    return frame(w, h, "Contributions, the last 60 nights", inner)


def pin_card(name, url, desc, lang, lcolor, stars=None, forks=None):
    words, lines, cur = (desc or "").split(), [], ""
    for wd in words:
        if len(cur) + len(wd) > 58:
            lines.append(cur)
            cur = wd
        else:
            cur = (cur + " " + wd).strip()
    lines.append(cur)
    lines = lines[:3]
    body = "".join(f'<text class="l" x="24" y="{66 + 18 * k}">{escape(t)}</text>' for k, t in enumerate(lines) if t)
    meta = f'<circle cx="30" cy="139" r="6" fill="{lcolor or GILT}"/><text class="v" x="42" y="144" font-size="13">{escape(lang or "")}</text>'
    if stars:
        meta += f'<text class="l" x="376" y="144" text-anchor="end">★ {stars}   ⑂ {forks}</text>'
    return frame(400, 160, name, body + meta)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    u = gql(QUERY, {"login": USER})["user"]
    days = [d for wk in u["contributionsCollection"]["contributionCalendar"]["weeks"] for d in wk["contributionDays"]]
    today = dt.date.today().isoformat()
    days = [d for d in days if d["date"] <= today]
    files = {"stats.svg": stats_card(u, days), "langs.svg": langs_card(u), "activity.svg": activity_card(days)}
    for name in PINS:
        r = repo(name)
        pl = r["primaryLanguage"] or {}
        files[f"pin-{name.lower().replace('.', '-')}.svg"] = pin_card(
            r["name"], r["url"], DESC.get(name) or r["description"], pl.get("name"), pl.get("color"), r["stargazerCount"], r["forkCount"])
    for name, p in STATIC_PINS.items():
        files[f"pin-{name.lower().replace(' ', '-')}.svg"] = pin_card(name, p["url"], p["desc"], p["lang"], p["color"])
    for f, svg in files.items():
        (OUT / f).write_text(svg, encoding="utf-8")
        print("wrote", f)


if __name__ == "__main__":
    main()
