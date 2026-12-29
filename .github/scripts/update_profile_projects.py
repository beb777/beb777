import html
import json
import os
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen


OWNER = os.environ["GITHUB_REPOSITORY_OWNER"]
TOKEN = os.environ["GITHUB_TOKEN"]
README = Path(__file__).resolve().parents[2] / "README.md"
START = "<!-- recent-projects:start -->"
END = "<!-- recent-projects:end -->"
API_URL = os.environ.get("GITHUB_API_URL", "https://api.github.com").rstrip("/")


def recent_projects():
    projects = []
    page = 1
    while len(projects) < 4:
        query = urlencode(
            {"type": "owner", "sort": "updated", "direction": "desc", "per_page": 100, "page": page}
        )
        request = Request(
            f"{API_URL}/users/{OWNER}/repos?{query}",
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {TOKEN}",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )
        with urlopen(request, timeout=30) as response:
            repositories = json.load(response)

        if not repositories:
            break

        for repository in repositories:
            if (
                repository["fork"]
                or repository["size"] == 0
                or repository["name"].casefold() == OWNER.casefold()
            ):
                continue
            projects.append(repository)
            if len(projects) == 4:
                break

        if len(repositories) < 100:
            break
        page += 1

    if not projects:
        raise RuntimeError(f"No public, non-fork repositories found for {OWNER}")

    lines = [
        "| Project | A little about it | Built with | Stars |",
        "|:--|:--|:--:|--:|",
    ]
    for repository in projects:
        name = html.escape(repository["name"])
        description = html.escape(
            (repository.get("description") or "Project in progress")
            .replace("\n", " ")
            .replace("|", "&#124;")
            .strip()
        )
        language = html.escape(repository.get("language") or "—")
        stars = repository.get("stargazers_count", 0)
        lines.append(
            f"| [{name}]({repository['html_url']}) | {description} | {language} | ⭐ {stars} |"
        )
    return "\n".join(lines)


content = README.read_text(encoding="utf-8")
if START not in content or END not in content:
    raise ValueError(f"README is missing the {START} and {END} markers")

start = content.index(START) + len(START)
end = content.index(END, start)
updated = content[:start] + "\n" + recent_projects() + "\n" + content[end:]
if updated != content:
    README.write_text(updated, encoding="utf-8")
