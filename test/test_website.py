"""Checks for the Project Lapis download page in website/."""
import os
import re
from html.parser import HTMLParser
from pathlib import Path

import pytest

SITE = Path(__file__).resolve().parent.parent / "website"
PAGE = SITE / "index.html"
GITHUB = "https://github.com/Uthjos/Project-Lapis-"


class PageParser(HTMLParser):
    """Collects title, text, links, kbd labels, image sources and comments."""

    def __init__(self):
        super().__init__()
        self.title = ""
        self.text = []
        self.links = []  # (href, text)
        self.kbd = []
        self.images = []
        self.comments = []
        self._stack = []
        self._link = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self._stack.append(tag)
        if tag == "a":
            self._link = [attrs.get("href", ""), ""]
        elif tag == "img":
            self.images.append(attrs.get("src", ""))
        elif tag == "link" and "icon" in (attrs.get("rel") or ""):
            self.images.append(attrs.get("href", ""))

    def handle_endtag(self, tag):
        if tag == "a" and self._link is not None:
            self.links.append((self._link[0], self._link[1].strip()))
            self._link = None
        if self._stack and self._stack[-1] == tag:
            self._stack.pop()

    def handle_data(self, data):
        current = self._stack[-1] if self._stack else ""
        if current == "title":
            self.title += data
        elif current == "kbd":
            self.kbd.append(data.strip())
        if current not in ("style", "script"):
            self.text.append(data)
        if self._link is not None:
            self._link[1] += data

    def handle_comment(self, data):
        self.comments.append(data)


@pytest.fixture(scope="module")
def html():
    return PAGE.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def page(html):
    parser = PageParser()
    parser.feed(html)
    return parser


def page_text(page):
    return " ".join(" ".join(page.text).split())


def test_title_and_name(html, page):
    assert "Project Lapis" in page.title
    assert "lapiz" not in html.lower()


def test_team_credits(page):
    text = page_text(page)
    for name in ("Joseph Murtha", "Rocky Xiong", "Nasrudin Olaad"):
        assert name in text
    assert any(href == GITHUB for href, _ in page.links)


def test_controls_listed(page):
    assert "W A S D" in page.kbd
    assert "Space" in page.kbd


def test_placeholder_links_marked(page):
    placeholders = [label.lower() for href, label in page.links if href == "#"]
    assert sum("download" in label for label in placeholders) >= 1
    assert sum("wiki" in label for label in placeholders) >= 2
    todos = [c for c in page.comments if "TODO" in c]
    assert len(todos) == len(placeholders)


def test_planned_features_labelled(page):
    sentences = re.split(r"(?<=[.!?])\s+", page_text(page))
    for feature in ("multiplayer", "cloud saves"):
        hits = [s for s in sentences if feature in s.lower()]
        assert hits, f"{feature} not mentioned"
        for sentence in hits:
            assert "planned" in sentence.lower(), sentence


def test_wiki_described_as_upcoming(page):
    text = page_text(page)
    assert "are written up" not in text
    assert "will be written up on the Project Lapis wiki" in text


def exists_with_exact_case(target):
    """is_file() ignores letter case on Windows and macOS; Render (Linux) does not."""
    return target.is_file() and target.name in os.listdir(target.parent)


def test_images_exist(html, page):
    sources = page.images + re.findall(r"url\(['\"]?([^'\")]+)", html)
    sources = [s for s in sources if not s.startswith("https://fonts.")]
    assert sources, "page shows no images"
    for src in sources:
        assert not src.startswith(("/", "..", "src/", "http")), src
        target = (SITE / src).resolve()
        assert SITE in target.parents and exists_with_exact_case(target), src
