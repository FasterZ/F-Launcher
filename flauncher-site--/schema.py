"""
Field schema for the admin dashboard.

The dashboard renders every editor from this file, and the API validates saves
against it, so adding a field here is enough to make it editable.
"""

ICONS = ["cursor", "cube", "shirt", "chat", "server", "compass", "wrench", "bolt",
         "sliders", "heart", "download", "user", "monitor", "lock", "search", "ar"]

LOADER_ICONS = ["vanilla", "fabric", "forge", "neoforge", "quilt", "modrinth", "curseforge"]


def f(k, label, type="text", **kw):
    d = {"k": k, "label": label, "type": type}
    d.update(kw)
    return d


def link(k, label):
    return {"k": k, "label": label, "type": "link"}


def strings(k, label, hint=None):
    return f(k, label, "strings", hint=hint or "One per line")


def _page_fields(key, support=False):
    fs = [
        f(key + ".eyebrow", "Eyebrow"),
        f(key + ".title", "Page title"),
        f(key + ".intro", "Intro paragraph", "textarea", rows=3),
        f(key + ".updated", "Last updated"),
        f(key + ".short", "One-line summary (used on the other pages' link cards)"),
    ]
    if support:
        fs += [
            f(key + ".email", "Support email"),
            f(key + ".emailNote", "Note under the email", "textarea", rows=2),
            f(key + ".cards", "Contact cards", "list", item="card", fields=[
                f("icon", "Icon", "select", options=ICONS),
                f("title", "Label"), f("value", "Value"), f("note", "Note", "textarea", rows=2),
                f("href", "Link (optional, e.g. mailto:support@flauncher.site)"),
            ]),
        ]
    fs.insert(4, f(key + ".highlights", "Highlight cards (top of the page)", "list", item="card", fields=[
        f("icon", "Icon", "select", options=ICONS),
        f("title", "Title"), f("note", "One-line note", "textarea", rows=2)]))
    fs.append(f(key + ".sections", "Sections", "list", item="section", fields=[
        f("heading", "Heading"), f("body", "Body text", "textarea", rows=12)]))
    return fs


PAGE_SECTIONS = ["hero", "loaders", "features", "ingame", "rust", "smallthings",
                 "servers", "partners", "news", "changelog", "faq", "cta"]

SCHEMA = [
    {
        "key": "layout", "label": "Page layout", "icon": "grid",
        "hint": "Reorder the home page or hide a whole section. Hidden sections keep their content, they just stop rendering.",
        "groups": [
            {"title": "Home page sections", "fields": [
                f("sections", "Sections, top to bottom", "list", item="section", fields=[
                    f("key", "Section", "select", options=PAGE_SECTIONS),
                    f("visible", "Show on the page", "bool")]),
            ]},
        ],
    },
    {
        "key": "site", "label": "Site & header", "icon": "monitor",
        "hint": "Brand, browser title, accent colour, navigation and the header buttons.",
        "groups": [
            {"title": "SEO & metadata", "fields": [
                f("url", "Canonical site URL", hint="Used for canonical tags, Open Graph and the sitemap"),
                f("keywords", "Meta keywords", "textarea", rows=2),
                f("ogImage", "Social share image (1200×630)"),
                f("twitter", "X / Twitter handle"),
                f("verification", "Google Search Console verification code"),
            ]},
            {"title": "Identity", "fields": [
                f("name", "Site name"),
                f("title", "Browser / SEO title", "textarea", rows=2),
                f("description", "Meta description", "textarea", rows=3),
                f("accent", "Accent colour", "color"),
                f("defaultTheme", "Default theme", "select", options=["dark", "light"]),
            ]},
            {"title": "Navigation", "fields": [
                f("nav", "Nav links", "list", item="link", fields=[
                    f("label", "Label"), f("href", "URL")]),
                f("navExtra", "Mobile menu extras", "list", item="link", fields=[
                    f("label", "Label"), f("href", "URL")]),
            ]},
            {"title": "Header buttons", "fields": [
                f("headerCta.enabled", "Show main button", "bool"),
                link("headerCta", "Main button"),
                f("signin.enabled", "Show secondary header button", "bool"),
                link("signin", "Secondary button"),
            ]},
        ],
    },
    {
        "key": "hero", "label": "Hero", "icon": "cursor",
        "hint": "The first screen. Title lines are stacked, first line on top.",
        "groups": [
            {"title": "Copy", "fields": [
                strings("title", "Title lines (uppercase)"),
                f("lede", "Paragraph", "textarea", rows=3),
                link("primary", "Primary button"),
            ]},
            {"title": "Artwork", "fields": [
                f("image", "Character image (transparent PNG/WebP works best)", "image"),
                f("imageAlt", "Image alt text"),
            ]},
            {"title": "Bottom strip", "fields": [
                f("footLeft", "Left text (inline HTML allowed)", "html"),
                f("footLinks", "Left links", "list", item="link", fields=[f("label", "Label"), f("href", "URL")]),
                f("footRight", "Right text (inline HTML allowed)", "html"),
            ]},
        ],
    },
    {
        "key": "loaders", "label": "Loader strip", "icon": "cube",
        "hint": "The row of loaders and libraries the launcher supports.",
        "groups": [
            {"title": "Strip", "fields": [
                f("label", "Label above the icons"),
                f("items", "Items", "list", item="loader", fields=[
                    f("name", "Name"), f("icon", "Icon", "select", options=LOADER_ICONS)]),
            ]},
        ],
    },
    {
        "key": "features", "label": "Feature tabs", "icon": "sliders",
        "hint": "The tabbed showcase, the launcher mock-up inside it, and the animated stat band.",
        "groups": [
            {"title": "Section head", "fields": [f("title", "Title"), f("sub", "Subtitle", "textarea", rows=2)]},
            {"title": "Tabs", "fields": [
                f("tabs", "Tabs", "list", item="tab", addLabel="Add tab", fields=[
                    f("id", "ID (slug)"),
                    f("label", "Tab label"),
                    f("sub", "Tab subtitle"),
                    f("icon", "Icon", "select", options=ICONS),
                    f("h", "Panel heading", "textarea", rows=2),
                    f("p", "Panel paragraph", "textarea", rows=3),
                    strings("checks", "Checklist"),
                    strings("chips", "Chips"),
                    f("mock.tag", "Mock: tag"),
                    f("mock.title", "Mock: title"),
                    f("mock.meta", "Mock: meta line"),
                    f("mock.action", "Mock: button"),
                ]),
            ]},
            {"title": "Launcher mock-up", "fields": [
                f("mock.search", "Search placeholder"),
                f("mock.instanceName", "Account pill label"),
                f("mock.instances", "Instance cards", "list", item="instance", fields=[
                    f("name", "Name"), f("meta", "Meta")]),
                f("mock.quickJoinTitle", "Quick join heading"),
                f("mock.quickJoin", "Quick join servers", "list", item="server", fields=[
                    f("name", "Name"), f("meta", "Meta")]),
            ]},
            {"title": "Stats band", "fields": [
                f("stats", "Stats", "list", item="stat", fields=[
                    f("value", "Number", "number"), f("suffix", "Suffix"), f("label", "Label")]),
            ]},
        ],
    },
    {
        "key": "ingame", "label": "In game", "icon": "server",
        "hint": "The screenshots section with the HUD and mod-menu overlays.",
        "groups": [
            {"title": "Copy", "fields": [
                f("eyebrow", "Eyebrow"), f("title", "Title", "textarea", rows=2),
                f("text", "Paragraph", "textarea", rows=3), strings("chips", "Chips"),
                f("image", "Screenshot", "image"),
            ]},
            {"title": "Overlay panel", "fields": [
                f("mainPanel.title", "Panel title"), f("mainPanel.meta", "Panel meta"),
                f("mainPanel.items", "Rows", "list", item="row", fields=[
                    f("name", "Name"), f("state", "State (ON / OFF)")]),
            ]},
            {"title": "Captions", "fields": [strings("captions", "Captions under the small shots")]},
        ],
    },
    {
        "key": "rust", "label": "Rust core", "icon": "bolt",
        "hint": "The two-column experimental feature.",
        "groups": [
            {"title": "Copy", "fields": [
                f("badgeNew", "Badge (new)"), f("badge", "Badge (state)"),
                f("title", "Title (HTML allowed, use <br>)", "textarea", rows=2),
                f("text", "Paragraph", "textarea", rows=4),
                link("primary", "Primary button"), link("secondary", "Secondary button"),
                f("fine", "Fine print", "textarea", rows=2),
            ]},
            {"title": "Cards", "fields": [
                f("cards", "Cards", "list", item="card", fields=[
                    f("title", "Title"), f("text", "Text", "textarea", rows=3)]),
            ]},
        ],
    },
    {
        "key": "smallthings", "label": "Small things", "icon": "heart",
        "hint": "The six-up feature grid.",
        "groups": [
            {"title": "Grid", "fields": [
                f("title", "Title"),
                f("items", "Cards", "list", item="card", fields=[
                    f("icon", "Icon", "select", options=ICONS),
                    f("title", "Title"), f("text", "Text", "textarea", rows=3)]),
            ]},
        ],
    },
    {
        "key": "servers", "label": "Servers", "icon": "compass",
        "hint": "Server cards with copy-to-clipboard addresses.",
        "groups": [
            {"title": "Section", "fields": [f("eyebrow", "Eyebrow"), f("title", "Title")]},
            {"title": "Servers", "fields": [
                f("items", "Server cards", "list", item="server", fields=[
                    f("name", "Name"), f("initials", "Avatar initials (2 chars)"),
                    f("color", "Avatar colour", "color"),
                    f("playing", "Players online"), f("version", "Version"),
                    f("desc", "Description", "textarea", rows=3),
                    strings("tags", "Tags"),
                    f("ip", "Server address"),
                ]),
            ]},
        ],
    },
    {
        "key": "partners", "label": "Partners", "icon": "user",
        "hint": "The partner programme card.",
        "groups": [
            {"title": "Section", "fields": [
                f("eyebrow", "Eyebrow"), f("title", "Title"),
                f("linkLabel", "Link label"), f("linkHref", "Link URL"),
            ]},
            {"title": "Card", "fields": [
                f("card.kicker", "Kicker"), f("card.name", "Name"),
                f("card.title", "Headline", "textarea", rows=2),
                f("card.text", "Text", "textarea", rows=4),
                strings("card.chips", "Chips"),
                link("card.primary", "Primary button"), link("card.secondary", "Secondary button"),
            ]},
        ],
    },
    {
        "key": "news", "label": "News", "icon": "chat",
        "hint": "Blog posts. Published posts get their own page at /news/<slug>.",
        "groups": [
            {"title": "Section", "fields": [f("title", "Title"), f("linkLabel", "Link label")]},
            {"title": "Posts", "fields": [
                f("items", "Posts", "list", item="post", addLabel="Add post", fields=[
                    f("title", "Title", "textarea", rows=2),
                    f("slug", "Slug (URL)"),
                    f("category", "Category"),
                    f("date", "Date", "date"),
                    f("cover", "Cover image", "image"),
                    f("excerpt", "Excerpt", "textarea", rows=2),
                    f("body", "Body (blank line = new paragraph)", "textarea", rows=10),
                    f("featured", "Feature on the news page", "bool"),
                    f("published", "Published", "bool"),
                ]),
            ]},
        ],
    },
    {
        "key": "changelog", "label": "Changelog", "icon": "wrench",
        "hint": "Release notes band.",
        "groups": [
            {"title": "Head", "fields": [
                f("titleA", "Title line 1"), f("titleB", "Title line 2 (muted)"),
                f("text", "Text", "textarea", rows=3), link("button", "Button"),
            ]},
            {"title": "Releases", "fields": [
                f("entries", "Releases", "list", item="release", fields=[
                    f("date", "Date label"), f("title", "Title"),
                    f("version", "Version chip"), f("text", "Notes", "textarea", rows=3)]),
            ]},
        ],
    },
    {
        "key": "faq", "label": "FAQ", "icon": "search",
        "hint": "Questions and the help card beside them.",
        "groups": [
            {"title": "Head", "fields": [
                f("badge", "Badge"), f("title", "Title"),
                f("sub", "Subtitle", "textarea", rows=2),
            ]},
            {"title": "Help card", "fields": [
                f("help.title", "Title"), f("help.text", "Text", "textarea", rows=3),
                link("help.primary", "Primary button"), link("help.secondary", "Secondary button"),
            ]},
            {"title": "Questions", "fields": [
                f("items", "Questions", "list", item="faq", fields=[
                    f("q", "Question", "textarea", rows=2),
                    f("a", "Answer", "textarea", rows=4)]),
            ]},
        ],
    },
    {
        "key": "cta", "label": "Final CTA", "icon": "download",
        "hint": "The last call to action before the footer.",
        "groups": [
            {"title": "Block", "fields": [
                f("title", "Title"), f("sub", "Subtitle"),
                link("primary", "Primary button"), link("secondary", "Secondary button"),
            ]},
        ],
    },
    {
        "key": "download", "label": "Download page", "icon": "lock",
        "hint": "The /download page: platform builds and requirements.",
        "groups": [
            {"title": "Head", "fields": [
                f("title", "Title"), f("sub", "Subtitle", "textarea", rows=3)]},
            {"title": "Builds", "fields": [
                f("platforms", "Builds", "list", item="build", fields=[
                    f("os", "OS"), f("label", "Label"), f("file", "File name"),
                    f("size", "Size"), f("href", "Download URL"),
                    f("note", "Note"), f("primary", "Highlight as recommended", "bool")]),
            ]},
            {"title": "Requirements", "fields": [
                f("requirementsTitle", "Heading"), strings("requirements", "Requirement lines")]},
        ],
    },
    {
        "key": "footer", "label": "Footer", "icon": "ar",
        "hint": "Footer brand line, link columns, socials and legal text.",
        "groups": [
            {"title": "Brand", "fields": [
                f("eyebrow", "Eyebrow"), f("word", "Word mark (HTML allowed)", "textarea", rows=3)]},
            {"title": "Columns", "fields": [
                f("columns", "Link columns", "list", item="column", fields=[
                    f("title", "Column title"),
                    f("links", "Links", "list", item="link", fields=[f("label", "Label"), f("href", "URL")]),
                ]),
            ]},
            {"title": "Socials & legal", "fields": [
                f("socials", "Social buttons", "list", item="social", fields=[
                    f("label", "Label"), f("icon", "Icon", "select", options=["discord", "youtube"]), f("href", "URL")]),
                f("legal", "Legal line", "textarea", rows=2),
                f("bottomLinks", "Bottom links", "list", item="link", fields=[f("label", "Label"), f("href", "URL")]),
            ]},
        ],
    },
    {
        "key": "pages", "label": "Legal & support", "icon": "lock",
        "hint": "The four info pages at /terms, /privacy, /security and /support. Blank lines split paragraphs, "
                "lines starting with \"- \" become bullets.",
        "groups": [
            {"title": "Terms of Service  (/terms)", "fields": _page_fields("terms")},
            {"title": "Privacy Policy  (/privacy)", "fields": _page_fields("privacy")},
            {"title": "Security  (/security)", "fields": _page_fields("security")},
            {"title": "Support  (/support)", "fields": _page_fields("support", support=True)},
        ],
    },
]

SECTION_BY_KEY = {s["key"]: s for s in SCHEMA}
