import html
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen


OWNER = os.environ["GITHUB_REPOSITORY_OWNER"]
TOKEN = os.environ["GITHUB_TOKEN"]
ROOT = Path(__file__).resolve().parents[2]
README = ROOT / "README.md"
DASHBOARD = ROOT / "images" / "profile-dashboard.svg"
START = "<!-- recent-projects:start -->"
END = "<!-- recent-projects:end -->"
API_URL = os.environ.get("GITHUB_API_URL", "https://api.github.com").rstrip("/")
LANGUAGE_COLORS = {
    "Python": "#ffd166",
    "JavaScript": "#f7df1e",
    "TypeScript": "#56b6f2",
    "HTML": "#ff8066",
    "CSS": "#b18cff",
    "Shell": "#43e6b4",
    "Jupyter Notebook": "#ff9c66",
    "C": "#8da5ff",
    "C++": "#f58bba",
}
PALETTE = ["#3776AB", "#43B581", "#FF6B6B", "#9B5DE5"]


def github_get(path, params=None):
    query = f"?{urlencode(params)}" if params else ""
    request = Request(
        f"{API_URL}{path}{query}",
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {TOKEN}",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def public_projects():
    repositories = []
    page = 1
    while True:
        batch = github_get(
            f"/users/{OWNER}/repos",
            {
                "type": "owner",
                "sort": "updated",
                "direction": "desc",
                "per_page": 100,
                "page": page,
            },
        )
        if not batch:
            break
        repositories.extend(batch)
        if len(batch) < 100:
            break
        page += 1

    projects = [
        repository
        for repository in repositories
        if repository.get("private", True) is False
        and not repository["fork"]
        and repository["size"] > 0
        and repository["name"].casefold() != OWNER.casefold()
    ]
    if not projects:
        raise RuntimeError(f"No public, non-fork repositories found for {OWNER}")
    return projects


def project_rows(projects):
    cards = []
    for index, repository in enumerate(projects[:4]):
        name = repository["name"]
        badge_name = quote(name, safe="").replace("-", "%2D")
        color = PALETTE[index % len(PALETTE)].lstrip("#")
        badge_url = (
            f"https://img.shields.io/badge/{badge_name}-OPEN-{color}"
            "?style=for-the-badge&logo=github&logoColor=white"
        )
        badge = f"[![{html.escape(name)}]({badge_url})]({repository['html_url']})"
        language = html.escape(repository.get("language") or "🛠️")
        stars = repository.get("stargazers_count", 0)
        cards.append((badge, f"{language} · ⭐ {stars}"))

    if len(cards) % 2:
        cards.append(("", ""))
    lines = ["| | |", "|:--|:--|"]
    for index in range(0, len(cards), 2):
        left, right = cards[index : index + 2]
        lines.append(f"| {left[0]} | {right[0]} |")
        lines.append(f"| {left[1]} | {right[1]} |")
    return "\n".join(lines)


def svg_text(value):
    return html.escape(str(value), quote=True)


def dashboard_svg(projects):
    languages = {}
    for repository in projects:
        language = repository.get("language")
        if language:
            languages[language] = languages.get(language, 0) + 1
    ranked_languages = sorted(languages.items(), key=lambda item: (-item[1], item[0]))[:5]
    total_repositories = len(projects)
    total_stars = sum(repository.get("stargazers_count", 0) for repository in projects)
    total_forks = sum(repository.get("forks_count", 0) for repository in projects)
    updated = datetime.now(timezone.utc).strftime("%d %b %Y")

    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="390" viewBox="0 0 1000 390" role="img" aria-labelledby="title desc">',
        '<title id="title">Bebo Arma’s live GitHub dashboard</title>',
        '<desc id="desc">Automatically refreshed public project, star, fork, and programming language totals.</desc>',
        "<defs>",
        '<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#11152f"/><stop offset="1" stop-color="#29205b"/></linearGradient>',
        '<linearGradient id="accent" x1="0" y1="0" x2="1" y2="0"><stop stop-color="#19e6c1"/><stop offset=".52" stop-color="#5b8cff"/><stop offset="1" stop-color="#ff5caa"/></linearGradient>',
        "</defs>",
        '<rect width="1000" height="390" rx="26" fill="url(#bg)"/>',
        '<circle cx="956" cy="30" r="145" fill="#ff5caa" opacity=".07"/>',
        '<circle cx="20" cy="390" r="130" fill="#19e6c1" opacity=".06"/>',
        '<text x="42" y="48" fill="#f4f5ff" font-family="Arial,Helvetica,sans-serif" font-size="19" font-weight="700" letter-spacing="2">GITHUB PROFILE PULSE</text>',
        f'<text x="958" y="47" fill="#aeb5d8" text-anchor="end" font-family="Arial,Helvetica,sans-serif" font-size="12">PUBLIC REPOS ONLY · {svg_text(updated).upper()}</text>',
        '<rect x="42" y="62" width="916" height="3" rx="1.5" fill="url(#accent)"/>',
    ]

    metrics = [
        ("PUBLIC PROJECTS", total_repositories, "#43e6b4"),
        ("COMMUNITY STARS", total_stars, "#ffc857"),
        ("FORKS", total_forks, "#ff5caa"),
    ]
    for index, (label, value, color) in enumerate(metrics):
        x = 42 + index * 232
        svg.extend(
            [
                f'<rect x="{x}" y="88" width="216" height="94" rx="15" fill="#ffffff" fill-opacity=".055" stroke="#ffffff" stroke-opacity=".1"/>',
                f'<text x="{x + 18}" y="119" fill="#aeb5d8" font-family="Arial,Helvetica,sans-serif" font-size="11" font-weight="700" letter-spacing="1">{label}</text>',
                f'<text x="{x + 18}" y="160" fill="{color}" font-family="Arial,Helvetica,sans-serif" font-size="34" font-weight="700">{value:,}</text>',
            ]
        )

    svg.extend(
        [
            '<text x="42" y="225" fill="#f4f5ff" font-family="Arial,Helvetica,sans-serif" font-size="15" font-weight="700">LANGUAGES ACROSS PUBLIC PROJECTS</text>',
        ]
    )
    if not ranked_languages:
        svg.append(
            '<text x="42" y="270" fill="#aeb5d8" font-family="Arial,Helvetica,sans-serif" font-size="14">Language data will appear as projects add source code.</text>'
        )
    else:
        max_count = ranked_languages[0][1]
        for index, (language, count) in enumerate(ranked_languages):
            y = 249 + index * 21
            bar_width = max(8, round(470 * count / max_count))
            color = LANGUAGE_COLORS.get(language, PALETTE[index % len(PALETTE)])
            svg.extend(
                [
                    f'<text x="42" y="{y + 13}" fill="#dfe3ff" font-family="Arial,Helvetica,sans-serif" font-size="12">{svg_text(language)}</text>',
                    f'<rect x="190" y="{y}" width="470" height="10" rx="5" fill="#ffffff" fill-opacity=".09"/>',
                    f'<rect x="190" y="{y}" width="{bar_width}" height="10" rx="5" fill="{color}"/>',
                    f'<text x="680" y="{y + 10}" fill="#aeb5d8" font-family="Arial,Helvetica,sans-serif" font-size="11">{count} {"project" if count == 1 else "projects"}</text>',
                ]
            )

    svg.extend(
        [
            '<rect x="742" y="205" width="216" height="147" rx="16" fill="#ffffff" fill-opacity=".055" stroke="#ffffff" stroke-opacity=".1"/>',
            '<text x="762" y="234" fill="#f4f5ff" font-family="Arial,Helvetica,sans-serif" font-size="13" font-weight="700">RECENT PUBLIC PROJECTS</text>',
        ]
    )
    for index, repository in enumerate(projects[:3]):
        y = 267 + index * 27
        name = svg_text(repository["name"])
        if len(name) > 23:
            name = name[:20] + "..."
        color = PALETTE[index % len(PALETTE)]
        svg.extend(
            [
                f'<circle cx="765" cy="{y - 4}" r="4" fill="{color}"/>',
                f'<text x="778" y="{y}" fill="#dfe3ff" font-family="Arial,Helvetica,sans-serif" font-size="11">{name}</text>',
            ]
        )
    svg.extend(
        [
            '<text x="42" y="370" fill="#7f88ac" font-family="Arial,Helvetica,sans-serif" font-size="10">AUTO-REFRESHED DAILY · NON-FORK PUBLIC REPOSITORIES ONLY</text>',
            "</svg>",
        ]
    )
    return "\n".join(svg) + "\n"


def replace_section(content, start_marker, end_marker, replacement, path):
    if content.count(start_marker) != 1 or content.count(end_marker) != 1:
        raise ValueError(f"{path} must contain exactly one {start_marker} and {end_marker}")
    start = content.index(start_marker) + len(start_marker)
    end = content.index(end_marker, start)
    return content[:start] + "\n" + replacement + "\n" + content[end:]


def main():
    projects = public_projects()
    content = README.read_text(encoding="utf-8")
    updated_readme = replace_section(
        content, START, END, project_rows(projects), "README.md"
    )
    dashboard = dashboard_svg(projects)
    if updated_readme != content:
        README.write_text(updated_readme, encoding="utf-8")
    if not DASHBOARD.exists() or DASHBOARD.read_text(encoding="utf-8") != dashboard:
        DASHBOARD.write_text(dashboard, encoding="utf-8")


if __name__ == "__main__":
    main()
