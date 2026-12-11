"""
Server-side rendering for the public site.

Every function reads straight from the content document, so whatever an admin
saves in /admin shows up on the next page load.
"""
import os
from html import escape as _esc

import seo


def esc(v):
    return _esc("" if v is None else str(v), quote=True)


def safe(v):
    """Trusted HTML from the admin (inline <b>, <br>, word marks)."""
    return "" if v is None else str(v)


def icon(name, cls="", size=16):
    c = f' class="{cls}"' if cls else ""
    return (f'<svg{c} width="{size}" height="{size}" viewBox="0 0 24 24" aria-hidden="true">'
            f'<use href="#i-{esc(name)}"/></svg>')


def a_btn(cls, label, href, ic=None, target=None):
    t = f' target="{esc(target)}" rel="noopener"' if target else ""
    i = icon(ic) if ic else ""
    return f'<a class="{esc(cls)}" href="{esc(href)}"{t}>{i} {esc(label)}</a>'


# ----------------------------------------------------------------- shell
_HERE = os.path.dirname(os.path.abspath(__file__))


def _load_sprite():
    """The inline icon sprite.

    Read from next to this file first: a serverless function's working directory is not guaranteed, and a
    missing sprite used to be an exception at import time - every page 500s instead of one icon going blank.
    """
    for path in (os.path.join(_HERE, "static", "sprite.svg"), "static/sprite.svg"):
        try:
            with open(path, encoding="utf-8") as fh:
                return fh.read()
        except OSError:
            continue
    return ""


SPRITE = _load_sprite()


def head(c, page_title=None, description=None, path="/", kind="website", image=None,
         published=None, modified=None, noindex=False, post=None, trail=None):
    s = c["site"]
    title = page_title or s.get("title", s["name"])
    desc = description or s.get("description", "")
    seo_meta = seo.meta(c, path, title, desc, kind=kind, image=image, published=published,
                        modified=modified, noindex=noindex)
    seo_data = "" if noindex else seo.jsonld(c, path, title, desc, kind=kind, post=post, trail=trail)
    # Vercel Web Analytics: the project already serves /_vercel/insights/script.js, but nothing ever asked
    # for it, so every pageview went uncounted and the Vercel dashboard stayed on 0 visitors. Rendering the
    # tag here puts it on every page this module builds.
    analytics = ('<script defer src="/_vercel/insights/script.js"></script>' if not noindex else "")
    return f"""<!DOCTYPE html>
<html lang="en" data-theme="{esc(s.get('defaultTheme', 'dark'))}" style="--blue:{esc(s.get('accent', '#1f6bff'))}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
{seo_meta}
<link rel="preload" href="/static/fonts/figtree.woff2" as="font" type="font/woff2" crossorigin>
<link rel="icon" type="image/png" sizes="32x32" href="/static/img/logo-32.png">
<link rel="icon" type="image/png" sizes="512x512" href="/static/img/logo-512.png">
<link rel="apple-touch-icon" sizes="180x180" href="/static/img/logo-180.png">
<link rel="alternate" type="application/rss+xml" title="{esc(s.get('name', 'F Launcher'))} news" href="{esc(seo.absolute(c, '/rss.xml'))}">
<link rel="stylesheet" href="/static/css/site.css">
{analytics}

<style>:root{{--blue:{esc(s.get('accent', '#1f6bff'))}}}</style>
{seo_data}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
{SPRITE}
"""


# The store and F+ are part of the product, not optional content, so they are always in the navigation even when the
# content document predates them (the dashboard's nav editor can still add its own entries around these).
FIXED_NAV = [{"href": "/fplus", "label": "F+"}, {"href": "/store", "label": "Store"}]


def nav_items(c):
    s = c["site"]
    items = [dict(n) for n in s.get("nav", []) if isinstance(n, dict)]
    have = {str(n.get("href") or "") for n in items}
    for fixed in FIXED_NAV:
        if fixed["href"] not in have:
            # after "Download" if it is there, otherwise at the end: the two buying links sit together
            pos = next((i for i, n in enumerate(items) if str(n.get("href") or "").startswith("/download")), None)
            items.insert(pos + 1 if pos is not None else len(items), dict(fixed))
    return items


def header(c, active="", user=None):
    s = c["site"]
    out = []
    nav_list = nav_items(c)

    nav = "".join(
        f'<a href="{esc(n.get("href", "#"))}"{" class=\"active\"" if n.get("href") == active else ""}>{esc(n.get("label", ""))}</a>'
        for n in nav_list
    )
    cta = s.get("headerCta", {})
    right = ['<button class="nv-pill nv-icon" id="themeBtn" aria-label="Switch theme" title="Switch theme">'
             '<svg width="17" height="17" id="themeIcon" aria-hidden="true"><use href="#i-moon"/></svg></button>']
    if cta.get("enabled", True):
        right.append(f'<a class="nv-pill solid" href="{esc(cta.get("href", "#"))}">{icon("download")} {esc(cta.get("label", "Download"))}</a>')

    if user and isinstance(user, dict) and user.get("username"):
        right.append(
            f'<a class="nv-pill btn-hide-sm" href="/account" data-testid="nav-account-link">'
            f'{icon("user")} {esc(user.get("display_name") or user.get("username"))}</a>'
        )
        right.append(
            '<a class="nv-pill btn-hide-sm" href="/logout" data-testid="nav-logout-link">Log out</a>'
        )
    else:
        right.append(
            f'<a class="nv-pill btn-hide-sm" href="/login" data-testid="nav-login-link">{icon("user")} Sign in</a>'
        )

    right.append('<button class="nv-pill nv-icon burger" id="burger" aria-label="Open menu" aria-expanded="false">'
                 '<span><i></i><i></i></span></button>')

    mob = "".join(f'<a href="{esc(n.get("href", "#"))}">{esc(n.get("label", ""))}</a>' for n in nav_list + s.get("navExtra", []))
    mob_btns = (f'<a class="btn btn-solid" href="{esc(cta.get("href", "#"))}">{icon("download")} {esc(cta.get("label", "Download"))}</a>')
    if user and isinstance(user, dict) and user.get("username"):
        mob_btns += f'<a class="btn btn-ghost" href="/account">{icon("user")} {esc(user.get("username"))}</a>'
        mob_btns += '<a class="btn btn-ghost" href="/logout">Log out</a>'
    else:
        mob_btns += f'<a class="btn btn-ghost" href="/login">{icon("user")} Sign in</a>'
        mob_btns += '<a class="btn btn-ghost" href="/signup">Create account</a>'
    mob += f'<div class="m-actions">{mob_btns}</div>'

    out.append(f"""<header class="hdr" id="hdr">
  <div class="wrap hdr-in">
    <a class="brand" href="/" aria-label="{esc(s['name'])} home">
      <img class="brand-mark" src="/static/img/logo.png" width="30" height="30" alt="" decoding="async" fetchpriority="high" style="border-radius:8px">
      <span>{esc(s['name'])}</span>
    </a>
    <nav class="nav" aria-label="Primary">{nav}</nav>
    <div class="hdr-right">{''.join(right)}</div>
  </div>
  <div class="mobile-nav" id="mobileNav"><div class="wrap">{mob}</div></div>
</header>""")
    return "\n".join(out)


def footer(c):
    s, ft = c["site"], c["footer"]
    cols = ""
    for col in ft.get("columns", []):
        links = "".join(f'<a href="{esc(l.get("href", "#"))}">{esc(l.get("label", ""))}</a>' for l in col.get("links", []))
        cols += f'<div class="ftr-col"><h4>{esc(col.get("title", ""))}</h4>{links}</div>'
    socials = "".join(
        f'<a class="soc" href="{esc(x.get("href", "#"))}" aria-label="{esc(x.get("label", ""))}">{icon(x.get("icon", "discord"))}</a>'
        for x in ft.get("socials", []))
    bottom = "".join(f'<a href="{esc(l.get("href", "#"))}">{esc(l.get("label", ""))}</a>' for l in ft.get("bottomLinks", []))
    return f"""<footer class="ftr">
  <div class="wrap">
    <div class="ftr-grid">
      <div class="ftr-brand">
        <span class="eyebrow">{esc(ft.get('eyebrow', ''))}</span>
        <div class="ftr-word">{safe(ft.get('word', ''))}</div>
        <div class="ftr-social">{socials}</div>
      </div>
      {cols}
    </div>
    <div class="ftr-bottom">
      <div class="ftr-legal">© 2026 {esc(s['name'])}. All rights reserved.<br>{esc(ft.get('legal', ''))}</div>
      <div class="ftr-btm-right">
        {bottom}
        <button class="round-btn" id="themeBtn2" aria-label="Switch theme">{icon('sun')}</button>
        <a class="round-btn" href="#main" aria-label="Back to top">{icon('up')}</a>
      </div>
    </div>
  </div>
</footer>
<div class="toast" id="toast" role="status" aria-live="polite">Copied</div>
<script src="/static/js/site.js" defer></script>
</body>
</html>
"""


# ----------------------------------------------------------------- sections
def hero(c):
    h = c["hero"]
    title = "".join(f"<span>{esc(l)}</span>" for l in h.get("title", []))
    links = "".join(f'<a href="{esc(l.get("href", "#"))}">{esc(l.get("label", ""))}</a>' for l in h.get("footLinks", []))
    p = h.get("primary", {})
    return f"""<section class="hero">
  <div class="hero-lines" aria-hidden="true"><span></span><span></span><span></span><span></span></div>
  <div class="hero-glow" aria-hidden="true"></div>
  <div class="wrap hero-main">
    <div class="hero-copy">
      <h1 class="es-h1">{title}</h1>
      <p class="hero-lede">{esc(h.get('lede', ''))}</p>
      <div class="hero-cta"><a class="btn btn-blue" href="{esc(p.get('href', '/download'))}">{icon('download')} {esc(p.get('label', 'Download'))}</a></div>
    </div>
    <div class="hero-art"><div class="hero-art-inner">
      <img src="{esc(h.get('image', ''))}" alt="{esc(h.get('imageAlt', ''))}" width="900" height="900" fetchpriority="high" decoding="async">
    </div></div>
  </div>
  <div class="hero-foot"><div class="wrap hero-foot-in">
    <div class="hero-foot-links"><span>{safe(h.get('footLeft'))}</span>{links}</div>
    <div class="hero-foot-links"><span class="live"><i></i> {safe(h.get('footRight'))}</span></div>
  </div></div>
</section>"""


def loaders(c):
    d = c["loaders"]
    items = "".join(
        f'<span class="loader">{icon("loader-" + x.get("icon", "vanilla"))}{esc(x.get("name", ""))}</span>'
        for x in d.get("items", []))
    return f"""<section class="loaders"><div class="wrap">
  <p>{esc(d.get('label', ''))}</p>
  <div class="loader-row">{items}</div>
</div></section>"""


def app_mock(c, tab=None):
    d = c["features"]
    m = d.get("mock", {})
    mock = (tab or {}).get("mock", {})
    instances = "".join(
        f'<div class="app-inst"><div class="th"></div><div class="lb">{esc(i.get("name", ""))}<span>{esc(i.get("meta", ""))}</span></div></div>'
        for i in m.get("instances", []))
    quick = "".join(
        f'<div class="app-srv"><i></i><div><b>{esc(s.get("name", ""))}</b><small>{esc(s.get("meta", ""))}</small></div></div>'
        for s in m.get("quickJoin", []))
    rail_icons = ["cursor", "cube", "shirt", "chat", "server", "compass"]
    rails = "".join(
        f'<span class="r{" on" if i == 0 else ""}" data-rail="{esc(t.get("id", ""))}">{icon(ic)}</span>'
        for i, (ic, t) in enumerate(zip(rail_icons, d.get("tabs", []))))
    shot = esc(c.get("ingame", {}).get("image", ""))
    return f"""<div class="app" id="appMock" aria-hidden="true" style="--shot:url('{shot}')">
  <div class="app-bar">
    <span class="app-dots"><i></i><i></i><i></i></span>
    <div class="app-search"><span>{esc(m.get('search', 'Search anything…'))}</span><kbd>Ctrl K</kbd></div>
    <div class="app-bar-r">
      <span class="app-pill">{icon('logo')} {esc(m.get('instanceName', 'F Launcher'))}</span>
      <span class="app-sq">{icon('search')}</span>
    </div>
  </div>
  <div class="app-body">
    <div class="app-rail">{rails}<span class="sep"></span><span class="r">{icon('lock')}</span><span class="avatar"></span></div>
    <div class="app-main">
      <div class="app-banner">
        <div class="app-banner-in">
          <span class="app-tag" id="appTag">{esc(mock.get('tag', ''))}</span>
          <div class="app-banner-row">
            <div>
              <div class="app-big" id="appTitle">{esc(mock.get('title', ''))}</div>
              <div class="app-meta" id="appMeta">{esc(mock.get('meta', ''))}</div>
            </div>
            <span class="app-launch" id="appLaunch">{icon('cursor')} {esc(mock.get('action', 'LAUNCH'))}</span>
          </div>
        </div>
      </div>
      <div class="app-instances">{instances}</div>
      <div class="app-quick">
        <div class="app-quick-h"><span>{esc(m.get('quickJoinTitle', 'QUICK JOIN'))}</span><span>{len(m.get('quickJoin', []))} servers</span></div>
        <div class="app-quick-g">{quick}</div>
      </div>
    </div>
  </div>
</div>"""


def features(c):
    d = c["features"]
    tabs = d.get("tabs", [])
    tab_btns = "".join(
        f'<button class="tab" role="tab" aria-selected="{"true" if i == 0 else "false"}" data-tab="{esc(t.get("id", str(i)))}">'
        f'{icon(t.get("icon", "cursor"))}<b>{esc(t.get("label", ""))}</b><small>{esc(t.get("sub", ""))}</small></button>'
        for i, t in enumerate(tabs))
    first = tabs[0] if tabs else {}
    checks = "".join(f'<li>{icon("check")}<span>{esc(x)}</span></li>' for x in first.get("checks", []))
    chips = "".join(f'<span class="chip">{esc(x)}</span>' for x in first.get("chips", []))
    stats = "".join(
        f'<div class="stat"><b data-count="{esc(s.get("value", 0))}" data-suffix="{esc(s.get("suffix", ""))}">'
        f'{esc(s.get("value", 0))}{esc(s.get("suffix", ""))}</b><span>{esc(s.get("label", ""))}</span></div>'
        for s in d.get("stats", []))
    return f"""<section class="sec sec-line" id="features"><div class="wrap">
  <div class="sec-head reveal"><h2 class="h2">{esc(d.get('title', ''))}</h2><p class="sub">{esc(d.get('sub', ''))}</p></div>
  <div class="tabs reveal" role="tablist" aria-label="Launcher areas">{tab_btns}</div>
  <div class="showcase reveal">
    <div class="panel-copy" id="panelCopy" aria-live="polite">
      <h3 class="h3">{esc(first.get('h', ''))}</h3>
      <p>{esc(first.get('p', ''))}</p>
      <ul class="checks">{checks}</ul>
      <div class="panel-stats">{chips}</div>
    </div>
    {app_mock(c, first)}
  </div>
  <div class="stats reveal" style="margin-top:44px">{stats}</div>
</div></section>"""


def ingame(c):
    d = c["ingame"]
    chips = "".join(f'<span class="chip">{esc(x)}</span>' for x in d.get("chips", []))
    panel = d.get("mainPanel", {})
    rows = ""
    for it in panel.get("items", []):
        on = str(it.get("state", "")).upper() == "ON"
        rows += (f'<div class="hud-item"{" style=\"opacity:.55\"" if not on else ""}><i></i>{esc(it.get("name", ""))}'
                 f'<em{"" if on else " style=\"color:#8b8b95\""}>{esc(it.get("state", ""))}</em></div>')
    caps = d.get("captions", ["", ""])
    img = esc(d.get("image", ""))
    return f"""<section class="sec sec-line" id="ingame"><div class="wrap">
  <div class="ingame-top">
    <div class="reveal">
      <span class="eyebrow">{esc(d.get('eyebrow', ''))}</span>
      <h2 class="h3">{esc(d.get('title', ''))}</h2>
      <p class="sub">{esc(d.get('text', ''))}</p>
      <div class="chips">{chips}</div>
    </div>
    <div class="shot shot-a reveal">
      <img src="{img}" alt="{esc(d.get('title', ''))}" loading="lazy">
      <div class="shot-veil"></div>
      <div class="hud">
        <div class="hud-panel hud-mods">
          <div class="hud-panel-h"><span>{esc(panel.get('title', 'MODS'))}</span><span style="opacity:.6">{esc(panel.get('meta', ''))}</span></div>
          <div class="hud-grid">{rows}</div>
        </div>
        <div class="hud-widget" style="left:4%;bottom:10%">
          <div class="hud-cps">CPS <em>9</em> <em style="color:#9dbdff">7</em></div>
          <small>FPS 842 · PING 12ms</small>
        </div>
      </div>
    </div>
  </div>
  <div class="duo">
    <div class="reveal">
      <div class="shot shot-b">
        <img src="{img}" alt="{esc(caps[0] if len(caps) > 0 else '')}" loading="lazy" style="object-position:20% 40%">
        <div class="shot-veil"></div>
        <div class="hud">
          <div class="hud-widget" style="left:6%;top:14%"><small>KEYSTROKES</small>W A S D</div>
          <div class="hud-widget" style="right:7%;top:20%;text-align:right"><small>COORDS</small>128 74 -306</div>
          <div class="hud-widget" style="left:34%;bottom:14%"><small>ARMOUR</small><div class="hud-cps"><em style="color:#9dbdff">▮▮▮▮</em></div></div>
        </div>
      </div>
      <p class="cap">{esc(caps[0] if len(caps) > 0 else '')}</p>
    </div>
    <div class="reveal">
      <div class="shot shot-b">
        <img src="{img}" alt="{esc(caps[1] if len(caps) > 1 else '')}" loading="lazy" style="object-position:70% 60%">
        <div class="shot-veil"></div>
        <div class="hud">
          <div class="hud-panel hud-settings">
            <div class="hud-panel-h"><span>SETTINGS</span><span style="opacity:.6">Live</span></div>
            <div class="hud-keys">
              <div class="hud-key"><span>Keystrokes</span><b>ON</b></div>
              <div class="hud-key"><span>Coordinates</span><b>ON</b></div>
              <div class="hud-key"><span>Potion timers</span><b>OFF</b></div>
              <div class="hud-key"><span>Zoom key</span><b>C</b></div>
            </div>
          </div>
        </div>
      </div>
      <p class="cap">{esc(caps[1] if len(caps) > 1 else '')}</p>
    </div>
  </div>
</div></section>"""


def rust(c):
    d = c["rust"]
    cards = "".join(f'<div class="mini-card"><h4>{esc(x.get("title", ""))}</h4><p>{esc(x.get("text", ""))}</p></div>'
                    for x in d.get("cards", []))
    p, s = d.get("primary", {}), d.get("secondary", {})
    return f"""<section class="sec sec-line" id="rust"><div class="wrap duo-feature">
  <div class="reveal">
    <span class="badge"><i>{esc(d.get('badgeNew', 'New'))}</i> {esc(d.get('badge', ''))}</span>
    <h2 class="h3" style="margin-top:16px">{safe(d.get('title', ''))}</h2>
    <p class="sub" style="margin-top:16px;max-width:470px">{esc(d.get('text', ''))}</p>
    <div class="partner-actions" style="margin-top:24px">
      <a class="btn btn-solid" href="{esc(p.get('href', '#'))}">{esc(p.get('label', ''))} {icon('ar')}</a>
      <a class="btn btn-ghost" href="{esc(s.get('href', '#'))}">{esc(s.get('label', ''))}</a>
    </div>
    <p class="fine">{esc(d.get('fine', ''))}</p>
  </div>
  <div class="stack-cards reveal">{cards}</div>
</div></section>"""


def smallthings(c):
    d = c["smallthings"]
    items = "".join(
        f'<div class="grid-card"><div class="ico">{icon(x.get("icon", "bolt"))}</div>'
        f'<h3>{esc(x.get("title", ""))}</h3><p>{esc(x.get("text", ""))}</p></div>'
        for x in d.get("items", []))
    return f"""<section class="sec sec-line"><div class="wrap">
  <h2 class="h2 reveal">{esc(d.get('title', ''))}</h2>
  <div class="grid-cards reveal">{items}</div>
</div></section>"""


def servers(c):
    d = c["servers"]
    items = ""
    for s in d.get("items", []):
        tags = "".join(f"<span>{esc(t)}</span>" for t in s.get("tags", []))
        items += f"""<article class="srv reveal">
  <div class="srv-top">
    <div class="srv-av" style="background:linear-gradient(145deg,{esc(s.get('color', '#333'))},rgba(0,0,0,.55))">{esc(s.get('initials', ''))}</div>
    <div><div class="srv-name">{esc(s.get('name', ''))}</div>
      <div class="srv-meta"><i></i> {esc(s.get('playing', '0'))} playing · {esc(s.get('version', ''))}</div></div>
  </div>
  <p class="srv-desc">{esc(s.get('desc', ''))}</p>
  <div class="srv-tags">{tags}</div>
  <button class="srv-ip" data-ip="{esc(s.get('ip', ''))}" aria-label="Copy {esc(s.get('ip', ''))}">
    <span>{esc(s.get('ip', ''))}</span>{icon('copy')}</button>
</article>"""
    return f"""<section class="sec sec-line" id="servers"><div class="wrap">
  <div class="reveal"><span class="eyebrow">{esc(d.get('eyebrow', ''))}</span>
    <h2 class="h2" style="margin-top:14px">{esc(d.get('title', ''))}</h2></div>
  <div class="srv-grid">{items}</div>
</div></section>"""


def _approved_partner_cards(c):
    """Approved partners come from the database, never from the content document.

    A listing exists only because an admin approved it, and the contact line exists only because that admin
    ticked "show contact" on the row - so this renders exactly what partners_public() returned, nothing else.
    """
    out = []
    for r in (c.get("partnersPublic") or []):
        if not isinstance(r, dict):
            continue
        bits = []
        if r.get("region"):
            bits.append('<span>%s</span>' % esc(r["region"]))
        if r.get("website"):
            bits.append('<a class="link-blue" href="%s" rel="noopener nofollow" target="_blank">Website</a>' % esc(r["website"]))
        if r.get("contact"):
            bits.append('<span class="pill pill--ok">%s</span>' % esc(r["contact"]))
        out.append("""<article class="partner-card" data-testid="partner-listing">
  <div class="partner-head">
    <div class="partner-logo">%s</div>
    <div><small>Approved partner</small><b>%s</b></div>
  </div>
  <p style="margin-top:12px">%s</p>
  <div class="srv-tags" style="margin-top:14px">%s</div>
</article>""" % (icon("server"), esc(r.get("server_name", "")), esc(r.get("blurb", "")), "".join(bits)))
    return "".join(out)


def partners(c):
    d = c["partners"]
    card = d.get("card", {})
    chips = "".join(f"<span>{esc(x)}</span>" for x in card.get("chips", []))
    p, s = card.get("primary", {}), card.get("secondary", {})
    listed = _approved_partner_cards(c)
    listed_html = ('<div class="srv-grid" style="margin-top:22px">%s</div>' % listed) if listed else (
        '<p class="sub" style="margin-top:18px">No servers are listed yet. Approved partners show up here, '
        'contact details included.</p>')
    return f"""<section class="sec sec-line" id="partners"><div class="wrap">
  <div class="split reveal">
    <div><span class="eyebrow">{esc(d.get('eyebrow', ''))}</span>
      <h2 class="h2" style="margin-top:14px">{esc(d.get('title', ''))}</h2></div>
    <a class="link-blue" href="{esc(d.get('linkHref', '#'))}">{esc(d.get('linkLabel', ''))} {icon('ar')}</a>
  </div>
  <div class="partner-card reveal">
    <div class="partner-head">
      <div class="partner-logo">{icon('server')}</div>
      <div><small>{esc(card.get('kicker', ''))}</small><b>{esc(card.get('name', ''))}</b></div>
    </div>
    <h3>{esc(card.get('title', ''))}</h3>
    <p>{esc(card.get('text', ''))}</p>
    <div class="srv-tags" style="margin-top:16px">{chips}</div>
    <div class="partner-rack" aria-hidden="true"><span></span><span></span><span></span></div>
    <div class="partner-actions">
      <a class="btn btn-solid" href="{esc(p.get('href', '/partnership'))}">{esc(p.get('label', 'Apply for Partnership'))} {icon('aur')}</a>
      <a class="btn btn-ghost" href="{esc(s.get('href', '/partnership'))}">{esc(s.get('label', 'How it works'))}</a>
    </div>
  </div>
  {listed_html}
</div></section>"""


def news_published(c):
    return [n for n in c["news"].get("items", []) if n.get("published", True)]


def fmt_date(d):
    """2026-11-08 -> November 8, 2026"""
    try:
        y, m, dd = str(d).split("-")
        months = ["January", "February", "March", "April", "May", "June",
                  "July", "August", "September", "October", "November", "December"]
        return f"{months[int(m) - 1]} {int(dd)}, {y}"
    except Exception:
        return str(d)


def news(c, limit=3):
    d = c["news"]
    posts = news_published(c)[:limit]
    cards = ""
    for p in posts:
        cards += f"""<a class="news" href="/news/{esc(p.get('slug', ''))}">
  <div class="news-thumb"><img src="{esc(p.get('cover', ''))}" alt="{esc(p.get('title', ''))}" loading="lazy"></div>
  <div class="news-meta"><b>{esc(p.get('category', ''))}</b><i></i><span>{esc(fmt_date(p.get('date', '')))}</span></div>
  <h3>{esc(p.get('title', ''))}</h3>
</a>"""
    return f"""<section class="sec sec-line" id="news"><div class="wrap">
  <div class="split reveal"><h2 class="h2">{esc(d.get('title', ''))}</h2>
    <a class="link-blue" href="/news">{esc(d.get('linkLabel', 'All news'))} {icon('ar')}</a></div>
  <div class="news-grid reveal">{cards}</div>
</div></section>"""


def changelog(c):
    d = c["changelog"]
    rows = ""
    for e in d.get("entries", []):
        rows += f"""<a class="cl-row reveal" href="#changelog">
  <div class="cl-date">{esc(e.get('date', ''))}</div>
  <div>
    <div class="cl-title">{esc(e.get('title', ''))} <span class="cl-ver">{esc(e.get('version', ''))}</span></div>
    <div class="cl-body">{esc(e.get('text', ''))}</div>
  </div>
</a>"""
    b = d.get("button", {})
    return f"""<section class="cl" id="changelog"><div class="wrap">
  <div class="cl-head">
    <h2 class="h2 reveal">{esc(d.get('titleA', ''))}<em>{esc(d.get('titleB', ''))}</em></h2>
    <div class="cl-aside reveal"><p>{esc(d.get('text', ''))}</p>
      <a class="btn btn-ghost" href="{esc(b.get('href', '#'))}">{esc(b.get('label', ''))} {icon('aur')}</a></div>
  </div>
  <div class="cl-list">{rows}</div>
</div></section>"""


def faq(c):
    d = c["faq"]
    items = ""
    for i, it in enumerate(d.get("items", [])):
        items += f"""<details class="faq-item"{" open" if i == 0 else ""}>
  <summary class="faq-q"><span class="faq-num">{i + 1:02d}</span><b>{esc(it.get('q', ''))}</b>
    <span class="faq-tg">{icon('plus')}</span></summary>
  <div class="faq-a">{esc(it.get('a', ''))}</div>
</details>"""
    h = d.get("help", {})
    p, s = h.get("primary", {}), h.get("secondary", {})
    return f"""<section class="sec" id="faq"><div class="wrap faq">
  <div class="faq-aside reveal">
    <span class="faq-badge"><i></i> {esc(d.get('badge', 'FAQ'))}</span>
    <h2 class="h2">{esc(d.get('title', ''))}</h2>
    <p class="sub">{esc(d.get('sub', ''))}</p>
    <div class="help-card">
      <div class="help-top"><div class="ico">{icon('chat')}</div><b>{esc(h.get('title', ''))}</b></div>
      <p>{esc(h.get('text', ''))}</p>
      <div class="help-actions">
        <a class="btn btn-solid btn-sm" href="{esc(p.get('href', '#'))}">{esc(p.get('label', ''))} {icon('ar')}</a>
        <a class="btn btn-ghost btn-sm" href="{esc(s.get('href', '#'))}">{icon('chat')} {esc(s.get('label', ''))}</a>
      </div>
    </div>
  </div>
  <div class="faq-list reveal">{items}</div>
</div></section>"""


def cta(c):
    d = c["cta"]
    p, s = d.get("primary", {}), d.get("secondary", {})
    return f"""<section class="cta" id="download"><div class="wrap">
  <div class="cta-mark">{icon('logo')}</div>
  <h2 class="h2">{esc(d.get('title', ''))}</h2>
  <p class="sub">{esc(d.get('sub', ''))}</p>
  <div class="cta-actions">
    <a class="btn btn-solid" href="{esc(p.get('href', '#'))}">{icon('download')} {esc(p.get('label', ''))}</a>
    <a class="btn btn-ghost" href="{esc(s.get('href', '#'))}">{esc(s.get('label', ''))}</a>
  </div>
</div></section>"""


# ----------------------------------------------------------------- partnership & support
_SUPPORT_CATEGORIES = [
    ("launcher", "The launcher (install, update, crash)"),
    ("account", "Account, sign-in or password"),
    ("payments", "F+ or coin purchase"),
    ("game", "Mods, versions or a world"),
    ("report", "Report a player or a bug"),
    ("general", "Something else"),
]


def _field(label, name, kind="text", required=False, placeholder="", hint="", textarea=False, options=None, value=""):
    """One labelled input. Kept in one place so both public forms stay identical in behaviour."""
    req = " required" if required else ""
    star = ' <span class="req">*</span>' if required else ""
    if textarea:
        control = ('<textarea id="%s" name="%s" class="auth-input" rows="5" placeholder="%s"%s>%s</textarea>'
                   % (esc(name), esc(name), esc(placeholder), req, esc(value)))
    elif options:
        opts = "".join('<option value="%s">%s</option>' % (esc(v), esc(t)) for v, t in options)
        control = '<select id="%s" name="%s" class="auth-input">%s</select>' % (esc(name), esc(name), opts)
    else:
        control = ('<input id="%s" name="%s" type="%s" class="auth-input" placeholder="%s"%s value="%s">'
                   % (esc(name), esc(name), esc(kind), esc(placeholder), req, esc(value)))
    note = ('<small class="fine">%s</small>' % esc(hint)) if hint else ""
    return ('<div class="auth-field"><label for="%s">%s%s</label>%s%s</div>'
            % (esc(name), esc(label), star, control, note))


def partnership_page(c, user=None):
    s = c["site"]
    pw = c.get("partnership") or {}
    email = (user or {}).get("email") or ""
    name = (user or {}).get("display_name") or (user or {}).get("username") or ""
    listed = _approved_partner_cards(c)
    listed_html = ('<div class="srv-grid" style="margin-top:18px">%s</div>' % listed) if listed else ""
    fields = "".join([
        _field("Server name", "server_name", required=True, placeholder="e.g. Northlight SMP"),
        _field("Server address", "server_address", placeholder="play.example.net"),
        _field("Region", "region", placeholder="EU / NA / Asia"),
        _field("Player capacity", "player_capacity", kind="number", placeholder="200"),
        _field("Your name", "contact_name", required=True, value=name, placeholder="Who should we talk to?"),
        _field("Email", "contact_email", kind="email", required=True, value=email, placeholder="you@example.com",
               hint="Only this address and your name reach a human here. Nothing else is published."),
        _field("Discord", "contact_discord", placeholder="username or invite link"),
        _field("Website", "website", placeholder="https://example.net"),
        _field("Tell us about the server", "description", required=True, textarea=True,
               placeholder="How long has it run, what do players do, what would a partnership add?"),
    ])
    body = """{styles}
<main id="main"><section class="sec" style="padding-top:46px"><div class="wrap" style="max-width:760px">
  <span class="eyebrow">{eyebrow}</span>
  <h1 class="h2" style="margin-top:14px">{title}</h1>
  <p class="sub" style="margin-top:14px">{lede}</p>
  <div class="auth-card" style="margin-top:26px" data-testid="partnership-form-card">
    <div id="pErr" class="auth-alert auth-alert--err" role="alert"></div>
    <div id="pDone" class="done-card" role="status">
      <div class="done-tick">&#10003;</div>
      <h3>Application submitted</h3>
      <p>It is in the review queue now - <b>not</b> a draft, not an email in a void. We answer at the address you
      gave us, usually within two working days.</p>
      <p class="done-ref">Reference <b id="pRef">-</b></p>
      <p id="pMail"></p>
      <p style="margin-top:16px"><a class="btn btn-ghost" href="/partnership" id="pAgain">Submit another application</a></p>
    </div>
    <form id="partnerForm" novalidate>{fields}
      <button type="submit" class="auth-btn" id="pSubmit">Submit application</button>
      <p class="fine" style="margin-top:12px">We read every application by hand. Approved servers get a listing
      here with their contact details - your email is never published unless you tick that box with us.</p>
    </form>
  </div>
</div></section>
<section class="sec"><div class="wrap">
  <h2 class="h2">Approved partners</h2>
  <p class="sub" style="margin-top:10px">These servers were reviewed and approved by the F Launcher team.</p>
  {listed_html_or_empty}
</div></section></main>
<script>
(function(){{
  var form = document.getElementById('partnerForm');
  if (!form) return;
  var err = document.getElementById('pErr'), done = document.getElementById('pDone'), btn = document.getElementById('pSubmit');
  // `.auth-alert` is display:none until it carries `.on` - the class every other form on the site uses.
  // These two forms used to add `.show`, which nothing styles, so a rejected or accepted submit both looked
  // like a blank card: the form vanished and no message ever appeared.
  var FAIL_TEXT = 'That did not send. Try again.';
  var fail = function(text){{
    if (done) done.classList.remove('on');
    err.textContent = text || FAIL_TEXT;
    err.classList.add('on');
    try {{ err.scrollIntoView({{block: 'center', behavior: 'smooth'}}); }} catch (e) {{}}
  }};
  var payload = function(){{
    var out = {{}};
    ['server_name','server_address','region','player_capacity','contact_name','contact_email',
     'contact_discord','website','description'].forEach(function(k){{
      var el = form.querySelector('[name="'+k+'"]');
      if (el) out[k] = el.value.trim();
    }});
    return out;
  }};
  form.addEventListener('submit', function(e){{
    e.preventDefault();
    err.classList.remove('on');
    btn.disabled = true; btn.textContent = 'Sending...';
    fetch('/api/partnership/apply', {{
      method: 'POST', headers: {{ 'content-type': 'application/json' }}, body: JSON.stringify(payload())
    }}).then(function(r){{ return r.json().then(function(j){{ return [r.status, j]; }}); }})
      .then(function(pair){{
        var code = pair[0], data = pair[1];
        btn.disabled = false; btn.textContent = 'Submit application';
        if (code === 200 && data && data.ok) {{
          var sent = payload();
          form.style.display = 'none';
          err.classList.remove('on');
          var ref = document.getElementById('pRef');
          if (ref) ref.textContent = data.reference || (data.id ? String(data.id).slice(0, 8).toUpperCase() : 'received');
          var mail = document.getElementById('pMail');
          if (mail) {{
            mail.textContent = sent.contact_email
              ? 'Sent for ' + sent.server_name + '. We reply to ' + sent.contact_email + '.'
              : 'We reply to the email address on your application.';
          }}
          if (done) {{
            done.classList.add('on');
            try {{ done.scrollIntoView({{block: 'center', behavior: 'smooth'}}); }} catch (e2) {{}}
          }}
          return;
        }}
        fail((data && (data.message || data.error)) || FAIL_TEXT);
      }}).catch(function(){{
        btn.disabled = false; btn.textContent = 'Submit application';
        fail('Network problem - your application was not sent. Check your connection and try again.');
      }});
  }});
}})();
</script>""".format(
        styles=_AUTH_STYLES,
        eyebrow=esc(pw.get("eyebrow", "Partnership")),
        title=esc(pw.get("title", "Apply for Partnership")),
        lede=esc(pw.get("lede",
                       "Run a Minecraft server? Partners get a listing inside F Launcher with a one-click join, "
                       "a place in our server picker and a direct line to us. Tell us about your world below.")),
        fields=fields,
        listed_html_or_empty=listed_html,
    )
    return (head(c, "Apply for Partnership - " + s["name"],
                 "Apply to list your Minecraft server in F Launcher. Approved partners appear on the site with their contact details.",
                 path="/partnership") + header(c, "/partnership", user=user) + body + footer(c))


def support_page(c, user=None):
    s = c["site"]
    email = (user or {}).get("email") or ""
    discord = ((c["faq"].get("help") or {}).get("primary") or {}).get("href", "")
    fields = "".join([
        _field("Email", "email", kind="email", required=True, value=email,
               hint="We reply to this address, so make sure it is one you read."),
        _field("What is it about?", "category", options=_SUPPORT_CATEGORIES),
        _field("Subject", "subject", required=True, placeholder="One line: what went wrong?"),
        _field("Launcher version", "launcher_version", placeholder="e.g. 1.8.2 (Settings shows it)"),
        _field("Details", "message", required=True, textarea=True,
               placeholder="What you did, what happened, and what you expected. Paste any error text here."),
    ])
    body = """{styles}
<main id="main"><section class="sec" style="padding-top:46px"><div class="wrap" style="max-width:760px">
  <span class="eyebrow">Support</span>
  <h1 class="h2" style="margin-top:14px">Open a support ticket</h1>
  <p class="sub" style="margin-top:14px">Tell us what broke and it lands in our queue with a ticket number.
  Every ticket is read by a person, and we reply by email.</p>
  <p style="margin-top:16px"><a class="btn btn-ghost" href="{discord}" rel="noopener" target="_blank">Or ask on Discord</a></p>
  <div class="auth-card" style="margin-top:26px" data-testid="support-form-card">
    <div id="tErr" class="auth-alert auth-alert--err" role="alert"></div>
    <div id="tDone" class="done-card" role="status">
      <div class="done-tick">&#10003;</div>
      <h3>Ticket submitted</h3>
      <p>Your ticket is in the support queue with the number below. Quote it on Discord and we can find it
      instantly; we reply by email.</p>
      <p class="done-ref">Ticket <b id="tRef">-</b></p>
      <p id="tMail"></p>
      <p style="margin-top:16px"><a class="btn btn-ghost" href="/support">Open another ticket</a></p>
    </div>
    <form id="ticketForm" novalidate>{fields}
      <button type="submit" class="auth-btn" id="tSubmit">Send ticket</button>
      <p class="fine" style="margin-top:12px">Never include your password or card details - we will never ask for them.</p>
    </form>
  </div>
</div></section></main>
<script>
(function(){{
  var form = document.getElementById('ticketForm');
  if (!form) return;
  var err = document.getElementById('tErr'), done = document.getElementById('tDone'), btn = document.getElementById('tSubmit');
  // `.auth-alert` only shows once it carries `.on` (see the note on the partnership page) - `.show` did nothing,
  // so "Ticket FL-XXXXXX created" was written into a hidden box and the sender never saw it.
  var FAIL_TEXT = 'That did not send. Try again.';
  var fail = function(text){{
    if (done) done.classList.remove('on');
    err.textContent = text || FAIL_TEXT;
    err.classList.add('on');
    try {{ err.scrollIntoView({{block: 'center', behavior: 'smooth'}}); }} catch (e) {{}}
  }};
  form.addEventListener('submit', function(e){{
    e.preventDefault();
    err.classList.remove('on');
    var out = {{}};
    ['email','category','subject','launcher_version','message'].forEach(function(k){{
      var el = form.querySelector('[name="'+k+'"]');
      if (el) out[k] = el.value.trim();
    }});
    btn.disabled = true; btn.textContent = 'Sending...';
    fetch('/api/support/ticket', {{
      method: 'POST', headers: {{ 'content-type': 'application/json' }}, body: JSON.stringify(out)
    }}).then(function(r){{ return r.json().then(function(j){{ return [r.status, j]; }}); }})
      .then(function(pair){{
        var code = pair[0], data = pair[1];
        btn.disabled = false; btn.textContent = 'Send ticket';
        if (code === 200 && data && data.ok) {{
          form.style.display = 'none';
          err.classList.remove('on');
          var ref = document.getElementById('tRef');
          if (ref) ref.textContent = data.ticket || 'received';
          var mail = document.getElementById('tMail');
          if (mail) {{
            mail.textContent = out.email ? 'We reply to ' + out.email + ' about "' + out.subject + '".' : '';
          }}
          if (done) {{
            done.classList.add('on');
            try {{ done.scrollIntoView({{block: 'center', behavior: 'smooth'}}); }} catch (e2) {{}}
          }}
          return;
        }}
        fail((data && (data.message || data.error)) || FAIL_TEXT);
      }}).catch(function(){{
        btn.disabled = false; btn.textContent = 'Send ticket';
        fail('Network problem - your ticket was not sent. Check your connection and try again.');
      }});
  }});
}})();
</script>""".format(styles=_AUTH_STYLES, discord=esc(discord or "/partnership"), fields=fields)
    return (head(c, "Support - " + s["name"],
                 "Open a support ticket for F Launcher: installs, accounts, payments and in-game problems.",
                 path="/support") + header(c, "/support", user=user) + body + footer(c))


# ----------------------------------------------------------------- pages
SECTIONS = {
    "hero": hero, "loaders": loaders, "features": features, "ingame": ingame,
    "rust": rust, "smallthings": smallthings, "servers": servers,
    "partners": partners, "news": news, "changelog": changelog,
    "faq": faq, "cta": cta,
}


def home(c, user=None):
    tabs_json = _json(c["features"].get("tabs", []))
    layout = (c.get("layout") or {}).get("sections") or [{"key": k, "visible": True} for k in SECTIONS]
    seen, parts = set(), []
    for item in layout:
        key = item.get("key")
        if key in SECTIONS and key not in seen and item.get("visible", True):
            parts.append(SECTIONS[key](c))
            seen.add(key)
    for key, fn in SECTIONS.items():          # anything missing from the layout still renders
        if key not in seen and not any(i.get("key") == key for i in layout):
            parts.append(fn(c))
    return (head(c, path="/") + header(c, user=user) + '<main id="main">' + "".join(parts)
            + f'</main><script>window.__TABS__={tabs_json};</script>' + footer(c))


def news_index(c, user=None):
    d = c["news"]
    posts = news_published(c)
    cards = ""
    for p in posts:
        cards += f"""<a class="news" href="/news/{esc(p.get('slug', ''))}">
  <div class="news-thumb"><img src="{esc(p.get('cover', ''))}" alt="{esc(p.get('title', ''))}" loading="lazy"></div>
  <div class="news-meta"><b>{esc(p.get('category', ''))}</b><i></i><span>{esc(fmt_date(p.get('date', '')))}</span></div>
  <h3>{esc(p.get('title', ''))}</h3>
  <p class="news-excerpt">{esc(p.get('excerpt', ''))}</p>
</a>"""
    body = f"""<main id="main">
<section class="page-head"><div class="wrap">
  <span class="eyebrow">News</span>
  <h1 class="h2" style="margin-top:14px">{esc(d.get('title', 'News'))}</h1>
  <p class="sub" style="margin-top:14px;max-width:560px">Announcements, releases and features from the F Launcher team.</p>
</div></section>
<section class="sec" style="padding-top:34px"><div class="wrap">
  <div class="news-grid news-grid--all">{cards}</div>
</div></section></main>"""
    return (head(c, "Minecraft Launcher News, Release Notes & Updates — F Launcher",
                 "Every F Launcher release, patch note and announcement in one place: new "
                 "features, Minecraft version support, loader updates and fixes.",
                 path="/news") + header(c, "/news", user=user) + body + footer(c))


def news_post(c, slug, user=None):
    post = next((p for p in c["news"].get("items", []) if p.get("slug") == slug and p.get("published", True)), None)
    if not post:
        return None
    paras = "".join(f"<p>{esc(p)}</p>" for p in str(post.get("body", "")).split("\n") if p.strip())
    body = f"""<main id="main">
<article class="article"><div class="wrap wrap--narrow">
  <a class="back-link" href="/news">{icon('ar')} All news</a>
  <div class="news-meta" style="margin-top:22px"><b>{esc(post.get('category', ''))}</b><i></i><span>{esc(fmt_date(post.get('date', '')))}</span></div>
  <h1 class="article-title">{esc(post.get('title', ''))}</h1>
  <p class="article-excerpt">{esc(post.get('excerpt', ''))}</p>
  <div class="article-cover"><img src="{esc(post.get('cover', ''))}" alt="{esc(post.get('title', ''))}" decoding="async" fetchpriority="high"></div>
  <div class="article-body">{paras}</div>
</div></article></main>"""
    path = "/news/" + str(post.get("slug", ""))
    full = f"{post.get('title')} — {c['site']['name']}"
    page_title = full if len(full) <= 65 else post.get("title")
    return (head(c, page_title, post.get("excerpt", ""),
                 path=path, kind="article", image=post.get("cover"),
                 published=post.get("date"), modified=post.get("updated") or post.get("date"),
                 post=post) + header(c, "/news", user=user) + body + footer(c))


def download(c, user=None):
    d = c["download"]
    builds = ""
    for b in d.get("platforms", []):
        cls = "dl-card dl-card--primary" if b.get("primary") else "dl-card"
        builds += f"""<a class="{cls}" href="{esc(b.get('href', '#'))}">
  <div class="dl-os">{icon('monitor')} {esc(b.get('os', ''))}</div>
  <div class="dl-label">{esc(b.get('label', ''))}</div>
  <div class="dl-file">{esc(b.get('file', ''))}</div>
  <div class="dl-row"><span>{esc(b.get('size', ''))}</span><span>{esc(b.get('note', ''))}</span></div>
  <div class="dl-btn">{icon('download')} Download</div>
</a>"""
    reqs = "".join(f'<li>{icon("check")}<span>{esc(r)}</span></li>' for r in d.get("requirements", []))
    body = f"""<main id="main">
<section class="page-head"><div class="wrap">
  <span class="eyebrow">Download</span>
  <h1 class="h2" style="margin-top:14px">{esc(d.get('title', 'Download'))}</h1>
  <p class="sub" style="margin-top:14px;max-width:600px">{esc(d.get('sub', ''))}</p>
</div></section>
<section class="sec" style="padding-top:34px"><div class="wrap">
  <div class="dl-grid">{builds}</div>
  <div class="dl-req">
    <h3 class="h3">{esc(d.get('requirementsTitle', 'What you need'))}</h3>
    <ul class="checks">{reqs}</ul>
  </div>
</div></section>
{cta(c)}
</main>"""
    return (head(c, f"Download F Launcher for Windows and Linux — {c['site']['name']}",
                 "Download the free F Launcher installer for Windows 10/11 and Linux (AppImage, "
                 ".deb). Portable builds included. No account needed.",
                 path="/download") + header(c, "/download", user=user) + body + footer(c))



# ------------------------------------------------------------ info pages
def _rich(text):
    """Plain text -> paragraphs and bullets. Blank line splits blocks, "- " starts a list."""
    out, block, bullets = [], [], []

    def flush_para():
        if block:
            out.append("<p>" + "<br>".join(esc(l.strip()) for l in block) + "</p>")
            block.clear()

    def flush_list():
        if bullets:
            out.append("<ul>" + "".join(f"<li>{esc(b)}</li>" for b in bullets) + "</ul>")
            bullets.clear()

    for raw in str(text or "").split("\n"):
        line = raw.rstrip()
        stripped = line.strip()
        if not stripped:
            flush_para()
            flush_list()
            continue
        if stripped.startswith("- "):
            flush_para()
            bullets.append(stripped[2:].strip())
        elif line.startswith("  ") and bullets:
            bullets[-1] += " " + stripped
        else:
            flush_list()
            block.append(stripped)
    flush_para()
    flush_list()
    return "".join(out)


INFO_ORDER = [("terms", "Terms of Service"), ("privacy", "Privacy Policy"),
              ("security", "Security"), ("support", "Support")]


def info_page(c, key, user=None):
    pg = (c.get("pages") or {}).get(key)
    if not pg:
        return None
    name = c["site"]["name"]
    title = pg.get("title", key.title())
    intro = pg.get("intro", "")
    updated = pg.get("updated", "")

    secs, toc = [], []
    for i, sec in enumerate(pg.get("sections", []), start=1):
        sid = f"s-{i}"
        heading = sec.get("heading", "")
        toc.append(f'<a href="#{sid}">{esc(heading)}</a>')
        secs.append(f'<section class="legal-sec" id="{sid}"><h2>{esc(heading)}</h2>'
                    f'<div class="legal-body">{_rich(sec.get("body", ""))}</div></section>')

    band = ""
    if key == "support":
        cards = ""
        for card in pg.get("cards", []):
            value = esc(card.get("value", ""))
            inner = f'<a class="sup-card-val" href="{esc(card.get("href", "#"))}">{value}</a>' \
                if card.get("href") else f'<div class="sup-card-val">{value}</div>'
            cards += (f'<div class="sup-card"><div class="sup-card-top">{icon(card.get("icon", "chat"))}'
                      f'<span>{esc(card.get("title", ""))}</span></div>{inner}'
                      f'<p>{esc(card.get("note", ""))}</p></div>')
        email = pg.get("email", "")
        band = f"""<section class="sec" style="padding:0"><div class="wrap">
  <div class="sup-band">
    <div class="sup-band-main">
      <span class="eyebrow">Email support</span>
      <a class="sup-mail" href="mailto:{esc(email)}">{icon("chat", size=22)} {esc(email)}</a>
      <p>{esc(pg.get("emailNote", ""))}</p>
    </div>
    <div class="sup-cards">{cards}</div>
  </div>
</div></section>"""

    help_band = "" if key == "support" else (
        '<div class="help-band"><div class="help-band-txt"><b>Not sure about something here?</b>'
        '<span>Ask us — a person replies, usually within one business day.</span></div>'
        f'<a class="btn btn-ghost" href="mailto:{esc((c.get("pages") or {}).get("support", {}).get("email", "support@flauncher.site"))}">'
        f'{icon("chat")} Email support</a></div>')

    others = "".join(
        f'<a class="legal-link" href="/{k}"><b>{esc(label)}</b>'
        f'<span>{esc(((c.get("pages") or {}).get(k) or {}).get("short", ""))}</span>{icon("ar")}</a>'
        for k, label in INFO_ORDER if k != key and (c.get("pages") or {}).get(k))

    hl_cards = ""
    for h in pg.get("highlights", []):
        hl_cards += (f'<div class="hl-card"><span class="hl-ico">{icon(h.get("icon", "heart"), size=17)}</span>'
                     f'<div class="hl-txt"><b>{esc(h.get("title", ""))}</b>'
                     f'<span>{esc(h.get("note", ""))}</span></div></div>')
    hl = f'<div class="page-hl">{hl_cards}</div>' if hl_cards else ""

    meta = (f'Updated {esc(updated)} · One team reads every email'
            if key == "support" else f'Updated {esc(updated)} · Applies to {esc(name)} on Windows, Linux and macOS')
    body = f"""<main id="main">
<section class="page-head legal-head"><div class="wrap">
  <span class="eyebrow">{esc(pg.get('eyebrow', 'Info'))}</span>
  <h1 class="h2" style="margin-top:14px">{esc(title)}</h1>
  <p class="sub" style="margin-top:16px;max-width:660px">{esc(intro)}</p>
  <div class="legal-meta">{meta}</div>
  {hl}
</div></section>
{band}
<section class="sec" style="padding-top:{'56px' if band else '44px'}"><div class="wrap">
  <div class="legal-grid">
    <aside class="legal-toc" aria-label="On this page">
      <span class="legal-toc-title">On this page</span>
      {''.join(toc)}
    </aside>
    <div class="legal-main">
      {''.join(secs)}
      <div class="legal-next"><span class="eyebrow">Also worth reading</span>
        <div class="legal-links">{others}</div>
      </div>
      {help_band}
    </div>
  </div>
</div></section>
</main>"""
    desc = intro if intro else title
    return (head(c, f"{title} — {name}", desc, path="/" + key) + header(c, user=user) + body + footer(c))


def not_found(c, user=None):
    """Our 404, and it has to be ours.

    A host-level 404 (Vercel's black "404 NOT_FOUND" card) says the site is somebody's deployment; this page
    says it is F Launcher's website. Every route that used to answer with a bare status code now comes here.
    """
    body = """<main id="main"><section class="page-head" style="padding:104px 0 132px"><div class="wrap" style="text-align:center">
  <span class="eyebrow">404</span>
  <h1 class="h2" style="margin-top:16px">This page has not been generated.</h1>
  <p class="sub" style="margin:16px auto 0;max-width:470px">The link is old, or the page never existed. Everything the launcher needs is one click away.</p>
  <div class="cta-actions" style="margin-top:26px;display:flex;gap:10px;justify-content:center;flex-wrap:wrap">
    <a class="btn btn-solid" href="/">Back to home</a>
    <a class="btn btn-ghost" href="/download">Download</a>
    <a class="btn btn-ghost" href="/support">Support</a>
  </div>
  <p class="sub" style="margin-top:24px;font-size:13px;opacity:.72">
    Looking for something else? <a href="/#features" style="text-decoration:underline">Features</a> &middot;
    <a href="/store" style="text-decoration:underline">Store</a> &middot;
    <a href="/fplus" style="text-decoration:underline">F+</a> &middot;
    <a href="/login" style="text-decoration:underline">Sign in</a>
  </p>
</div></section></main>"""
    return head(c, f"Page not found — {c['site']['name']}", noindex=True) + header(c, user=user) + body + footer(c)


# ------------------------------------------------------------ shared auth & profile pages
_AUTH_STYLES = """<style>
.auth-sec{padding:56px 0 96px}
.auth-card{
  max-width:440px;margin:0 auto;background:var(--panel, #0e0e10);border:1px solid var(--line, rgba(255,255,255,.09));
  border-radius:18px;padding:32px 30px 28px;box-shadow:0 34px 80px -44px rgba(0,0,0,.85);
}
.auth-card--wide{max-width:860px}
.auth-kicker{display:inline-flex;align-items:center;gap:8px;font-size:11.5px;font-weight:700;text-transform:uppercase;
  letter-spacing:.1em;color:var(--blue, #1f6bff);margin-bottom:10px}
.auth-card h1{margin:0 0 8px;font-size:26px;font-weight:800;letter-spacing:-.03em}
.auth-lede{margin:0 0 22px;color:var(--mute, #9a9ca6);font-size:14px;line-height:1.55}
.auth-field{margin-bottom:15px}
.auth-field label{display:block;font-size:12.5px;font-weight:700;color:var(--dim, rgba(255,255,255,.72));margin:0 0 6px}
.auth-input-wrap{position:relative}
.auth-input{
  width:100%;height:44px;padding:0 13px;border-radius:10px;border:1px solid var(--line, rgba(255,255,255,.11));
  background:rgba(255,255,255,.03);color:inherit;font:inherit;font-size:14px;outline:none;
  transition:border-color .15s,box-shadow .15s;
}
.auth-input:focus{border-color:var(--blue, #1f6bff);box-shadow:0 0 0 3px rgba(31,107,255,.15)}
.auth-eye{
  position:absolute;right:8px;top:6px;height:32px;padding:0 10px;border-radius:8px;
  border:0;background:transparent;color:var(--mute, #9a9ca6);font:inherit;font-size:12px;font-weight:700;cursor:pointer
}
.auth-eye:hover{color:#fff;background:rgba(255,255,255,.07)}
.auth-btn{
  width:100%;height:46px;margin-top:6px;border:0;border-radius:10px;background:var(--blue, #1f6bff);color:#fff;
  font:inherit;font-size:14.5px;font-weight:700;cursor:pointer;display:inline-flex;align-items:center;justify-content:center;gap:8px;
  transition:opacity .15s,transform .12s;
}
.auth-btn:hover{opacity:.94}
.auth-btn:disabled{opacity:.6;cursor:progress}
.auth-btn--ghost{
  background:rgba(255,255,255,.05);color:inherit;border:1px solid var(--line, rgba(255,255,255,.12));
}
.auth-alert{
  display:none;margin:0 0 16px;padding:11px 13px;border-radius:10px;font-size:13px;line-height:1.5;
}
.auth-alert.on{display:block}
.auth-alert--err{background:rgba(255,107,107,.1);border:1px solid rgba(255,107,107,.35);color:#ffa8a8}
.auth-alert--ok{background:rgba(52,211,153,.1);border:1px solid rgba(52,211,153,.35);color:#a7f3d0}
/* The receipt a visitor sees after a partnership application or a support ticket is stored. */
.done-card{display:none}
.done-card.on{display:block}
.done-tick{width:46px;height:46px;border-radius:50%;background:rgba(52,211,153,.14);border:1px solid rgba(52,211,153,.4);
  color:#34d399;display:flex;align-items:center;justify-content:center;font-size:23px;font-weight:800;margin:0 0 14px}
.done-card h3{margin:0 0 8px;font-size:21px;font-weight:800;letter-spacing:-.025em}
.done-card p{margin:0 0 10px;font-size:13.5px;line-height:1.6;color:var(--mute, #9a9ca6)}
.done-card .done-ref{display:inline-block;margin:4px 0 10px;padding:9px 12px;border-radius:9px;color:#fff;
  font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:14px;letter-spacing:.02em;
  background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.13)}
.done-card .btn{margin-top:6px}
.auth-alert--warn{background:rgba(251,191,36,.1);border:1px solid rgba(251,191,36,.35);color:#fde68a}
.auth-links{margin-top:18px;padding-top:16px;border-top:1px solid var(--line, rgba(255,255,255,.09));
  display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;font-size:13px;color:var(--mute, #9a9ca6)}
.auth-links a{color:var(--blue, #4a8bff);text-decoration:none;font-weight:700}
.auth-links a:hover{text-decoration:underline}
.prof-grid{display:grid;grid-template-columns:1fr 1fr;gap:22px;margin-top:24px}
@media(max-width:760px){.prof-grid{grid-template-columns:1fr}}
.prof-box{border:1px solid var(--line, rgba(255,255,255,.09));border-radius:14px;padding:22px;background:rgba(255,255,255,.02)}
.prof-head{display:flex;align-items:center;gap:16px;flex-wrap:wrap;padding-bottom:20px;border-bottom:1px solid var(--line, rgba(255,255,255,.09))}
.prof-avatar{
  width:64px;height:64px;border-radius:16px;background:linear-gradient(135deg,#1f6bff,#00d4ff);
  display:grid;place-items:center;font-size:26px;font-weight:900;color:#fff;overflow:hidden;flex-shrink:0
}
.prof-avatar img{width:100%;height:100%;object-fit:cover}
.prof-badge{display:inline-block;padding:2px 8px;border-radius:6px;font-size:11px;font-weight:800;text-transform:uppercase;
  letter-spacing:.06em;background:rgba(31,107,255,.18);color:#8ab4ff;border:1px solid rgba(31,107,255,.35)}
.prof-stat-row{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:18px}
.prof-stat{padding:12px;border-radius:10px;border:1px solid var(--line, rgba(255,255,255,.08));background:rgba(255,255,255,.015)}
.prof-stat small{display:block;font-size:11px;text-transform:uppercase;letter-spacing:.08em;color:var(--mute, #9a9ca6)}
.prof-stat b{display:block;font-size:20px;font-weight:800;margin-top:4px}
</style>"""


def auth_login(c, next_url="/account"):
    name = c["site"]["name"]
    body = f"""{_AUTH_STYLES}
<main id="main" class="auth-sec"><div class="wrap">
  <div class="auth-card" data-testid="website-login-card">
    <div class="auth-kicker">{icon('user', size=14)} F Launcher Account</div>
    <h1>Sign in</h1>
    <p class="auth-lede">Use the same email and password from F Launcher Desktop or this website.</p>

    <div id="authErr" class="auth-alert auth-alert--err" role="alert"></div>
    <div id="authWarn" class="auth-alert auth-alert--warn" role="status">
      <div id="authWarnText"></div>
      <button type="button" id="resendBtn" class="auth-btn auth-btn--ghost" style="margin-top:10px;height:38px;font-size:13px">
        Resend verification email
      </button>
    </div>
    <div id="authOk" class="auth-alert auth-alert--ok" role="status"></div>

    <form id="loginForm" novalidate>
      <div class="auth-field">
        <label for="email">Email address</label>
        <div class="auth-input-wrap">
          <input id="email" name="email" type="email" class="auth-input" autocomplete="email" placeholder="you@example.com" required>
        </div>
      </div>
      <div class="auth-field">
        <label for="password">Password</label>
        <div class="auth-input-wrap">
          <input id="password" name="password" type="password" class="auth-input" style="padding-right:64px" autocomplete="current-password" placeholder="••••••••" required>
          <button type="button" class="auth-eye" id="togglePw" aria-label="Show password">Show</button>
        </div>
      </div>
      <button type="submit" class="auth-btn" id="submitBtn">Sign in</button>
    </form>

    <div class="auth-links">
      <a href="/forgot-password">Forgot password?</a>
      <span>New to F Launcher? <a href="/signup">Create account</a></span>
    </div>
  </div>
</div></main>
<script>
(function(){{
  var form = document.getElementById('loginForm');
  var emailEl = document.getElementById('email');
  var pwEl = document.getElementById('password');
  var toggleBtn = document.getElementById('togglePw');
  var submitBtn = document.getElementById('submitBtn');
  var errBox = document.getElementById('authErr');
  var warnBox = document.getElementById('authWarn');
  var warnTxt = document.getElementById('authWarnText');
  var okBox = document.getElementById('authOk');
  var resendBtn = document.getElementById('resendBtn');
  var nextUrl = {_json(next_url or "/account")};

  toggleBtn.addEventListener('click', function(){{
    var show = pwEl.type === 'password';
    pwEl.type = show ? 'text' : 'password';
    toggleBtn.textContent = show ? 'Hide' : 'Show';
  }});

  function clearAlerts(){{
    errBox.classList.remove('on');
    warnBox.classList.remove('on');
    okBox.classList.remove('on');
  }}

  form.addEventListener('submit', function(e){{
    e.preventDefault();
    clearAlerts();
    var email = (emailEl.value || '').trim();
    var password = pwEl.value || '';
    if (!email || !password) {{
      errBox.textContent = 'Please enter both your email address and password.';
      errBox.classList.add('on');
      return;
    }}
    submitBtn.disabled = true;
    submitBtn.textContent = 'Signing in…';
    fetch('/api/auth/login', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json', 'Accept': 'application/json' }},
      body: JSON.stringify({{ email: email, password: password }})
    }})
    .then(function(r){{ return r.json().then(function(d){{ return {{ status: r.status, data: d }}; }}); }})
    .then(function(res){{
      submitBtn.disabled = false;
      submitBtn.textContent = 'Sign in';
      if (!res.data || !res.data.ok) {{
        if (res.data && res.data.code === 'CONFIRMATION_REQUIRED') {{
          warnTxt.textContent = res.data.message || 'Email confirmation is required before signing in.';
          warnBox.classList.add('on');
          return;
        }}
        errBox.textContent = (res.data && res.data.error) || (res.data && res.data.message) || 'Sign in failed.';
        errBox.classList.add('on');
        return;
      }}
      window.location.href = nextUrl;
    }})
    .catch(function(){{
      submitBtn.disabled = false;
      submitBtn.textContent = 'Sign in';
      errBox.textContent = 'Network error. Please try again.';
      errBox.classList.add('on');
    }});
  }});

  resendBtn.addEventListener('click', function(){{
    var email = (emailEl.value || '').trim();
    if (!email) return;
    resendBtn.disabled = true;
    resendBtn.textContent = 'Sending…';
    fetch('/api/auth/resend-verification', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json', 'Accept': 'application/json' }},
      body: JSON.stringify({{ email: email }})
    }})
    .then(function(r){{ return r.json(); }})
    .then(function(d){{
      resendBtn.disabled = false;
      resendBtn.textContent = 'Resend verification email';
      if (d && d.ok) {{
        okBox.textContent = d.message || 'Verification email requested.';
        okBox.classList.add('on');
      }} else {{
        errBox.textContent = (d && (d.error || d.message)) || 'Could not resend verification email.';
        errBox.classList.add('on');
      }}
    }})
    .catch(function(){{
      resendBtn.disabled = false;
      resendBtn.textContent = 'Resend verification email';
    }});
  }});
}})();
</script>"""
    return head(c, f"Sign in — {name}", "Sign in to your shared F Launcher account.", path="/login", noindex=True) + header(c, "/login") + body + footer(c)


def auth_signup(c, next_url="/account"):
    name = c["site"]["name"]
    body = f"""{_AUTH_STYLES}
<main id="main" class="auth-sec"><div class="wrap">
  <div class="auth-card" data-testid="website-signup-card">
    <div class="auth-kicker">{icon('user', size=14)} F Launcher Account</div>
    <h1>Create account</h1>
    <p class="auth-lede">One account works across the F Launcher Windows app and this website.</p>

    <div id="authErr" class="auth-alert auth-alert--err" role="alert"></div>
    <div id="authWarn" class="auth-alert auth-alert--warn" role="status">
      <div id="authWarnText"></div>
      <button type="button" id="resendBtn" class="auth-btn auth-btn--ghost" style="margin-top:10px;height:38px;font-size:13px">
        Resend verification email
      </button>
    </div>
    <div id="authOk" class="auth-alert auth-alert--ok" role="status"></div>

    <form id="signupForm" novalidate>
      <div class="auth-field">
        <label for="username">Username (3–24 characters)</label>
        <div class="auth-input-wrap">
          <input id="username" name="username" type="text" class="auth-input" autocomplete="username" placeholder="FasterPlayer" required>
        </div>
      </div>
      <div class="auth-field">
        <label for="displayName">Display Name (optional)</label>
        <div class="auth-input-wrap">
          <input id="displayName" name="displayName" type="text" class="auth-input" autocomplete="name" placeholder="Faster Player">
        </div>
      </div>
      <div class="auth-field">
        <label for="email">Email address</label>
        <div class="auth-input-wrap">
          <input id="email" name="email" type="email" class="auth-input" autocomplete="email" placeholder="you@example.com" required>
        </div>
      </div>
      <div class="auth-field">
        <label for="password">Password (8+ characters)</label>
        <div class="auth-input-wrap">
          <input id="password" name="password" type="password" class="auth-input" style="padding-right:64px" autocomplete="new-password" placeholder="At least 8 characters" required>
          <button type="button" class="auth-eye" id="togglePw" aria-label="Show password">Show</button>
        </div>
      </div>
      <div class="auth-field">
        <label for="confirmPassword">Confirm password</label>
        <div class="auth-input-wrap">
          <input id="confirmPassword" name="confirmPassword" type="password" class="auth-input" autocomplete="new-password" placeholder="Repeat your password" required>
        </div>
      </div>
      <button type="submit" class="auth-btn" id="submitBtn">Create account</button>
    </form>

    <div class="auth-links">
      <span>Already have an account?</span>
      <a href="/login">Sign in →</a>
    </div>
  </div>
</div></main>
<script>
(function(){{
  var form = document.getElementById('signupForm');
  var userEl = document.getElementById('username');
  var dispEl = document.getElementById('displayName');
  var emailEl = document.getElementById('email');
  var pwEl = document.getElementById('password');
  var confirmEl = document.getElementById('confirmPassword');
  var toggleBtn = document.getElementById('togglePw');
  var submitBtn = document.getElementById('submitBtn');
  var errBox = document.getElementById('authErr');
  var warnBox = document.getElementById('authWarn');
  var warnTxt = document.getElementById('authWarnText');
  var okBox = document.getElementById('authOk');
  var resendBtn = document.getElementById('resendBtn');
  var nextUrl = {_json(next_url or "/account")};

  toggleBtn.addEventListener('click', function(){{
    var show = pwEl.type === 'password';
    pwEl.type = show ? 'text' : 'password';
    confirmEl.type = show ? 'text' : 'password';
    toggleBtn.textContent = show ? 'Hide' : 'Show';
  }});

  function clearAlerts(){{
    errBox.classList.remove('on');
    warnBox.classList.remove('on');
    okBox.classList.remove('on');
  }}

  form.addEventListener('submit', function(e){{
    e.preventDefault();
    clearAlerts();
    var username = (userEl.value || '').trim();
    var displayName = (dispEl.value || '').trim();
    var email = (emailEl.value || '').trim();
    var password = pwEl.value || '';
    var confirmPassword = confirmEl.value || '';

    if (password !== confirmPassword) {{
      errBox.textContent = 'Passwords do not match.';
      errBox.classList.add('on');
      return;
    }}

    submitBtn.disabled = true;
    submitBtn.textContent = 'Creating account…';
    fetch('/api/auth/signup', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json', 'Accept': 'application/json' }},
      body: JSON.stringify({{
        username: username,
        displayName: displayName || username,
        email: email,
        password: password,
        confirmPassword: confirmPassword
      }})
    }})
    .then(function(r){{ return r.json().then(function(d){{ return {{ status: r.status, data: d }}; }}); }})
    .then(function(res){{
      submitBtn.disabled = false;
      submitBtn.textContent = 'Create account';
      if (!res.data || !res.data.ok) {{
        if (res.data && res.data.code === 'CONFIRMATION_REQUIRED') {{
          warnTxt.textContent = res.data.message || 'Check your email to confirm your account before signing in.';
          warnBox.classList.add('on');
          return;
        }}
        errBox.textContent = (res.data && res.data.error) || (res.data && res.data.message) || 'Could not create account.';
        errBox.classList.add('on');
        return;
      }}
      window.location.href = nextUrl;
    }})
    .catch(function(){{
      submitBtn.disabled = false;
      submitBtn.textContent = 'Create account';
      errBox.textContent = 'Network error. Please try again.';
      errBox.classList.add('on');
    }});
  }});

  resendBtn.addEventListener('click', function(){{
    var email = (emailEl.value || '').trim();
    if (!email) return;
    resendBtn.disabled = true;
    resendBtn.textContent = 'Sending…';
    fetch('/api/auth/resend-verification', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json', 'Accept': 'application/json' }},
      body: JSON.stringify({{ email: email }})
    }})
    .then(function(r){{ return r.json(); }})
    .then(function(d){{
      resendBtn.disabled = false;
      resendBtn.textContent = 'Resend verification email';
      if (d && d.ok) {{
        okBox.textContent = d.message || 'Verification email requested.';
        okBox.classList.add('on');
      }} else {{
        errBox.textContent = (d && (d.error || d.message)) || 'Could not resend verification email.';
        errBox.classList.add('on');
      }}
    }})
    .catch(function(){{
      resendBtn.disabled = false;
      resendBtn.textContent = 'Resend verification email';
    }});
  }});
}})();
</script>"""
    return head(c, f"Create account — {name}", "Create your shared F Launcher account.", path="/signup", noindex=True) + header(c, "/signup") + body + footer(c)


def auth_forgot_password(c):
    name = c["site"]["name"]
    body = f"""{_AUTH_STYLES}
<main id="main" class="auth-sec"><div class="wrap">
  <div class="auth-card" data-testid="website-forgot-card">
    <div class="auth-kicker">{icon('lock', size=14)} Account Recovery</div>
    <h1>Reset your password</h1>
    <p class="auth-lede">Enter the email address linked to your F Launcher account and we will request a password reset link.</p>

    <div id="authErr" class="auth-alert auth-alert--err" role="alert"></div>
    <div id="authOk" class="auth-alert auth-alert--ok" role="status"></div>

    <form id="forgotForm" novalidate>
      <div class="auth-field">
        <label for="email">Email address</label>
        <div class="auth-input-wrap">
          <input id="email" name="email" type="email" class="auth-input" autocomplete="email" placeholder="you@example.com" required>
        </div>
      </div>
      <button type="submit" class="auth-btn" id="submitBtn">Send reset link</button>
    </form>

    <div class="auth-links">
      <a href="/login">← Back to sign in</a>
      <a href="/signup">Create account</a>
    </div>
  </div>
</div></main>
<script>
(function(){{
  var form = document.getElementById('forgotForm');
  var emailEl = document.getElementById('email');
  var submitBtn = document.getElementById('submitBtn');
  var errBox = document.getElementById('authErr');
  var okBox = document.getElementById('authOk');

  form.addEventListener('submit', function(e){{
    e.preventDefault();
    errBox.classList.remove('on');
    okBox.classList.remove('on');
    var email = (emailEl.value || '').trim();
    if (!email) {{
      errBox.textContent = 'Please enter your email address.';
      errBox.classList.add('on');
      return;
    }}
    submitBtn.disabled = true;
    submitBtn.textContent = 'Requesting…';
    fetch('/api/auth/forgot-password', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json', 'Accept': 'application/json' }},
      body: JSON.stringify({{
        email: email,
        redirectTo: window.location.origin + '/reset-password'
      }})
    }})
    .then(function(r){{ return r.json(); }})
    .then(function(d){{
      submitBtn.disabled = false;
      submitBtn.textContent = 'Send reset link';
      if (d && d.ok) {{
        okBox.textContent = d.message || 'Password reset link requested.';
        okBox.classList.add('on');
      }} else {{
        errBox.textContent = (d && (d.error || d.message)) || 'Could not request password reset.';
        errBox.classList.add('on');
      }}
    }})
    .catch(function(){{
      submitBtn.disabled = false;
      submitBtn.textContent = 'Send reset link';
      errBox.textContent = 'Network error. Please try again.';
      errBox.classList.add('on');
    }});
  }});
}})();
</script>"""
    return head(c, f"Reset password — {name}", "Reset your F Launcher password.", path="/forgot-password", noindex=True) + header(c) + body + footer(c)


def auth_reset_password(c, user=None):
    name = c["site"]["name"]
    body = f"""{_AUTH_STYLES}
<main id="main" class="auth-sec"><div class="wrap">
  <div class="auth-card" data-testid="website-reset-card">
    <div class="auth-kicker">{icon('lock', size=14)} Set New Password</div>
    <h1>Choose a new password</h1>
    <p class="auth-lede">Your new password will immediately apply to both F Launcher Desktop and this website.</p>

    <div id="authErr" class="auth-alert auth-alert--err" role="alert"></div>
    <div id="authOk" class="auth-alert auth-alert--ok" role="status"></div>

    <form id="resetForm" novalidate>
      <div class="auth-field">
        <label for="newPassword">New password (8+ characters)</label>
        <div class="auth-input-wrap">
          <input id="newPassword" name="newPassword" type="password" class="auth-input" autocomplete="new-password" placeholder="At least 8 characters" required>
        </div>
      </div>
      <div class="auth-field">
        <label for="confirmPassword">Confirm new password</label>
        <div class="auth-input-wrap">
          <input id="confirmPassword" name="confirmPassword" type="password" class="auth-input" autocomplete="new-password" placeholder="Repeat new password" required>
        </div>
      </div>
      <button type="submit" class="auth-btn" id="submitBtn">Update password</button>
    </form>

    <div class="auth-links">
      <a href="/login">← Sign in</a>
      <a href="/account">Account profile</a>
    </div>
  </div>
</div></main>
<script>
(function(){{
  var form = document.getElementById('resetForm');
  var pwEl = document.getElementById('newPassword');
  var confirmEl = document.getElementById('confirmPassword');
  var submitBtn = document.getElementById('submitBtn');
  var errBox = document.getElementById('authErr');
  var okBox = document.getElementById('authOk');

  // Parse recovery access_token from URL hash (#access_token=...&type=recovery) or query string
  function getRecoveryToken() {{
    var hash = window.location.hash ? window.location.hash.substring(1) : '';
    var hp = new URLSearchParams(hash);
    if (hp.get('access_token')) return hp.get('access_token');
    var qp = new URLSearchParams(window.location.search);
    if (qp.get('access_token')) return qp.get('access_token');
    return null;
  }}

  var hashParams = new URLSearchParams(window.location.hash ? window.location.hash.substring(1) : '');
  if (hashParams.get('error_description') || hashParams.get('error')) {{
    errBox.textContent = hashParams.get('error_description') || hashParams.get('error') || 'This recovery link is invalid or has expired.';
    errBox.classList.add('on');
  }}

  form.addEventListener('submit', function(e){{
    e.preventDefault();
    errBox.classList.remove('on');
    okBox.classList.remove('on');
    var newPassword = pwEl.value || '';
    var confirmPassword = confirmEl.value || '';
    if (newPassword !== confirmPassword) {{
      errBox.textContent = 'Passwords do not match.';
      errBox.classList.add('on');
      return;
    }}
    submitBtn.disabled = true;
    submitBtn.textContent = 'Updating…';
    fetch('/api/auth/reset-password', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json', 'Accept': 'application/json' }},
      body: JSON.stringify({{
        newPassword: newPassword,
        confirmPassword: confirmPassword,
        accessToken: getRecoveryToken()
      }})
    }})
    .then(function(r){{ return r.json(); }})
    .then(function(d){{
      submitBtn.disabled = false;
      submitBtn.textContent = 'Update password';
      if (d && d.ok) {{
        okBox.textContent = d.message || 'Password updated! You can now sign in.';
        okBox.classList.add('on');
        pwEl.value = '';
        confirmEl.value = '';
      }} else {{
        errBox.textContent = (d && (d.error || d.message)) || 'Could not update password. Your recovery link may have expired.';
        errBox.classList.add('on');
      }}
    }})
    .catch(function(){{
      submitBtn.disabled = false;
      submitBtn.textContent = 'Update password';
      errBox.textContent = 'Network error. Please try again.';
      errBox.classList.add('on');
    }});
  }});
}})();
</script>"""
    return head(c, f"Set new password — {name}", "Set a new F Launcher account password.", path="/reset-password", noindex=True) + header(c, user=user) + body + footer(c)


def account_profile(c, user, stats=None, overview=None):
    name = c["site"]["name"]
    u = user or {}
    username = u.get("username") or "player"
    display_name = u.get("display_name") or username
    email = u.get("email") or ""
    avatar_url = u.get("avatar_url") or ""
    role = (u.get("role") or "user").upper()
    coins = u.get("coins", 500)
    created_raw = str(u.get("created_at") or "")[:10]
    created_fmt = fmt_date(created_raw) if created_raw else "—"
    owned = (stats or {}).get("owned")
    equipped = (stats or {}).get("equipped")

    avatar_html = (
        f'<img src="{esc(avatar_url)}" alt="{esc(display_name)}">'
        if avatar_url else esc(display_name[:1].upper())
    )

    body = f"""{_AUTH_STYLES}
<main id="main" class="auth-sec"><div class="wrap">
  <div class="auth-card auth-card--wide" data-testid="website-account-page">
    <div class="prof-head">
      <div class="prof-avatar" id="profAvatar">{avatar_html}</div>
      <div style="flex:1;min-width:200px">
        <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap">
          <h1 style="margin:0;font-size:24px" id="profDisplayName" data-testid="account-display-name">{esc(display_name)}</h1>
          <span style="font-family:monospace;color:#8ab4ff;font-size:14px" id="profHandle" data-testid="account-username">@{esc(username)}</span>
          <span class="prof-badge">{esc(role)}</span>
        </div>
        <div style="color:var(--mute, #9a9ca6);font-size:13.5px;margin-top:4px" data-testid="account-email">{esc(email)}</div>
        <div style="color:var(--mute, #9a9ca6);font-size:12px;margin-top:4px">
          Member since {esc(created_fmt)} · Shared across F Launcher Desktop &amp; Website
        </div>
      </div>
      <div>
        <button type="button" id="logoutBtn" class="auth-btn auth-btn--ghost" style="width:auto;padding:0 18px;height:40px;margin:0" data-testid="account-logout-btn">
          Log out
        </button>
      </div>
    </div>

    <div class="prof-stat-row">
      <div class="prof-stat">
        <small>Cosmetics Owned</small>
        <b data-testid="account-owned">{esc(owned if owned is not None else 3)}</b>
      </div>
      <div class="prof-stat">
        <small>Equipped Items</small>
        <b data-testid="account-equipped">{esc(equipped if equipped is not None else 0)}</b>
      </div>
      <div class="prof-stat">
        <small>Starter Balance</small>
        <b>{esc(coins)} Coins</b>
      </div>
    </div>

    <div class="prof-grid">
      <div class="prof-box">
        <h2 style="margin:0 0 6px;font-size:18px;font-weight:800">Profile Settings</h2>
        <p style="margin:0 0 16px;font-size:13px;color:var(--mute, #9a9ca6)">
          Changes saved here immediately sync to your F Launcher desktop profile.
        </p>

        <div id="profErr" class="auth-alert auth-alert--err" role="alert"></div>
        <div id="profOk" class="auth-alert auth-alert--ok" role="status"></div>

        <form id="profileForm" novalidate>
          <div class="auth-field">
            <label for="editUsername">Username (3–24 characters)</label>
            <input id="editUsername" type="text" class="auth-input" value="{esc(username)}" required>
          </div>
          <div class="auth-field">
            <label for="editDisplayName">Display Name</label>
            <input id="editDisplayName" type="text" class="auth-input" value="{esc(display_name)}">
          </div>
          <div class="auth-field">
            <label for="editAvatarUrl">Avatar URL (optional https:// image)</label>
            <input id="editAvatarUrl" type="url" class="auth-input" value="{esc(avatar_url)}" placeholder="https://example.com/avatar.png">
          </div>
          <button type="submit" class="auth-btn" id="saveProfBtn">Save profile changes</button>
        </form>
      </div>

      <div class="prof-box">
        <h2 style="margin:0 0 6px;font-size:18px;font-weight:800">Security &amp; Password</h2>
        <p style="margin:0 0 16px;font-size:13px;color:var(--mute, #9a9ca6)">
          Update the password used for both F Launcher Desktop and this website.
        </p>

        <div id="pwErr" class="auth-alert auth-alert--err" role="alert"></div>
        <div id="pwOk" class="auth-alert auth-alert--ok" role="status"></div>

        <form id="pwForm" novalidate>
          <div class="auth-field">
            <label for="newPw">New password (8+ characters)</label>
            <input id="newPw" type="password" class="auth-input" autocomplete="new-password" placeholder="At least 8 characters" required>
          </div>
          <div class="auth-field">
            <label for="confirmPw">Confirm new password</label>
            <input id="confirmPw" type="password" class="auth-input" autocomplete="new-password" placeholder="Repeat new password" required>
          </div>
          <button type="submit" class="auth-btn auth-btn--ghost" id="savePwBtn">Update password</button>
        </form>
      </div>
    </div>
  </div>
</div></main>
<script>
(function(){{
  var profForm = document.getElementById('profileForm');
  var uEl = document.getElementById('editUsername');
  var dEl = document.getElementById('editDisplayName');
  var aEl = document.getElementById('editAvatarUrl');
  var saveProfBtn = document.getElementById('saveProfBtn');
  var profErr = document.getElementById('profErr');
  var profOk = document.getElementById('profOk');

  profForm.addEventListener('submit', function(e){{
    e.preventDefault();
    profErr.classList.remove('on');
    profOk.classList.remove('on');
    saveProfBtn.disabled = true;
    saveProfBtn.textContent = 'Saving…';
    fetch('/api/auth/profile', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json', 'Accept': 'application/json' }},
      body: JSON.stringify({{
        username: (uEl.value || '').trim(),
        displayName: (dEl.value || '').trim(),
        avatarUrl: (aEl.value || '').trim()
      }})
    }})
    .then(function(r){{ return r.json(); }})
    .then(function(d){{
      saveProfBtn.disabled = false;
      saveProfBtn.textContent = 'Save profile changes';
      if (!d || !d.ok) {{
        profErr.textContent = (d && (d.error || d.message)) || 'Could not update profile.';
        profErr.classList.add('on');
        return;
      }}
      var p = d.profile || {{}};
      document.getElementById('profDisplayName').textContent = p.display_name || p.username || '';
      document.getElementById('profHandle').textContent = '@' + (p.username || '');
      profOk.textContent = 'Profile updated and synced with F Launcher!';
      profOk.classList.add('on');
    }})
    .catch(function(){{
      saveProfBtn.disabled = false;
      saveProfBtn.textContent = 'Save profile changes';
      profErr.textContent = 'Network error. Please try again.';
      profErr.classList.add('on');
    }});
  }});

  var pwForm = document.getElementById('pwForm');
  var newPw = document.getElementById('newPw');
  var confirmPw = document.getElementById('confirmPw');
  var savePwBtn = document.getElementById('savePwBtn');
  var pwErr = document.getElementById('pwErr');
  var pwOk = document.getElementById('pwOk');

  pwForm.addEventListener('submit', function(e){{
    e.preventDefault();
    pwErr.classList.remove('on');
    pwOk.classList.remove('on');
    if (newPw.value !== confirmPw.value) {{
      pwErr.textContent = 'Passwords do not match.';
      pwErr.classList.add('on');
      return;
    }}
    savePwBtn.disabled = true;
    savePwBtn.textContent = 'Updating…';
    fetch('/api/auth/reset-password', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json', 'Accept': 'application/json' }},
      body: JSON.stringify({{
        newPassword: newPw.value,
        confirmPassword: confirmPw.value
      }})
    }})
    .then(function(r){{ return r.json(); }})
    .then(function(d){{
      savePwBtn.disabled = false;
      savePwBtn.textContent = 'Update password';
      if (!d || !d.ok) {{
        pwErr.textContent = (d && (d.error || d.message)) || 'Could not update password.';
        pwErr.classList.add('on');
        return;
      }}
      newPw.value = '';
      confirmPw.value = '';
      pwOk.textContent = d.message || 'Password updated!';
      pwOk.classList.add('on');
    }})
    .catch(function(){{
      savePwBtn.disabled = false;
      savePwBtn.textContent = 'Update password';
      pwErr.textContent = 'Network error. Please try again.';
      pwErr.classList.add('on');
    }});
  }});

  document.getElementById('logoutBtn').addEventListener('click', function(){{
    fetch('/api/auth/logout', {{ method: 'POST', headers: {{ 'Accept': 'application/json' }} }})
      .then(function(){{ window.location.href = '/login'; }})
      .catch(function(){{ window.location.href = '/logout'; }});
  }});
}})();
</script>"""
    # The membership card and the coin balance come from account_overview(), the same call the launcher makes, so the
    # account page cannot show a different membership than the launcher does.
    extra = ""
    if isinstance(overview, dict):
        extra = account_fplus_card(overview.get("fplus") or {})
        coins = overview.get("coins")
        if isinstance(coins, int):
            extra += (f'<div class="auth-card" style="margin-top:14px"><h2 style="margin:0;font-size:18px">F Coins</h2>'
                      f'<p class="sub" style="margin-top:8px"><strong>{coins:,}</strong> coins — spend them in the '
                      f'<a href="/store">store</a>. The same balance the launcher shows.</p></div>')
    return head(c, f"Your Account (@{username}) — {name}", "Manage your shared F Launcher profile.", path="/account", noindex=True) + header(c, "/account", user=u) + body + extra + footer(c)



def _json(v):
    import json
    return json.dumps(v, ensure_ascii=False).replace("</", "<\\/")


# ------------------------------------------------------------ F+ and the store (one account, every surface)
#
# These two pages read the same rows the launcher reads (entitlements, profiles.coins, store_ownership) through
# the same RPCs, so a purchase made in the browser shows up in the launcher on the next refresh, and the reverse.
# Nothing here decides a price: prices come from store_catalogue / the payment API.

def _money(cents):
    try:
        return "$%0.2f" % (int(cents) / 100.0)
    except Exception:
        return "—"


def _fplus_status_bits(status):
    status = status or {}
    active = bool(status.get("active"))
    expires = str(status.get("expires_at") or "")[:10]
    days = status.get("days_left")
    if active and expires:
        tail = " Ends %s" % esc(expires)
        if isinstance(days, int) and days >= 0:
            tail += " (%d day%s left)" % (days, "" if days == 1 else "s")
        return "Active." + tail
    return "Not active — cosmetics you do not own are locked in the launcher until you subscribe."


def account_fplus_card(status=None):
    """The membership block the account page shows. Same data as the launcher's badge."""
    status = status or {}
    active = bool(status.get("active"))
    label = "F+ member" if active else "Free account"
    pill = "pill pill--ok" if active else "pill"
    return f"""<div class="auth-card" style="margin-top:18px" data-testid="account-fplus-card">
  <div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap">
    <h2 style="margin:0;font-size:18px">Membership</h2>
    <span class="{pill}" data-testid="account-fplus-state">{esc(label)}</span>
  </div>
  <p class="sub" style="margin-top:10px">{_fplus_status_bits(status)}</p>
  <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:14px">
    <a class="btn btn--primary" href="/fplus" data-testid="account-fplus-cta">{'Manage F+' if active else 'Get F+ — from $2.99/month'}</a>
    <a class="btn" href="/store">Store</a>
  </div>
</div>"""


def fplus_page(c, user=None, status=None, plans=None):
    s = c["site"]
    plans = plans or {}
    _min = plans.get("minimum_usd")
    monthly = int(plans.get("rate_cents_per_month") or 299)
    # Every figure below comes from the payment API, so the page cannot drift from what the invoice charges.
    if isinstance(_min, (int, float)) and _min > 0:
        minimum_note = (f'<p class="sub" style="margin-top:12px">The gateway will not take an invoice below '
                        f'{_money(_min * 100)} - shorter periods are offered the next one that clears it.</p>')
    else:
        minimum_note = ""
    rows = []
    for t in plans.get("tiers", []):
        months = int(t.get("months") or 0)
        cents = int(t.get("price_cents") or 0)
        payable = bool(t.get("payable"))
        per = (cents / months / 100.0) if months else 0
        full = monthly * months
        save = int(round((full - cents) * 100.0 / full)) if months > 1 and full > 0 else 0
        if not payable:
            badge = '<span class="pill" style="margin-left:8px">ask us about this period</span>'
        elif months > 1 and save >= 1:
            badge = f'<span class="pill pill--ok" style="margin-left:8px">save {save}%</span>'
        else:
            badge = ""
        disabled = "" if (payable and user) else " disabled"
        note = "Pay in crypto" if payable else "Contact us for this period"
        rows.append(f"""<div class="dl-card" data-testid="fplus-tier" data-tier="{esc(t.get('id'))}">
  <div class="dl-os">{icon('star')} {months} month{"" if months == 1 else "s"}{badge}</div>
  <div class="dl-label">{_money(cents)}</div>
  <div class="dl-file">${per:0.2f} per month — {esc(note)}</div>
  <div class="dl-row"><span>F+ for the launcher, the site and the game</span><span>{esc(t.get('id'))}</span></div>
  <button class="dl-btn" data-buy="{esc(t.get('id'))}"{disabled}>{icon('arrow-right')} {'Buy with crypto' if user else 'Sign in to buy'}</button>
</div>""")
    tiers_html = "".join(rows) or '<p class="sub">The payment service is not reachable right now. Try again in a minute.</p>'
    status_html = _fplus_status_bits(status) if user else "Sign in to see your membership and buy."
    cta_html = ('<a class="btn btn--primary" href="/account">Your account</a>' if user
                else '<a class="btn btn--primary" href="/login?next=/fplus">Sign in</a>')
    body = f"""<main id="main">
<section class="page-head"><div class="wrap">
  <span class="eyebrow">F+ membership</span>
  <h1 class="h2" style="margin-top:14px">Every cosmetic. One account. From {_money(monthly)} a month.</h1>
  <p class="sub" style="margin-top:14px;max-width:640px">F+ unlocks every cosmetic in the launcher and carries the
  same membership into the game. Coin purchases, owned items and your membership are stored on your F Launcher
  account, so signing in anywhere shows the same thing.</p>
  <p class="sub" style="margin-top:10px;max-width:640px">One month is <b>{_money(monthly)}</b>. Three, six and twelve
  months cost less per month than paying month by month - the badge on each card is the real saving against
  {_money(monthly)} a month.</p>
  <p class="sub" id="fplusStatus" style="margin-top:10px">{status_html}</p>
</div></section>
<section class="sec" style="padding-top:34px"><div class="wrap">
  <div class="dl-grid">{tiers_html}</div>
  <div class="dl-req" style="margin-top:22px">
    <h3 class="h3">How payment works</h3>
    <ul class="checks">
      <li>{icon('check')}<span>Paid in crypto through NOWPayments — you pick the coin on their checkout page.</span></li>
      <li>{icon('check')}<span>The membership is added the moment the network confirms the payment, not when you close the tab.</span></li>
      <li>{icon('check')}<span>Renewing early adds to the end of the current period instead of replacing it.</span></li>
    </ul>
    {minimum_note}
    {cta_html}
  </div>
</div></section>
{cta(c)}
</main>
<script>
(function () {{
  var status = document.getElementById('fplusStatus');
  document.querySelectorAll('[data-buy]').forEach(function (btn) {{
    btn.addEventListener('click', function () {{
      btn.disabled = true;
      var old = btn.innerHTML;
      btn.textContent = 'Opening checkout…';
      fetch('/api/fplus/checkout', {{
        method: 'POST', headers: {{ 'content-type': 'application/json' }},
        body: JSON.stringify({{ tier: btn.getAttribute('data-buy') }})
      }}).then(function (r) {{ return r.json().then(function (j) {{ return [r.status, j]; }}); }})
        .then(function (pair) {{
          var code = pair[0], data = pair[1];
          if (code === 200 && data.invoice_url) {{ window.location.href = data.invoice_url; return; }}
          btn.disabled = false; btn.innerHTML = old;
          if (code === 401) {{ window.location.href = '/login?next=/fplus'; return; }}
          if (status) status.textContent = data.error || 'That did not work. Try again.';
        }}).catch(function () {{ btn.disabled = false; btn.innerHTML = old; }});
    }});
  }});
}})();
</script>"""
    return (head(c, "F+ membership — every cosmetic, from $2.99/month — " + s["name"],
                 "F+ unlocks every cosmetic in F Launcher and carries into the game. One account, paid in crypto.",
                 path="/fplus") + header(c, "/fplus", user=user) + body + footer(c))


def fplus_success(c, user=None):
    s = c["site"]
    body = f"""<main id="main"><section class="sec"><div class="wrap" style="max-width:640px">
  <h1 class="h2">Payment received</h1>
  <p class="sub" style="margin-top:14px">Your F+ membership is added as soon as the network confirms the transfer —
  usually under a minute. Open the launcher, or reload your account page, to see it.</p>
  <p class="sub" style="margin-top:10px" id="fplusStatus">Checking…</p>
  <div style="margin-top:20px;display:flex;gap:10px;flex-wrap:wrap">
    <a class="btn btn--primary" href="/account">Your account</a>
    <a class="btn" href="/download">Download the launcher</a>
  </div>
</div></section></main>
<script>
(function () {{
  function poll(n) {{
    fetch('/api/account/overview', {{ headers: {{ accept: 'application/json' }} }})
      .then(function (r) {{ return r.ok ? r.json() : null; }})
      .then(function (data) {{
        var fplus = (data && data.fplus) || {{}};
        var el = document.getElementById('fplusStatus');
        if (fplus.active) {{ el.textContent = 'F+ is active on your account. Nothing else to do.'; return; }}
        if (n > 0) {{ setTimeout(function () {{ poll(n - 1); }}, 5000); }}
        else if (el) {{ el.textContent = 'Still confirming. Crypto confirmations can take a few minutes.'; }}
      }}).catch(function () {{}});
  }}
  poll(24);
}})();
</script>"""
    return (head(c, "Payment received — " + s["name"], "Your F+ payment is being confirmed.",
                 path="/fplus/success", noindex=True) + header(c, "/fplus", user=user) + body + footer(c))


def store_page(c, user=None, items=None, state=None):
    s = c["site"]
    state = state or {}
    owned = set(state.get("owned") or [])
    equipped = state.get("equipped") or {}
    coins = int(state.get("coins") or 0)
    items = items or []

    groups = {}
    for it in items:
        groups.setdefault(it.get("category") or "items", []).append(it)

    cards = []
    for cat in sorted(groups):
        for it in groups[cat]:
            item_id = it.get("item_id") or it.get("id")
            price = int(it.get("price_coins") or 0)
            is_owned = item_id in owned
            if is_owned:
                action = '<span class="pill pill--ok">Owned</span>'
            elif not user:
                action = '<a class="dl-btn" href="/login?next=/store">Sign in to buy</a>'
            else:
                action = (f'<button class="dl-btn" data-buy="{esc(item_id)}" data-price="{price}">'
                          f'{icon("arrow-right")} Buy for {price:,} F Coins</button>')
            worn = " · equipped" if item_id in equipped.values() else ""
            cards.append(f"""<div class="dl-card" data-testid="store-item" data-item="{esc(item_id)}">
  <div class="dl-os">{icon('star')} {esc(cat)}{worn}</div>
  <div class="dl-label">{esc(it.get('name') or item_id)}</div>
  <div class="dl-file">{price:,} F Coins{'' if price else ' · free'}</div>
  <div class="dl-row"><span>{esc(it.get('item_id') or '')}</span><span>{'limited' if it.get('limited') else 'in store'}</span></div>
  {action}
</div>""")

    grid = "".join(cards) or '<p class="sub">The catalogue could not be loaded. Reload in a moment.</p>'
    wallet = (f"You have <strong>{coins:,} F Coins</strong>." if user else "Sign in to see your coins and buy items.")
    body = f"""<main id="main">
<section class="page-head"><div class="wrap">
  <span class="eyebrow">Store</span>
  <h1 class="h2" style="margin-top:14px">Cosmetics, owned by your account</h1>
  <p class="sub" style="margin-top:14px;max-width:640px">Buy with F Coins. What you own is stored on your F Launcher
  account, so it is on every PC you sign in on — and the same items appear in the launcher's wardrobe.</p>
  <p class="sub" id="wallet" style="margin-top:10px">{wallet}</p>
</div></section>
<section class="sec" style="padding-top:34px"><div class="wrap">
  <div class="dl-grid">{grid}</div>
</div></section>
{cta(c)}
</main>
<script>
(function () {{
  var wallet = document.getElementById('wallet');
  document.querySelectorAll('[data-buy]').forEach(function (btn) {{
    btn.addEventListener('click', function () {{
      if (!confirm('Spend ' + btn.getAttribute('data-price') + ' F Coins on this item?')) return;
      btn.disabled = true;
      fetch('/api/store/buy', {{
        method: 'POST', headers: {{ 'content-type': 'application/json' }},
        body: JSON.stringify({{ item_id: btn.getAttribute('data-buy') }})
      }}).then(function (r) {{ return r.json().then(function (j) {{ return [r.status, j]; }}); }})
        .then(function (pair) {{
          var code = pair[0], data = pair[1];
          if (code === 200) {{ window.location.reload(); return; }}
          btn.disabled = false;
          if (wallet) wallet.textContent = data.error || 'That purchase was refused.';
        }}).catch(function () {{ btn.disabled = false; }});
    }});
  }});
}})();
</script>"""
    return (head(c, "Store — " + s["name"], "Buy cosmetics with F Coins. Owned by your account, not your PC.",
                 path="/store") + header(c, "/store", user=user) + body + footer(c))
