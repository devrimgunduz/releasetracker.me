"""File a GitHub issue when a watched repository shows a new release/tag.

Unlike Telegram (many bots, many chats) or email (one shared digest), this
channel has a single global target — GITHUB_ISSUE_REPO — since the use case is
a packaging tracker or similar single inbox (e.g. pgdg-packaging/pgdg-rpms)
that should hear about new releases across many watched repos, not a
per-repository destination.
"""
from __future__ import annotations

import httpx


def _md_safe(text: str) -> str:
    """Backticks inside an inline code span would close it early. Dropping
    them is enough — GitHub renders the rest of the body as trusted-author
    Markdown regardless, so this isn't a security boundary, just tidiness."""
    return (text or "").replace("`", "'")


def format_issue(
    repo_slug: str, forge: str, kind: str, name: str, tag: str, url: str
) -> tuple[str, str]:
    """Build (title, body) for the packaging-request issue."""
    label = "release" if kind == "release" else "tag"
    version = tag or name or "unknown version"
    title = f"Package request: {repo_slug} {_md_safe(version)}"

    lines = [f"A new {label} was detected for **{repo_slug}** ({forge})."]
    if name and name != version:
        lines.append(f"\n**Name:** {_md_safe(name)}")
    if tag:
        lines.append(f"\n**Tag:** `{_md_safe(tag)}`")
    if url:
        lines.append(f"\n**Link:** {url}")
    lines.append("\n_Filed automatically by Release Radar._")
    return title, "\n".join(lines)


def _headers(token: str) -> dict[str, str]:
    return {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def issue_number(issue_url: str, target_repo: str) -> int | None:
    """Issue number if issue_url is an issue in target_repo, else None."""
    prefix = f"https://github.com/{target_repo}/issues/"
    if not issue_url.startswith(prefix):
        return None
    num = issue_url[len(prefix):]
    return int(num) if num.isdigit() else None


async def update_open_issue(
    client: httpx.AsyncClient, token: str, target_repo: str, number: int, title: str, body: str
) -> bool:
    """If the issue is still open, retitle it (and refresh its body) for the newest
    version, add a comment recording that version so the history is kept, and
    return True. Return False if it is closed/gone, so the caller files
    a new one. Raise on other API errors so the caller retries next cycle."""
    url = f"https://api.github.com/repos/{target_repo}/issues/{number}"
    resp = await client.get(url, headers=_headers(token))
    if resp.status_code in (404, 410):
        return False
    if resp.status_code != 200:
        raise RuntimeError(f"GitHub issues API {resp.status_code}: {resp.text[:300]}")
    data = resp.json()
    if data.get("state") != "open" or "pull_request" in data:
        return False
    resp = await client.patch(url, headers=_headers(token), json={"title": title, "body": body})
    if resp.status_code != 200:
        raise RuntimeError(f"GitHub issues API {resp.status_code}: {resp.text[:300]}")
    resp = await client.post(f"{url}/comments", headers=_headers(token), json={"body": body})
    if resp.status_code != 201:
        raise RuntimeError(f"GitHub issues API {resp.status_code}: {resp.text[:300]}")
    return True


async def create_github_issue(
    client: httpx.AsyncClient, token: str, target_repo: str, title: str, body: str
) -> str:
    """Return the new issue's web URL. Raise on failure so the caller can record
    it and retry next cycle."""
    resp = await client.post(
        f"https://api.github.com/repos/{target_repo}/issues",
        headers=_headers(token),
        json={"title": title, "body": body},
    )
    if resp.status_code != 201:
        raise RuntimeError(f"GitHub issues API {resp.status_code}: {resp.text[:300]}")
    return resp.json().get("html_url", "")
