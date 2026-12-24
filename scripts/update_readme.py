#!/usr/bin/env python3
"""Update the profile README project cards from live public GitHub repositories."""
import html
import json
import os
import re
import urllib.request

USERNAME = "jeetchoudharidev"
README = "README.md"
START = "<!-- PROJECTS:START -->"
END = "<!-- PROJECTS:END -->"
PRIORITY = [
    "DSA-GPT",
    "document-copilot",
    "OceanWatch",
    "wallet-risk-scorer",
    "MuleTrace-India",
    "cloud-incident-tracker",
    "quick-comment-analyzer-chromeextension",
    "ComplianceAudito",
]
MAX_PROJECTS = 8
DESCRIPTIONS = {
    "DSA-GPT": "A Python and PyTorch DSA assistant featuring a from-scratch Transformer, QLoRA fine-tuned coding model, and compiler-verified C++17 solutions.",
    "document-copilot": "A document Q&A assistant that gives analysts sourced, citable answers using FastAPI, React, Supabase pgvector, Postgres full-text search, and OpenAI.",
    "OceanWatch": "Maritime oil-spill detection and vessel attribution for Indian waters using SAR imagery, drift modelling, vessel data, and evidence-aware incident analysis.",
    "wallet-risk-scorer": "An AI/ML wallet-risk scoring engine with graph features, model benchmarking, calibration, explainability, and a FastAPI service.",
    "MuleTrace-India": "An India-focused project exploring mule-account tracing and financial-crime intelligence.",
    "cloud-incident-tracker": "A MERN incident-management dashboard for outages, severity filtering, service health, and incident lifecycle workflows.",
    "quick-comment-analyzer-chromeextension": "A Chrome extension that analyzes selected webpage text and returns sentiment labels, star ratings, and model confidence using a hosted Flask API.",
    "ComplianceAudito": "An OpenEnv document-auditing environment for GDPR/CCPA compliance, with clause review actions and evaluation graders.",
}


def get_repositories():
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "jeet-profile-readme-updater",
    }
    token = os.getenv("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    url = f"https://api.github.com/users/{USERNAME}/repos?per_page=100&sort=updated"
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def card(repo):
    name = html.escape(repo["name"])
    url = html.escape(repo["html_url"], quote=True)
    description = html.escape(repo.get("description") or DESCRIPTIONS.get(repo["name"]) or "Explore the source code and project documentation.")
    language = html.escape(repo.get("language") or "Multiple technologies")
    pushed = (repo.get("pushed_at") or "")[:10] or "N/A"
    stars = repo.get("stargazers_count", 0)
    return f"""<td width="50%" valign="top">

### <a href="{url}">{name}</a>

{description}

<sub><b>{language}</b> &nbsp;·&nbsp; ★ {stars} &nbsp;·&nbsp; Updated {pushed}</sub>

<a href="{url}">VIEW REPOSITORY →</a>

</td>"""


def render(repositories):
    by_name = {repo["name"]: repo for repo in repositories}
    selected = []
    for name in PRIORITY:
        repo = by_name.get(name)
        if repo and not repo.get("archived") and repo.get("size", 0) > 0:
            selected.append(repo)

    for repo in repositories:
        if len(selected) >= MAX_PROJECTS:
            break
        if (repo["name"] == USERNAME or repo.get("archived") or repo.get("fork")
                or repo.get("size", 0) == 0 or repo in selected):
            continue
        selected.append(repo)

    rows = []
    for index in range(0, min(len(selected), MAX_PROJECTS), 2):
        left = card(selected[index])
        right = card(selected[index + 1]) if index + 1 < len(selected) else '<td width="50%"></td>'
        rows.append("<tr>\n" + left + "\n" + right + "\n</tr>")
    if not rows:
        return "_No public repositories are available yet._"
    return '<table width="100%">\n' + "\n".join(rows) + "\n</table>"


def main():
    with open(README, "r", encoding="utf-8") as file:
        content = file.read()
    if START not in content or END not in content:
        raise SystemExit("Project markers are missing; refusing to modify README.")
    projects = render(get_repositories())
    updated = re.sub(
        re.escape(START) + r".*?" + re.escape(END),
        START + "\n" + projects + "\n" + END,
        content,
        count=1,
        flags=re.S,
    )
    if updated != content:
        with open(README, "w", encoding="utf-8") as file:
            file.write(updated)
        print("README project section refreshed.")
    else:
        print("README already up to date.")


if __name__ == "__main__":
    main()
