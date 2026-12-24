"""
Two small site-wide extras for blog posts.

1. "How this was tested" label after each post's answer-first opener (the
   ``<!-- more -->`` marker, or the H1 if there's no marker). Microsoft changes
   posts default to ``docs`` (no label shown), every other post defaults to ``lab``. A post can
   override it with front matter
   ``tested: lab | lab-tenant | mock | docs | docs-mock | pattern``.

2. The homepage "Latest writing" cards and post count are generated from the
   real posts at build time, so the homepage can't drift from the blog again.
   ``overrides/home.html`` carries two markers that are replaced in
   ``site/index.html`` after the build:
   ``<!--KK_LATEST_POSTS-->`` and ``<!--KK_POST_COUNT-->``.
"""
import datetime as _dt
import html
import logging
import os

log = logging.getLogger("mkdocs.hooks.post_extras")

LABELS = {
    "lab": "Built in my personal lab. Examples use synthetic data.",
    # Lab series run with real test accounts in the lab tenant (enrollment atlas).
    "lab-tenant": "Built in my personal lab. Test accounts in my lab tenant.",
    "mock": "Built in my personal lab with synthetic data. The script has only "
            "run against mocked Graph responses so far.",
    # Microsoft changes posts ("docs", "docs-mock") get no label: each one
    # already says in its own text and footer that it's written from
    # Microsoft's documentation, and how far its script was tested.
    "docs": None,
    "docs-mock": None,
    "pattern": "A pattern I've used, shown here with synthetic values. Check the "
               "behaviour in your own tenant.",
}
LATEST_COUNT = 3
_posts = {}


def on_pre_build(config):
    _posts.clear()


def _is_post(page):
    return page.file.src_uri.startswith("blog/posts/")


def _created(meta):
    d = meta.get("date")
    if isinstance(d, dict):
        d = d.get("created")
    if isinstance(d, _dt.datetime):
        d = d.date()
    if isinstance(d, str):
        d = _dt.date.fromisoformat(d[:10])
    return d


def _tested(meta):
    t = str(meta.get("tested", "")).strip().lower()
    if t in LABELS:
        return t
    cats = meta.get("categories") or []
    if isinstance(cats, str):
        cats = [cats]
    return "docs" if "Microsoft changes" in cats else "lab"


def on_page_markdown(markdown, page, config, files):
    if not _is_post(page) or page.meta.get("draft"):
        return markdown
    cats = page.meta.get("categories") or []
    if isinstance(cats, str):
        cats = [cats]
    _posts[page.url] = {
        "url": page.url,
        "title": page.meta.get("title") or page.title or "",
        "desc": page.meta.get("description", ""),
        "cat": cats[0] if cats else "",
        "date": _created(page.meta),
    }
    text = LABELS[_tested(page.meta)]
    if not text:
        return markdown
    # Placed after the answer-first opener (the <!-- more --> marker), kept out
    # of search snippets and the site search index.
    label = (
        '<div class="kk-tested" role="note" data-nosnippet data-search-exclude>'
        '<span class="kk-tested__k">How this was tested</span> '
        + html.escape(text)
        + "</div>"
    )
    lines = markdown.split("\n")
    in_fence, h1_at = False, None
    for i, line in enumerate(lines):
        if line.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if line.strip() == "<!-- more -->":
            lines.insert(i + 1, "\n" + label + "\n")
            return "\n".join(lines)
        if h1_at is None and line.startswith("# "):
            h1_at = i
    if h1_at is not None:
        lines.insert(h1_at + 1, "\n" + label + "\n")
        return "\n".join(lines)
    return markdown


def _card(p):
    d = p["date"]
    when = f"{d:%b} {d.day}, {d.year}" if d else ""
    meta = " &middot; ".join(x for x in (when, html.escape(p["cat"])) if x)
    return (
        '<a class="post" href="{url}"><div class="meta">{meta}</div>'
        "<h3>{title}</h3><p>{desc}</p></a>"
    ).format(
        url=html.escape(p["url"]),
        meta=meta,
        title=html.escape(p["title"]),
        desc=html.escape(p["desc"]),
    )


def on_page_context(context, page, config, nav):
    # A retired URL (front matter redirect_to) points its canonical at the target.
    target = page.meta.get("redirect_to")
    if target:
        page.canonical_url = config["site_url"].rstrip("/") + target
    return context


def on_post_build(config):
    path = os.path.join(config["site_dir"], "index.html")
    if not os.path.exists(path):
        return
    posts = sorted(
        _posts.values(),
        key=lambda p: (p["date"] or _dt.date.min, p["url"]),
        reverse=True,
    )
    with open(path, encoding="utf-8") as f:
        page = f.read()
    if "<!--KK_LATEST_POSTS-->" not in page:
        log.warning("post_extras: homepage marker <!--KK_LATEST_POSTS--> not found")
    page = page.replace(
        "<!--KK_LATEST_POSTS-->", "\n".join(_card(p) for p in posts[:LATEST_COUNT])
    )
    page = page.replace("<!--KK_POST_COUNT-->", str(len(posts)))
    with open(path, "w", encoding="utf-8") as f:
        f.write(page)
