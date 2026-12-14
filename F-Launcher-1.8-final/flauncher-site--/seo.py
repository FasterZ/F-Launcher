"""
SEO layer: canonical URLs, Open Graph, Twitter cards and JSON-LD structured data.

The base address comes from `site.url` in the content document, so it can be changed
in the dashboard (Site & header → Canonical site URL). Everything here is derived from
the same content the pages render, which keeps titles, descriptions and structured
data in sync instead of drifting apart.
"""
import json
import re


DEFAULT_URL = "https://www.flauncher.site"
DEFAULT_OG = "/static/img/og-home.png"


def esc(v):
    from html import escape
    return escape("" if v is None else str(v), quote=True)


def base_url(c):
    return (c.get("site", {}).get("url") or DEFAULT_URL).rstrip("/")


def _version(c):
    for e in c.get("changelog", {}).get("entries", []):
        v = str(e.get("version", "")).strip()
        if v:
            return v[1:] if v.lower().startswith("v") else v
    return ""


def _first_release(c):
    dates = sorted(p.get("date", "") for p in c.get("news", {}).get("items", []) if p.get("date"))
    return dates[0] if dates else ""


def absolute(c, path):
    if not path:
        return base_url(c) + "/"
    if path.startswith("http://") or path.startswith("https://"):
        return path
    return base_url(c) + "/" + path.lstrip("/")


def _clean(text, limit=160):
    """Collapse whitespace and trim on a word boundary for descriptions."""
    t = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(t) <= limit:
        return t
    cut = t[:limit].rsplit(" ", 1)[0].rstrip(",.;:")
    return cut + "…"


def og_image(c, image=None):
    return absolute(c, image or c.get("site", {}).get("ogImage") or DEFAULT_OG)


# --------------------------------------------------------------------- tags
def meta(c, path="/", title=None, description=None, kind="website", image=None,
         published=None, modified=None, noindex=False):
    s = c["site"]
    name = s.get("name", "F Launcher")
    title = title or s.get("title") or name
    desc = _clean(description or s.get("description", ""))
    url = absolute(c, path)
    img = og_image(c, image)
    keywords = s.get("keywords", "")

    robots = ("noindex, nofollow" if noindex else
              "index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1")

    tags = [
        f'<meta name="description" content="{esc(desc)}">',
        f'<meta name="robots" content="{esc(robots)}">',
        f'<meta name="googlebot" content="{esc(robots)}">',
        f'<link rel="canonical" href="{esc(url)}">',
        '<link rel="alternate" hreflang="en" href="%s">' % esc(url),
        '<link rel="alternate" hreflang="x-default" href="%s">' % esc(url),
        '<meta name="theme-color" content="#0a0a0a" media="(prefers-color-scheme: dark)">',
        '<meta name="theme-color" content="#ffffff" media="(prefers-color-scheme: light)">',
        f'<meta name="application-name" content="{esc(name)}">',
        f'<meta name="apple-mobile-web-app-title" content="{esc(name)}">',
        '<meta name="color-scheme" content="dark light">',
    ]
    if keywords:
        tags.append(f'<meta name="keywords" content="{esc(keywords)}">')
    if s.get("verification"):
        tags.append(f'<meta name="google-site-verification" content="{esc(s["verification"])}">')

    # Open Graph
    tags += [
        f'<meta property="og:type" content="{esc("article" if kind == "article" else "website")}">',
        f'<meta property="og:site_name" content="{esc(name)}">',
        '<meta property="og:locale" content="en_US">',
        f'<meta property="og:title" content="{esc(title)}">',
        f'<meta property="og:description" content="{esc(desc)}">',
        f'<meta property="og:url" content="{esc(url)}">',
        f'<meta property="og:image" content="{esc(img)}">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        f'<meta property="og:image:alt" content="{esc(title)}">',
    ]
    if published:
        tags.append(f'<meta property="article:published_time" content="{esc(published)}">')
    if modified:
        tags.append(f'<meta property="article:modified_time" content="{esc(modified)}">')
        tags.append(f'<meta property="og:updated_time" content="{esc(modified)}">')
    if kind == "article":
        tags.append(f'<meta property="article:publisher" content="{esc(base_url(c))}">')

    # Twitter / X
    tags += [
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:title" content="{esc(title)}">',
        f'<meta name="twitter:description" content="{esc(desc)}">',
        f'<meta name="twitter:image" content="{esc(img)}">',
        f'<meta name="twitter:image:alt" content="{esc(title)}">',
        f'<meta name="twitter:site" content="{esc(s.get("twitter", "@flauncher"))}">',
    ]
    return "\n".join(tags)


# ------------------------------------------------------------------- JSON-LD
def _org(c):
    s = c["site"]
    mail = (c.get("pages", {}).get("support", {}) or {}).get("email", "support@flauncher.site")
    same = [x.get("href") for x in c.get("footer", {}).get("socials", [])
            if str(x.get("href", "")).startswith("http")]
    d = {
        "@type": "Organization",
        "@id": base_url(c) + "/#organization",
        "name": s.get("name", "F Launcher"),
        "url": base_url(c) + "/",
        "logo": {"@type": "ImageObject", "url": og_image(c)},
        "email": mail,
        "contactPoint": [{
            "@type": "ContactPoint",
            "contactType": "customer support",
            "email": mail,
            "availableLanguage": ["English"],
        }],
    }
    if same:
        d["sameAs"] = same
    return d


def _website(c):
    s = c["site"]
    return {
        "@type": "WebSite",
        "@id": base_url(c) + "/#website",
        "url": base_url(c) + "/",
        "name": s.get("name", "F Launcher"),
        "description": _clean(s.get("description", ""), 300),
        "inLanguage": "en",
        "publisher": {"@id": base_url(c) + "/#organization"},
    }


def _app(c):
    s = c["site"]
    dl = absolute(c, "/download")
    return {
        "@type": "SoftwareApplication",
        "@id": base_url(c) + "/#app",
        "name": s.get("name", "F Launcher"),
        "applicationCategory": "GameApplication",
        "applicationSubCategory": "Minecraft launcher",
        "operatingSystem": "Windows 10, Windows 11, Linux",
        "url": base_url(c) + "/",
        "downloadUrl": dl,
        "softwareVersion": _version(c),
        "softwareRequirements": "Java 17 or newer",
        "datePublished": _first_release(c),
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD",
                   "availability": "https://schema.org/InStock", "url": dl},
        "publisher": {"@id": base_url(c) + "/#organization"},
        "isAccessibleForFree": True,
        "inLanguage": "en",
        "screenshot": og_image(c),
    }


def _faq(c):
    items = [i for i in c.get("faq", {}).get("items", []) if i.get("q") and i.get("a")]
    if not items:
        return None
    return {
        "@type": "FAQPage",
        "@id": base_url(c) + "/#faq",
        "mainEntity": [{
            "@type": "Question",
            "name": re.sub(r"\s+", " ", i["q"]).strip(),
            "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"\s+", " ", i["a"]).strip()},
        } for i in items],
    }


def _breadcrumbs(c, trail):
    return {
        "@type": "BreadcrumbList",
        "@id": absolute(c, trail[-1][1]) + "#breadcrumb",
        "itemListElement": [{
            "@type": "ListItem",
            "position": n,
            "name": label,
            "item": absolute(c, href),
        } for n, (label, href) in enumerate(trail, start=1)],
    }


def _article(c, post, path):
    s = c["site"]
    date = post.get("date", "")
    return {
        "@type": "BlogPosting",
        "@id": absolute(c, path) + "#article",
        "headline": _clean(post.get("title", ""), 110),
        "description": _clean(post.get("excerpt", ""), 200),
        "image": [og_image(c, post.get("cover"))],
        "datePublished": date,
        "dateModified": post.get("updated") or date,
        "inLanguage": "en",
        "articleSection": post.get("category", "News"),
        "author": {"@type": "Organization", "name": s.get("name", "F Launcher"),
                   "url": base_url(c) + "/"},
        "publisher": {"@id": base_url(c) + "/#organization"},
        "mainEntityOfPage": {"@type": "WebPage", "@id": absolute(c, path)},
        "isAccessibleForFree": True,
    }


def _webpage(c, path, title, description):
    return {
        "@type": "WebPage",
        "@id": absolute(c, path) + "#webpage",
        "url": absolute(c, path),
        "name": title,
        "description": _clean(description, 300),
        "isPartOf": {"@id": base_url(c) + "/#website"},
        "inLanguage": "en",
    }


def jsonld(c, path="/", title=None, description=None, kind="website", post=None, trail=None):
    """Return one <script type="application/ld+json"> block with an @graph."""
    s = c["site"]
    title = title or s.get("title") or s.get("name", "")
    graph = [_org(c), _website(c)]

    if path == "/":
        graph.append(_app(c))
        faq = _faq(c)
        if faq:
            graph.append(faq)
    elif kind == "article" and post:
        graph.append(_article(c, post, path))
        graph.append(_webpage(c, path, title, description))
        graph.append(_breadcrumbs(c, [("Home", "/"), ("News", "/news"),
                                      (post.get("title", ""), path)]))
    else:
        graph.append(_webpage(c, path, title, description))
        label = {"download": "Download", "news": "News"}.get(path.strip("/"), title)
        graph.append(_breadcrumbs(c, [("Home", "/"), (label, path)]))

    payload = {"@context": "https://schema.org", "@graph": graph}
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    return f'<script type="application/ld+json">{body}</script>'


# ------------------------------------------------------------ robots / sitemap
def robots_txt(c):
    return "\n".join([
        "User-agent: *",
        "Allow: /",
        "Disallow: /fasterz",
        "Disallow: /fasterz/",
        "Disallow: /api/",
        "Disallow: /uploads/tmp/",
        "",
        f"Sitemap: {base_url(c)}/sitemap.xml",
        "",
    ])


def sitemap_xml(c, pages):
    """`pages` is a list of (path, lastmod, changefreq, priority)."""
    rows = []
    for path, lastmod, freq, prio in pages:
        rows.append(
            "<url>"
            f"<loc>{esc(absolute(c, path))}</loc>"
            f"<lastmod>{esc(lastmod)}</lastmod>"
            f"<changefreq>{esc(freq)}</changefreq>"
            f"<priority>{esc(prio)}</priority>"
            "</url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            + "".join(rows) + "</urlset>\n")


def _rfc822(date_str):
    import datetime
    for fmt in ("%Y-%m-%d", "%d %B %Y", "%b %d, %Y"):
        try:
            d = datetime.datetime.strptime(str(date_str).strip(), fmt)
            return d.strftime("%a, %d %b %Y 00:00:00 +0000")
        except ValueError:
            continue
    return ""


def rss_xml(c):
    """RSS 2.0 feed of published news posts — helps search engines find new releases."""
    s = c["site"]
    posts = sorted(
        [p for p in c.get("news", {}).get("items", []) if p.get("published", True)],
        key=lambda p: str(p.get("date", "")), reverse=True)
    items = []
    for post in posts[:20]:
        link = absolute(c, "/news/" + str(post.get("slug", "")))
        items.append(
            "<item>"
            f"<title>{esc(post.get('title', ''))}</title>"
            f"<link>{esc(link)}</link>"
            f'<guid isPermaLink="true">{esc(link)}</guid>'
            f"<pubDate>{esc(_rfc822(post.get('date', '')))}</pubDate>"
            f"<category>{esc(post.get('category', 'News'))}</category>"
            f"<description>{esc(_clean(post.get('excerpt', ''), 400))}</description>"
            "</item>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
            f"<title>{esc(s.get('name', 'F Launcher'))} — News</title>"
            f"<link>{esc(base_url(c) + '/news')}</link>"
            f"<description>{esc(_clean(s.get('description', ''), 300))}</description>"
            "<language>en</language>"
            f"<lastBuildDate>{esc(_rfc822(posts[0].get('date', '')) if posts else '')}</lastBuildDate>"
            f'<atom:link href="{esc(base_url(c) + "/rss.xml")}" rel="self" type="application/rss+xml"/>'
            + "".join(items) + "</channel></rss>\n")
