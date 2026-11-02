"""Tests for the GitHub-issue notifier and its link in the Telegram message."""
import httpx
import pytest

from app.notifiers.github_issue import create_github_issue, format_issue
from app.notifiers.telegram import format_message


def test_release_formats_title_and_body():
    title, body = format_issue(
        "postgres/postgres", "github", "release", "PostgreSQL 18.1", "REL_18_1",
        "https://github.com/postgres/postgres/releases/tag/REL_18_1",
    )
    assert title == "Package request: postgres/postgres REL_18_1"
    assert "**postgres/postgres** (github)" in body
    assert "**Name:** PostgreSQL 18.1" in body
    assert "**Tag:** `REL_18_1`" in body
    assert "https://github.com/postgres/postgres/releases/tag/REL_18_1" in body


def test_tag_only_uses_tag_as_version_and_skips_redundant_name():
    title, body = format_issue("owner/repo", "gitea", "tag", "v2.0.0", "v2.0.0", "")
    assert title == "Package request: owner/repo v2.0.0"
    assert "**Name:**" not in body  # name == tag, nothing extra to say
    assert "**Link:**" not in body  # no url


def test_backticks_in_tag_do_not_break_the_code_span():
    _, body = format_issue("owner/repo", "github", "tag", "", "v1`; DROP", "")
    assert "`v1'; DROP`" in body


async def test_create_issue_returns_html_url():
    url = "https://github.com/owner/tracker/issues/7"
    transport = httpx.MockTransport(lambda _: httpx.Response(201, json={"html_url": url}))
    async with httpx.AsyncClient(transport=transport) as client:
        assert await create_github_issue(client, "tok", "owner/tracker", "t", "b") == url


async def test_create_issue_raises_on_api_error():
    transport = httpx.MockTransport(lambda _: httpx.Response(403, text="nope"))
    async with httpx.AsyncClient(transport=transport) as client:
        with pytest.raises(RuntimeError):
            await create_github_issue(client, "tok", "owner/tracker", "t", "b")


def test_telegram_message_links_the_issue():
    text = format_message(
        "o/r", "github", "release", "v1", "v1", "https://x/rel",
        'https://github.com/o/t/issues/7"',
    )
    assert '<a href="https://github.com/o/t/issues/7&quot;">View GitHub issue</a>' in text


def test_telegram_message_without_issue_has_no_link():
    assert "issue" not in format_message("o/r", "github", "tag", "v1", "v1", "https://x/rel")
