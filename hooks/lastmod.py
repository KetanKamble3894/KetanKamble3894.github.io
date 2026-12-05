"""
Real <lastmod> dates for the sitemap.

MkDocs sets every page's ``update_date`` to the build date, so the sitemap told
search engines that all pages changed on every deploy. This hook replaces it:

- Blog posts use their front matter (``date.updated``, else ``date.created``),
  the same date readers see under the H1. The same dates are handed to the RSS
  plugin as ``rss_created`` / ``rss_updated``.
- The homepage and the blog index use the newest post's created date, or
  their own last commit (including the homepage template) if that's later.
- Every other page uses the date of the last commit that touched its source
  file, or a file it pulls in with ``--8<--`` (a script page's script).
- If git history isn't available (a shallow clone or no git), the hook logs a
  warning, which fails ``mkdocs build --strict`` in CI on purpose, so a missing
  ``fetch-depth: 0`` in the deploy workflow can't quietly publish wrong dates.
  In a non-strict local build those pages just get no <lastmod>.
"""
import datetime as _dt
import logging
import os
import re
import subprocess

import yaml

log = logging.getLogger("mkdocs.hooks.lastmod")

_git = {}          # repo-relative path -> "YYYY-MM-DD" of its last commit
_newest_post = None
_root = "."
_SNIPPET = re.compile(r'--8<--\s+"([^"]+)"')


def _as_date(value):
    if isinstance(value, _dt.datetime):
        return value.date()
    if isinstance(value, _dt.date):
        return value
    if isinstance(value, str):
        try:
            return _dt.date.fromisoformat(value[:10])
        except ValueError:
            return None
    return None


def _post_date(meta):
    d = meta.get("date")
    if isinstance(d, dict):
        return _as_date(d.get("updated")) or _as_date(d.get("created"))
    return _as_date(d)


def on_config(config):
    global _newest_post, _root
    _git.clear()
    _newest_post = None
    root = _root = os.path.dirname(os.path.abspath(config["config_file_path"]))
    try:
        shallow = subprocess.run(
            ["git", "rev-parse", "--is-shallow-repository"],
            cwd=root, capture_output=True, text=True, check=True,
        ).stdout.strip()
        if shallow == "true":
            log.warning("lastmod: shallow clone, non-post pages get no <lastmod>")
            return config
        out = subprocess.run(
            ["git", "-c", "core.quotepath=off", "log", "--format=@%cs", "--name-only", "--no-renames"],
            cwd=root, capture_output=True, text=True, check=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError) as err:
        log.warning("lastmod: git history unavailable (%s)", err)
        return config
    current = None
    for line in out.splitlines():
        if line.startswith("@"):
            current = line[1:]
        elif line.strip():
            _git[line] = max(_git.get(line) or "", current or "")
    return config


def on_files(files, config):
    """Read every post's front matter up front, so the homepage and blog index
    know the newest post date whatever order pages render in."""
    global _newest_post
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
        # The homepage and blog index list posts by creation date, so a new
        # post (not an edit to an old one) is what changes them.
        d = meta.get("date")
        d = _as_date(d.get("created")) if isinstance(d, dict) else _as_date(d)
        if d and (_newest_post is None or d > _newest_post):
            _newest_post = d
    return files


def _git_date(config, abs_path):
    rel = os.path.relpath(abs_path, _root).replace(os.sep, "/")
    return _as_date(_git.get(rel))


def on_page_markdown(markdown, page, config, files):
    src = page.file.src_uri
    if src.startswith("blog/posts/"):
        lastmod = _post_date(page.meta)
        # Dates for the RSS plugin (date_from_meta: rss_created / rss_updated),
        # so feed items carry the post's own dates whether its front matter
        # uses "date: X" or "date: {created, updated}". No git fallback needed.
        d = page.meta.get("date")
        created = _as_date(d.get("created")) if isinstance(d, dict) else _as_date(d)
        if created:
            page.meta["rss_created"] = created
            page.meta["rss_updated"] = lastmod or created
    else:
        dates = [_git_date(config, page.file.abs_src_path)]
        for inc in _SNIPPET.findall(markdown):
            dates.append(_git_date(config, os.path.join(config["docs_dir"], inc)))
        if src in ("index.md", "blog/index.md"):
            dates.append(_newest_post)
        # A page drawn by a custom template (the homepage) changes when the
        # template does.
        tpl = page.meta.get("template")
        if tpl and config.theme.custom_dir:
            dates.append(_git_date(config, os.path.join(config.theme.custom_dir, tpl)))
        dates = [d for d in dates if d]
        lastmod = max(dates) if dates else None
    # MkDocs renders sitemap.xml after reading every page's markdown but before
    # the page templates, so update_date has to be set here. The sitemap
    # template prints <lastmod> only when it's set.
    page.update_date = lastmod.isoformat() if lastmod else ""
    return markdown
