"""
Two reading aids for blog posts, added after the "How this was tested" label.

1. Series box. A post that sets ``series: <key>`` and ``series_part: <n>`` gets a
   collapsed box listing every part of that series with its result, the current
   part marked, and previous / next links. Each part carries its own short label
   and result in front matter (``series_short``, ``series_result``), so the box
   only ever repeats what that post says. Series keys are listed in SERIES below.

2. "Jump to a section". Posts with JUMP_MIN or more H2 sections get a collapsed
   list of those sections. Blog posts have no table of contents on any screen
   size (the right rail shows the author card instead), so this is the only way
   to skip ahead in a long post.

Both are kept out of search snippets and the site search index.
"""
import html
import logging

import yaml
from mkdocs.utils import get_relative_url

log = logging.getLogger("mkdocs.hooks.series_nav")

SERIES = {
    "enrollment-atlas": {
        "name": "Windows enrollment atlas",
        "hub": "blog/posts/intune-enrollment-atlas.md",
    },
}
JUMP_MIN = 8
_members = {}  # series key -> list of (part, src_uri, short, result)


def on_files(files, config):
    """Read every post's series front matter up front, so each part knows all
    of its siblings whatever order pages render in."""
    _members.clear()
    for f in files:
        if not f.src_uri.startswith("blog/posts/") or not f.src_uri.endswith(".md"):
            continue
        try:
            with open(f.abs_src_path, encoding="utf-8") as fh:
                text = fh.read()
            meta = yaml.safe_load(text.split("---", 2)[1]) if text.startswith("---") else {}
        except (OSError, yaml.YAMLError, IndexError):
            continue
        if not isinstance(meta, dict) or meta.get("draft"):
            continue
        key = meta.get("series")
        if not key:
            continue
        if key not in SERIES:
            log.warning("%s: unknown series '%s'", f.src_uri, key)
            continue
        try:
            part = int(meta.get("series_part"))
        except (TypeError, ValueError):
            log.warning("%s: series '%s' without a numeric series_part", f.src_uri, key)
            continue
        _members.setdefault(key, []).append(
            (part, f.src_uri, str(meta.get("series_short", "")), str(meta.get("series_result", "")))
        )
    for key, parts in _members.items():
        parts.sort()
        nums = [p[0] for p in parts]
        if len(set(nums)) != len(nums):
            log.warning("series '%s' has duplicate part numbers: %s", key, nums)
    return files


def _url(files, src_uri, page):
    f = files.get_file_from_path(src_uri)
    if not f:
        log.warning("%s: series link target %s not found", page.file.src_uri, src_uri)
        return None
    return get_relative_url(f.url, page.url)


def _series_box(page, files):
    key = page.meta.get("series")
    parts = _members.get(key)
    if not parts:
        return ""
    me = page.file.src_uri
    idx = next((i for i, p in enumerate(parts) if p[1] == me), None)
    if idx is None:
        return ""
    name = SERIES[key]["name"]
    total = max(p[0] for p in parts)  # a draft part doesn't shrink 'of N'
    rows = []
    for part, src, short, result in parts:
        label = html.escape(short)
        res = ('<span class="kk-series__r">' + html.escape(result) + "</span>") if result else ""
        num = '<span class="kk-series__n">' + str(part) + "</span>"
        if src == me:
            rows.append('<li class="kk-series__item is-current" aria-current="page">'
                        + num + '<span class="kk-series__t">' + label + "</span>" + res + "</li>")
        else:
            href = _url(files, src, page)
            rows.append('<li class="kk-series__item">' + num + '<a class="kk-series__t" href="'
                        + html.escape(href or "#") + '">' + label + "</a>" + res + "</li>")
    links = []
    if idx > 0:
        p = parts[idx - 1]
        links.append('<a rel="prev" href="' + html.escape(_url(files, p[1], page) or "#")
                     + '">&larr; Part ' + str(p[0]) + "</a>")
    hub = _url(files, SERIES[key]["hub"], page)
    if hub:
        links.append('<a href="' + html.escape(hub) + '">Series page</a>')
    if idx < len(parts) - 1:
        p = parts[idx + 1]
        links.append('<a rel="next" href="' + html.escape(_url(files, p[1], page) or "#")
                     + '">Part ' + str(p[0]) + " &rarr;</a>")
    return (
        # data-nosnippet is only honoured on div/span/section, so the wrapper is a div.
        '<div class="kk-series" data-nosnippet data-search-exclude>'
        '<nav aria-label="' + html.escape(name) + ' parts">'
        "<details><summary>"
        '<span class="kk-series__k">Lab series</span> '
        + html.escape(name) + ", part " + str(parts[idx][0]) + " of " + str(total)
        + "</summary>"
        '<ol class="kk-series__list">' + "".join(rows) + "</ol>"
        '<p class="kk-series__nav">' + "".join(links) + "</p>"
        "</details></nav></div>"
    )


def _h2s(page):
    out = []
    for item in page.toc or []:
        if item.level == 1:
            out.extend(item.children)
        elif item.level == 2:
            out.append(item)
    return out


def _jump_box(page):
    h2s = _h2s(page)
    if len(h2s) < JUMP_MIN:
        return ""
    items = "".join('<li><a href="' + html.escape(i.url) + '">' + i.title + "</a></li>" for i in h2s)
    return (
        '<div class="kk-jump-wrap" data-nosnippet data-search-exclude>'
        '<details class="kk-jump">'
        "<summary>Jump to a section</summary>"
        "<ul>" + items + "</ul></details></div>"
    )


def _insert_at(html_text):
    """After the "How this was tested" label; else after the first text
    paragraph below the H1 (the answer-first opener)."""
    i = html_text.find('<div class="kk-tested"')
    if i != -1:
        j = html_text.find("</div>", i)
        if j != -1:
            return j + len("</div>")
    h1 = html_text.find("</h1>")
    pos = h1 if h1 != -1 else 0
    while True:
        p = html_text.find("<p>", pos)
        if p == -1:
            return None
        end = html_text.find("</p>", p)
        if end == -1:
            return None
        if "<img" not in html_text[p:end]:
            return end + len("</p>")
        pos = end


def on_page_content(html_text, page, config, files):
    if not page.file.src_uri.startswith("blog/posts/") or page.meta.get("draft"):
        return html_text
    block = _series_box(page, files) + _jump_box(page)
    if not block:
        return html_text
    at = _insert_at(html_text)
    if at is None:
        return html_text
    return html_text[:at] + "\n" + block + "\n" + html_text[at:]
