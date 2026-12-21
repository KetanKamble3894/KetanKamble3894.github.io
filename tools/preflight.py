#!/usr/bin/env python3
"""
preflight.py — the automated pre-publish gate for ketankamble.com.

Run after `mkdocs build`, before pushing. Catches the silent misses that only
a human eyeball used to catch (blank cover cards, broken cross-post links,
dead social images, layout-shifting banner sizes, invalid structured data).
Exit code is non-zero on any FAIL — wire into a git pre-push hook or CI.

    python3 -m mkdocs build
    python3 tools/preflight.py

NOTE: this covers everything cheaply checkable from files. Two classes still
need a human/browser pass and are intentionally OUT of scope: rendered visual
regressions ("too big at 100%") and how an animated hook *looks* frozen on a
phone. Do those with the Chrome pass on the live pages after deploy.
"""
import datetime, json, pathlib, re, struct, sys
from urllib.parse import urldefrag, urlsplit

ROOT  = pathlib.Path(__file__).resolve().parent.parent
POSTS = ROOT / "docs" / "blog" / "posts"
SITE  = ROOT / "site"
HOOKS = ROOT / "docs" / "assets" / "hooks"

FAILS, WARNS = [], []
def fail(who, msg): FAILS.append(f"[FAIL] {who}: {msg}")
def warn(who, msg): WARNS.append(f"[WARN] {who}: {msg}")
WATCH = []   # preview posts to recheck at GA (front matter `ga_watch:`); listed, never a failure

PLACEHOLDERS = re.compile(r'\bTODO\b|\bFIXME\b|lorem ipsum|coming soon|xxx placeholder|eraser\.io|prettier diagram|paste this into eraser', re.I)

def image_size(path: pathlib.Path):
    """Return (w,h) for png/webp without external deps, else None."""
    try:
        b = path.read_bytes()
    except OSError:
        return None
    if b[:8] == b'\x89PNG\r\n\x1a\n' and b[12:16] == b'IHDR':
        return struct.unpack(">II", b[16:24])
    if b[:4] == b'RIFF' and b[8:12] == b'WEBP':
        fmt = b[12:16]
        if fmt == b'VP8 ':
            return (struct.unpack("<H", b[26:28])[0] & 0x3fff,
                    struct.unpack("<H", b[28:30])[0] & 0x3fff)
        if fmt == b'VP8L':
            n = struct.unpack("<I", b[21:25])[0]
            return ((n & 0x3fff) + 1, ((n >> 14) & 0x3fff) + 1)
        if fmt == b'VP8X':
            w = b[24] | (b[25] << 8) | (b[26] << 16)
            h = b[27] | (b[28] << 8) | (b[29] << 16)
            return (w + 1, h + 1)
    return None

# ---- 1. Per-post source checks ----------------------------------------------
def frontmatter(text):
    m = re.match(r'^---\n(.*?)\n---\n', text, re.S)
    return m.group(1) if m else ""

for md in sorted(POSTS.glob("*.md")):
    name = md.name
    t = md.read_text(encoding="utf-8")
    fm = frontmatter(t)

    dm = re.search(r'^\s*description:\s*(.+)$', fm, re.M)
    if not dm or not dm.group(1).strip():
        fail(name, "no frontmatter `description:` (SEO / OG)")
    elif len(dm.group(1).strip().strip('"\'')) > 200:
        warn(name, f"description is {len(dm.group(1).strip())} chars (search snippets truncate ~160)")

    if not re.search(r'^\s*date:\s*\S', fm, re.M):
        fail(name, "no frontmatter `date:`")
    dfut = re.search(r'^\s*date:\s*(\d{4})-(\d{2})-(\d{2})', fm, re.M)
    if dfut:
        _pd = datetime.date(int(dfut.group(1)), int(dfut.group(2)), int(dfut.group(3)))
        if _pd > datetime.date.today():
            warn(name, f"date {_pd.isoformat()} is in the FUTURE — it publishes now but shows a future date (MkDocs doesn't hide future posts)")
    # categories: block list OR inline flow list, with at least one item
    has_cat = re.search(r'^\s*categories:\s*\n\s*-\s*\S', fm, re.M) or re.search(r'^\s*categories:\s*\[[^\]]*\S[^\]]*\]', fm, re.M)
    if not has_cat:
        fail(name, "no `categories:` with at least one entry")
    if "<!-- more -->" not in t:
        fail(name, "no `<!-- more -->` excerpt marker")
    else:
        # Everything above <!-- more --> becomes the blog-index card (set 21 Dec 2026, after
        # the eSIM post's card showed a GET URL chip and an XML code block). Keep the excerpt
        # to plain prose: no code blocks, tables or images other than the cover.
        _fm_end = re.match(r'^---\n.*?\n---\n', t, re.S)
        exc = t[_fm_end.end() if _fm_end else 0:].split("<!-- more -->", 1)[0]
        exc_body = re.sub(r'!\[[^\]]*\]\([^)]+\)\{[^}]*\.post-cover[^}]*\}', '', exc)
        if re.search(r'^\s*(```|~~~)', exc_body, re.M):
            fail(name, "code block above `<!-- more -->`; it shows in the blog-index card (move it below the marker)")
        if re.search(r'^\s*\|.*\|\s*$', exc_body, re.M):
            fail(name, "table above `<!-- more -->`; it shows in the blog-index card")
        if re.search(r'!\[[^\]]*\]\(', exc_body) or re.search(r'<img\b', exc_body):
            fail(name, "image other than the cover above `<!-- more -->`; it shows in the blog-index card")
        paras = [x for x in re.split(r'\n\s*\n', exc_body) if x.strip() and not x.strip().startswith(('#', '<'))]
        if len(paras) > 2:
            warn(name, f"blog-index card has {len(paras)} paragraphs above `<!-- more -->`; 1-2 keeps the card short")
        first = next((ln for ln in exc_body.splitlines() if ln.strip() and not ln.startswith('#')), "")
        if first.lstrip().startswith('`'):
            warn(name, "blog-index card text starts with inline code; start the opener with a sentence")
    # A post about a preview names the Microsoft entry to recheck in `ga_watch:`. When that
    # feature goes GA, update this post in place (same URL) instead of writing a new one.
    gw = re.search(r'^\s*ga_watch:\s*(.+)$', fm, re.M)
    if gw:
        WATCH.append(f"[WATCH] {name}: {gw.group(1).strip().strip(chr(34))}")

    # cover: markdown image w/ .post-cover, OR <img class="...post-cover...">
    covers = re.findall(r'!\[[^\]]*\]\(([^)]+)\)\{[^}]*\.post-cover[^}]*\}', t)
    html_covers = re.findall(r'<img[^>]*class="[^"]*post-cover[^"]*"[^>]*src="([^"]+)"', t)
    covers += html_covers
    if not covers:
        fail(name, "no `.post-cover` image — blog-index card will be blank")
    for c in covers:
        target = (md.parent / c).resolve()
        if not target.exists():
            fail(name, f"cover image missing on disk: {c}")
            continue
        # declared vs actual dimensions (layout-shift guard)
        block = re.search(re.escape(c) + r'\)\{([^}]*)\}', t)
        decl = block.group(1) if block else ""
        dw = re.search(r'width="(\d+)"', decl); dh = re.search(r'height="(\d+)"', decl)
        actual = image_size(target)
        if actual and dw and dh:
            if (int(dw.group(1)), int(dh.group(1))) != actual:
                fail(name, f"cover declares {dw.group(1)}x{dh.group(1)} but file is {actual[0]}x{actual[1]} (layout shift)")

    if "hook-embed" not in t:
        warn(name, "no animated hook embed (ok if intentional)")
    if PLACEHOLDERS.search(t):
        fail(name, f"placeholder text present: {PLACEHOLDERS.search(t).group(0)!r}")

# ---- 2. Hook fallbacks (cheap guard for the mobile frozen-frame class) -------
for hk in HOOKS.glob("*.html"):
    h = hk.read_text(encoding="utf-8", errors="ignore")
    if "prefers-reduced-motion" not in h:
        warn(f"hooks/{hk.name}", "no prefers-reduced-motion fallback")
    if "/*rest-state*/" not in h and "opacity:0}" not in h:
        warn(f"hooks/{hk.name}", "no base rest-state (may garble when frozen)")

# ---- 3. Built-site checks (links, images, OG images, JSON-LD) ---------------
if not SITE.exists():
    fail("site/", "not built — run `python3 -m mkdocs build` first")
else:
    url_re = re.compile(r'(?:href|src)\s*=\s*["\']([^"\']+)["\']', re.I)
    meta_img_re = re.compile(r'<meta[^>]+(?:property|name)="(?:og:image|twitter:image)"[^>]+content="([^"]+)"', re.I)
    srcset_re = re.compile(r'srcset\s*=\s*["\']([^"\']+)["\']', re.I)

    def external(u):
        return u.startswith(("http://","https://","mailto:","tel:","data:","//","#")) or not u.strip()

    def resolve(base, u):
        u, _ = urldefrag(u)
        u = urlsplit(u).path  # drop ?query
        if not u: return None
        path = u if u.startswith("/") else base + u
        parts = []
        for seg in path.split("/"):
            if seg in ("", "."): continue
            if seg == "..":
                if parts: parts.pop()
            else: parts.append(seg)
        fsp = SITE / "/".join(parts)
        if fsp.is_dir(): fsp = fsp / "index.html"
        elif not fsp.suffix: fsp = SITE / "/".join(parts) / "index.html"
        return fsp

    for f in SITE.rglob("*.html"):
        base = "/" + str(f.relative_to(SITE).parent).replace("\\","/")
        if base != "/": base += "/"
        html = re.sub(r"<!--.*?-->", "", f.read_text(encoding="utf-8", errors="ignore"), flags=re.S)

        candidates = []
        candidates += [u for u in url_re.findall(html) if not external(u)]
        # OG/twitter images are absolute site URLs; keep only same-site path
        for u in meta_img_re.findall(html):
            p = urlsplit(u)
            if p.netloc in ("", "ketankamble.com"): candidates.append(p.path)
        for ss in srcset_re.findall(html):
            for part in ss.split(","):
                u = part.strip().split(" ")[0]
                if u and not external(u): candidates.append(u)

        for u in candidates:
            fsp = resolve(base, u)
            if fsp and not fsp.exists():
                fail(str(f.relative_to(SITE)), f"dead link/image: {u}")

    # title / meta-description length (SERP display — WARN, not a blocker)
    for f in SITE.rglob("index.html"):
        html = f.read_text(encoding="utf-8", errors="ignore")
        tm = re.search(r"<title>(.*?)</title>", html, re.S)
        dm = re.search(r'<meta name="description" content="([^"]*)"', html)
        rel = str(f.relative_to(SITE))
        if tm and len(tm.group(1).strip()) > 60:
            warn(rel, f"<title> is {len(tm.group(1).strip())} chars (>60 truncates in search)")
        if dm:
            dl = len(dm.group(1).strip())
            if dl > 160 or (0 < dl < 70):
                warn(rel, f"meta description is {dl} chars (aim 70-160)")

    # every real blog post: JSON-LD parses AND BlogPosting has required fields
    for f in (SITE / "blog").rglob("index.html"):
        s = str(f)
        if any(x in s for x in ("/category/", "/archive/", "/page/")): continue
        if len(f.relative_to(SITE).parts) < 3: continue
        html = f.read_text(encoding="utf-8", errors="ignore")
        blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
        posting = None
        for b in blocks:
            try:
                d = json.loads(b)
            except json.JSONDecodeError as e:
                fail(str(f.relative_to(SITE)), f"invalid JSON-LD: {e}")
                continue
            if isinstance(d, dict) and d.get("@type") == "BlogPosting":
                posting = d
        if posting is None:
            warn(str(f.relative_to(SITE)), "no BlogPosting JSON-LD")
        else:
            for req in ("headline", "datePublished", "author"):
                if not posting.get(req):
                    fail(str(f.relative_to(SITE)), f"BlogPosting missing `{req}`")

# ---- 3a. Front matter, plain ASCII and template wording (set 17 Dec 2026) ----
# Lessons from PR #59: two pages shipped with unquoted colons in front matter
# (raw metadata showed on the page), and long dashes survived in hook
# animations and SVG labels after the posts were cleaned.
import yaml as _yaml
NON_ASCII_PUNCT = re.compile('[\u2014\u2013\u2018\u2019\u201c\u201d\u2026]')
TEMPLATE_WORDS = re.compile(r'\b(flagship|capstone|moat|by construction|decoded in the open|in the open|first-hand|game-changer)\b|The short version|\(Illustrative\.\)', re.I)
DOUBLE_COLON_REF = re.compile(r'^\s*[-*] \*\*[^*]+\*\*: [^:\[\]]+: \[', re.M)

def _prose(text, kind):
    """Strip code, styles and scripts so only reader-facing text is checked."""
    if kind == "md":
        text = re.sub(r'```.*?```', '', text, flags=re.S)
        text = re.sub(r'`[^`\n]+`', '', text)
    text = re.sub(r'<style.*?</style>|<script(?![^>]*ld\+json).*?</script>', '', text, flags=re.S)
    return text

for f in sorted((ROOT / "docs").rglob("*.md")):
    t = f.read_text(encoding="utf-8")
    rel = str(f.relative_to(ROOT))
    if t.startswith("---\n"):
        end = t.find("\n---", 4)
        try:
            _yaml.safe_load(t[4:end])
        except Exception as e:
            fail(rel, f"front matter is not valid YAML (quote values that contain ': '): {str(e).splitlines()[0]}")
    prose = _prose(t, "md")
    m = NON_ASCII_PUNCT.search(prose)
    if m:
        fail(rel, f"long dash, curly quote or ellipsis outside code: {prose[max(0,m.start()-30):m.end()+30]!r}")
    if DOUBLE_COLON_REF.search(prose):
        warn(rel, "reference list item reads '**Label**: desc: [link]'; use '**Label** (desc): [link]'")
    tw = sorted(set(x.group(0).lower() for x in TEMPLATE_WORDS.finditer(prose)))
    if tw:
        warn(rel, f"template wording: {', '.join(tw)}")

for base, kind in ((ROOT / "docs" / "assets" / "hooks", "html"), (ROOT / "overrides", "html"),
                   (ROOT / "docs" / "assets", "svg")):
    pattern = "*.svg" if kind == "svg" else "*.html"
    for f in sorted(base.rglob(pattern)):
        prose = _prose(f.read_text(encoding="utf-8", errors="ignore"), kind)
        m = NON_ASCII_PUNCT.search(prose)
        if m:
            fail(str(f.relative_to(ROOT)), f"long dash, curly quote or ellipsis in visible text: {prose[max(0,m.start()-30):m.end()+30]!r}")

# ---- 3a2. Spelling (set 18 Dec 2026) -----------------------------------------
# Uses codespell when it is installed (pip install codespell). Every hit is a
# WARN to read by hand. Terms that are right on purpose go in SPELL_OK.
import shutil as _shutil, subprocess as _sp
SPELL_OK = "requestor,requestors,unparseable,foundin,rin"
if _shutil.which("codespell"):
    _r = _sp.run(["codespell", str(ROOT / "docs"), str(ROOT / "overrides"),
                  "--skip=*.ps1,*.svg,*.csv,*.png,*.webp,*.jpg,*.pbit,*.json,*.js",
                  "--ignore-regex=data:[a-z/+]+;base64,[A-Za-z0-9+/=]+|[A-Za-z0-9+/=]{30,}",
                  "-L", SPELL_OK, "-q", "3"], capture_output=True, text=True)
    for line in _r.stdout.splitlines():
        if line.strip():
            path, _, rest = line.partition(":")
            warn(str(pathlib.Path(path).resolve().relative_to(ROOT)) if path.startswith("/") else path, "spelling: " + rest.split(":", 1)[-1].strip())
else:
    warn("tools", "codespell not installed, spelling not checked (pip install codespell)")

# ---- 3b. Embedded provenance metadata in assets -------------------------------
# Some export and copy tools write a C2PA manifest into images and SVGs (a
# caBX chunk in PNG, a C2PA chunk in WebP, APP11 in JPEG, <metadata> in SVG).
# It names the tool that touched the file, so it must never ship.
C2PA_MARKERS = (b"jumdc2pa", b"c2pa:manifest", b"c2pa.assertions", b"caBX")
for base in (ROOT / "docs", ROOT / "overrides"):
    if not base.exists():
        continue
    for f in base.rglob("*"):
        if not f.is_file() or f.suffix.lower() == ".md":
            continue
        data = f.read_bytes()
        if any(m in data for m in C2PA_MARKERS):
            fail(str(f.relative_to(ROOT)), "embedded C2PA provenance metadata; strip it before publishing")

# ---- 4. Report --------------------------------------------------------------
print("=" * 64)
print(f"PREFLIGHT — {len(FAILS)} fail(s), {len(WARNS)} warning(s)")
print("=" * 64)
for line in FAILS: print(line)
for line in WARNS: print(line)
if WATCH:
    print(f"\nPreview posts to recheck for GA ({len(WATCH)}), update in place when they go GA:")
    for line in WATCH: print(line)
if not FAILS and not WARNS:
    print("All clear. Safe to push.")
print("\nReminder: run the Chrome pass on live pages for visual + mobile-frozen-hook checks (not automatable here).")
sys.exit(1 if FAILS else 0)
