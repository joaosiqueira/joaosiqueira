"""Builds assets/stats-{dark,light}.svg from the GitHub GraphQL API.

Usage: GITHUB_TOKEN=... python3 scripts/stats.py
Locally, falls back to `gh auth token`. Runs daily in .github/workflows/stats.yml.
"""

import datetime as dt
import json
import os
import subprocess
import urllib.request
from collections import Counter

from build import MONO, OUT, SANS, THEMES, svg

USER = "joaosiqueira"

QUERY = """
query($login: String!, $cursor: String) {
  user(login: $login) {
    followers { totalCount }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
    repositories(first: 100, after: $cursor, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}
"""

LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
RAMP = {
    "dark": ["#161b22", "#1b4d2e", "#1f8d49", "#4fb862", "#9be38f"],
    "light": ["#ebeef1", "#c4e8b8", "#7dc975", "#2f9e4f", "#17663a"],
}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def token():
    tok = os.environ.get("GITHUB_TOKEN")
    if tok:
        return tok
    return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()


def gql(variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token()}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(data["errors"])
    return data["data"]["user"]


def fetch():
    user = gql({"login": USER, "cursor": None})
    repos = list(user["repositories"]["nodes"])
    page = user["repositories"]["pageInfo"]
    while page["hasNextPage"]:
        more = gql({"login": USER, "cursor": page["endCursor"]})["repositories"]
        repos += more["nodes"]
        page = more["pageInfo"]
    langs, colors = Counter(), {}
    for repo in repos:
        for e in repo["languages"]["edges"]:
            langs[e["node"]["name"]] += e["size"]
            colors[e["node"]["name"]] = e["node"]["color"] or "#8b949e"
    cal = user["contributionsCollection"]["contributionCalendar"]
    return dict(
        contributions=cal["totalContributions"],
        weeks=cal["weeks"],
        repos=user["repositories"]["totalCount"],
        stars=sum(r["stargazerCount"] for r in repos),
        followers=user["followers"]["totalCount"],
        langs=langs,
        colors=colors,
    )


def render(theme, d):
    t = THEMES[theme]
    ramp = RAMP[theme]
    W, H = 1200, 400
    p = []

    # Números
    figures = [
        (f'{d["contributions"]:,}', "CONTRIBUTIONS, LAST YEAR"),
        (str(d["repos"]), "PUBLIC REPOSITORIES"),
        (str(d["stars"]), "STARS"),
        (str(d["followers"]), "FOLLOWERS"),
    ]
    for i, (num, label) in enumerate(figures):
        x = 2 + i * 300
        p.append(
            f'<text x="{x}" y="46" font-family="{SANS}" font-size="40" font-weight="700" letter-spacing="-1.2" fill="{t["text"]}">{num}</text>'
            f'<text x="{x + 1}" y="72" font-family="{MONO}" font-size="11.5" letter-spacing="1.6" fill="{t["muted"]}">{label}</text>'
        )

    # Calendário de contribuições como grade de pixels
    cell, gap = 18, 4.6
    gx, gy = 2, 124
    weeks = d["weeks"][-52:]
    last_month = None
    for wi, week in enumerate(weeks):
        x = gx + wi * (cell + gap)
        first = dt.date.fromisoformat(week["contributionDays"][0]["date"])
        if first.month != last_month and first.day <= 7 and wi < len(weeks) - 2:
            p.append(f'<text x="{x}" y="{gy - 12}" font-family="{MONO}" font-size="11" fill="{t["muted"]}">{MONTHS[first.month - 1]}</text>')
            last_month = first.month
        for day in week["contributionDays"]:
            wd = (dt.date.fromisoformat(day["date"]).weekday() + 1) % 7  # domingo = 0
            y = gy + wd * (cell + gap)
            lvl = LEVELS.index(day["contributionLevel"])
            p.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="4" fill="{ramp[lvl]}"/>')
    gw = len(weeks) * (cell + gap) - gap
    gh = 7 * (cell + gap) - gap

    # Varredura lenta sobre o calendário
    p.append(
        f'<defs><linearGradient id="sweep" x1="0" x2="1"><stop offset="0" stop-color="{t["accent"]}" stop-opacity="0"/>'
        f'<stop offset="1" stop-color="{t["accent"]}" stop-opacity="0.35"/></linearGradient></defs>'
        f'<rect x="{gx}" y="{gy - 4}" width="60" height="{gh + 8}" fill="url(#sweep)" opacity="0">'
        f'<animate attributeName="x" values="{gx - 60};{gx + gw};{gx + gw}" keyTimes="0;0.6;1" dur="10s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="0;1;1;0;0" keyTimes="0;0.05;0.55;0.6;1" dur="10s" repeatCount="indefinite"/></rect>'
    )

    # Escala
    sx = gx + gw - 5 * 16 - 70
    sy = gy + gh + 28
    p.append(f'<text x="{sx - 8}" y="{sy + 10}" text-anchor="end" font-family="{MONO}" font-size="11" fill="{t["muted"]}">less</text>')
    for i, c in enumerate(ramp):
        p.append(f'<rect x="{sx + i * 16}" y="{sy}" width="12" height="12" rx="3" fill="{c}"/>')
    p.append(f'<text x="{sx + 5 * 16 + 4}" y="{sy + 10}" font-family="{MONO}" font-size="11" fill="{t["muted"]}">more</text>')

    # Linguagens (bytes nos repositórios públicos próprios)
    top = d["langs"].most_common(6)
    total = sum(d["langs"].values()) or 1
    by = sy + 50
    x = gx
    bar_w = gw
    for name, size in top:
        w = bar_w * size / total
        p.append(f'<rect x="{x:.1f}" y="{by}" width="{max(w - 3, 2):.1f}" height="8" rx="4" fill="{d["colors"][name]}"/>')
        x += w
    lx = gx
    for name, size in top:
        label = f"{name} {100 * size / total:.1f}%"
        p.append(
            f'<circle cx="{lx + 5}" cy="{by + 32}" r="5" fill="{d["colors"][name]}"/>'
            f'<text x="{lx + 16}" y="{by + 36}" font-family="{MONO}" font-size="11.5" fill="{t["muted"]}">{label}</text>'
        )
        lx += 16 + len(label) * 7.1 + 26

    return svg(W, H, "".join(p), f'{d["contributions"]} contributions in the last year')


def main():
    d = fetch()
    for theme in THEMES:
        (OUT / f"stats-{theme}.svg").write_text(render(theme, d), encoding="utf-8")
    print(f'ok: {d["contributions"]} contributions, {d["repos"]} repos, {d["stars"]} stars, {d["followers"]} followers')


if __name__ == "__main__":
    main()
