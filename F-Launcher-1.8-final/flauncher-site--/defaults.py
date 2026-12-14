import copy

from content_pages import PAGES

"""
F Launcher — default content.

Everything the public site shows lives in this document. The admin dashboard
writes a copy to data/site.json, so these values are only used the first time
the site runs (and when an admin hits "Reset content").
"""

DEFAULTS = {
    "layout": {
        "sections": [
            {"key": "hero", "visible": True},
            {"key": "loaders", "visible": True},
            {"key": "features", "visible": True},
            {"key": "ingame", "visible": True},
            {"key": "rust", "visible": True},
            {"key": "smallthings", "visible": True},
            {"key": "servers", "visible": True},
            {"key": "partners", "visible": True},
            {"key": "news", "visible": True},
            {"key": "changelog", "visible": True},
            {"key": "faq", "visible": True},
            {"key": "cta", "visible": True},
        ]
    },

    "site": {
        "name": "F Launcher",
        "title": "F Launcher — Free Minecraft Launcher for Windows & Linux",
        "description": "Free Minecraft launcher for Windows and Linux. All versions, Fabric, Forge, NeoForge, Modrinth & CurseForge mods, HUD mods and free server hosting.",
        "url": "https://www.flauncher.site",
        "keywords": "F Launcher, free Minecraft launcher, Minecraft launcher, Fabric, Forge, NeoForge, Quilt, Modrinth, CurseForge, mod launcher, Minecraft server hosting, HUD mods",
        "ogImage": "/static/img/og-home.png",
        "twitter": "@flauncher",
        "verification": "",
        "accent": "#1f6bff",
        "defaultTheme": "dark",
        "nav": [
            {"label": "Features", "href": "/#features"},
            {"label": "In game", "href": "/#ingame"},
            {"label": "Servers", "href": "/#servers"},
            {"label": "Changes", "href": "/#changelog"},
            {"label": "Support", "href": "/support"},
        ],
        "navExtra": [
            {"label": "News", "href": "/news"},
            {"label": "Download", "href": "/download"},
        ],
        "headerCta": {"label": "Download", "href": "/download", "enabled": True},
        "signin": {"label": "Sign in", "href": "/login", "enabled": True},
    },

    "hero": {
        "title": ["THE BEST FREE", "MINECRAFT", "LAUNCHER."],
        "lede": "Play every Minecraft version with Fabric, Forge, NeoForge and Quilt, plus Modrinth & CurseForge mods, in-game HUD mods, friends and free server hosting in one fast app.",
        "primary": {"label": "Download", "href": "/download"},
        "image": "/static/img/hero.webp",
        "imageAlt": "F Launcher mascot: a blocky character with a carved pumpkin helm, green cloak and diamond sword",
        "footLeft": "MC <b>1.8, 1.12, 1.16 to 26.3</b>",
        "footLinks": [
            {"label": "Explore features", "href": "/#features"},
            {"label": "Rust core", "href": "/#rust"},
        ],
        "footRight": "<b>100+</b> Minecraft versions · <b>5</b> mod loaders · Free forever",
    },

    "loaders": {
        "label": "Works with the loaders and libraries you already use",
        "items": [
            {"name": "Vanilla", "icon": "vanilla"},
            {"name": "Fabric", "icon": "fabric"},
            {"name": "Forge", "icon": "forge"},
            {"name": "NeoForge", "icon": "neoforge"},
            {"name": "Quilt", "icon": "quilt"},
            {"name": "Modrinth", "icon": "modrinth"},
            {"name": "CurseForge", "icon": "curseforge"},
        ],
    },

    "features": {
        "title": "One launcher. Everything you play.",
        "sub": "Instances, mods, skins, friends and servers in the same window, made to stay out of your way.",
        "tabs": [
            {
                "id": "play", "label": "Play", "sub": "Instances in one click", "icon": "cursor",
                "h": "Every version, every loader, one click to play.",
                "p": "Make an instance for any Minecraft release or snapshot with Vanilla, Fabric, Forge, NeoForge or Quilt. F Launcher installs the loader and the right Java for you.",
                "checks": [
                    "From the classic 1.x line to the newest 26.x releases",
                    "Java 8, 17, 21 and 25 installed automatically",
                    "Import instances from other launchers",
                ],
                "chips": ["100+ versions", "5 loaders", "Instant import"],
                "mock": {"tag": "FABRIC 1.21.4", "title": "26.2 Fabric", "meta": "4 mods · 1.21.4 · Ready to play", "action": "LAUNCH"},
            },
            {
                "id": "discover", "label": "Discover", "sub": "Mods and modpacks", "icon": "cube",
                "h": "Find a mod. Install it. Go play.",
                "p": "Discover searches Modrinth and CurseForge at the same time, so you never tab out to a browser to grab a dependency again.",
                "checks": [
                    "Modrinth and CurseForge searched together",
                    "Dependencies offered before you install",
                    "Update checks for every mod you run",
                ],
                "chips": ["40k+ mods", "Modpacks", "Auto-updates"],
                "mock": {"tag": "MODRINTH + CURSEFORGE", "title": "Sodium 0.6.13", "meta": "48M downloads · Fabric 1.21.4 · Free", "action": "INSTALL"},
            },
            {
                "id": "skins", "label": "Skins", "sub": "Your skin, everywhere", "icon": "shirt",
                "h": "One skin. Every instance.",
                "p": "Upload a skin once and every instance wears it, on every server you join. No more dropping files into a dozen mod folders.",
                "checks": [
                    "Upload a skin and wear it everywhere",
                    "HD skins, slim or classic models",
                    "Synced to your account, not a folder",
                ],
                "chips": ["HD skins", "Slim + classic", "Cloud sync"],
                "mock": {"tag": "SKIN LOCKER", "title": "Your skin", "meta": "HD · Classic model · Synced", "action": "APPLY"},
            },
            {
                "id": "relay", "label": "Relay", "sub": "Friends and chat", "icon": "chat",
                "h": "Your friends, one click away.",
                "p": "See who is online and where they are playing, then join them without asking for an IP. Voice and text live in the same window as the game.",
                "checks": [
                    "See where friends are playing right now",
                    "Voice and text without leaving the launcher",
                    "Join a friend’s server straight from chat",
                ],
                "chips": ["Voice", "Group chat", "Presence"],
                "mock": {"tag": "RELAY · 12 ONLINE", "title": "Friends", "meta": "3 playing on CubeCraft", "action": "JOIN"},
            },
            {
                "id": "hosting", "label": "Hosting", "sub": "Free servers", "icon": "server",
                "h": "A server that is already running.",
                "p": "Turn any instance into a world your friends can join. F Launcher keeps it online, backs it up and updates it while you sleep.",
                "checks": [
                    "Free server for your friend group",
                    "One click from an instance to a live server",
                    "Automatic backups and version updates",
                ],
                "chips": ["Free", "24/7", "Auto-backups"],
                "mock": {"tag": "FREE HOSTING", "title": "SMP 1.21.4", "meta": "8 players · Online 6d 14h", "action": "START"},
            },
            {
                "id": "servers", "label": "Servers", "sub": "Find a place to play", "icon": "compass",
                "h": "Somewhere to play, tonight.",
                "p": "A curated list of servers with live player counts, filtered by version, tags and region, saved to your favourites.",
                "checks": [
                    "Curated servers with live player counts",
                    "Filter by version, tags and region",
                    "Save favourites and join in one click",
                ],
                "chips": ["Live counts", "Filters", "Favourites"],
                "mock": {"tag": "SERVERS · 8,412 ONLINE", "title": "CubeCraft", "meta": "547 playing · 1.20+ · Minigames", "action": "PLAY"},
            },
        ],
        "mock": {
            "search": "Search anything…",
            "instanceName": "F Launcher",
            "instances": [
                {"name": "26.2 Fabric", "meta": "1.21.4"},
                {"name": "All the Mods 10", "meta": "NeoForge"},
                {"name": "1.8.9 PvP", "meta": "Forge"},
                {"name": "Vanilla Snap", "meta": "26w44a"},
            ],
            "quickJoinTitle": "QUICK JOIN",
            "quickJoin": [
                {"name": "CubeCraft", "meta": "547 playing"},
                {"name": "Wynncraft", "meta": "1,329 playing"},
                {"name": "PikaNetwork", "meta": "998 playing"},
                {"name": "ManaCube", "meta": "1,138 playing"},
                {"name": "Jartex", "meta": "585 playing"},
                {"name": "CWR Esports", "meta": "72 playing"},
            ],
        },
        "stats": [
            {"value": 100, "suffix": "+", "label": "Minecraft versions"},
            {"value": 40, "suffix": "k+", "label": "mods and modpacks"},
            {"value": 5, "suffix": "", "label": "mod loaders, one app"},
            {"value": 2, "suffix": "", "label": "platforms, Windows and Linux"},
        ],
    },

    "ingame": {
        "eyebrow": "In game",
        "title": "F Launcher comes into the game with you.",
        "text": "Press a key in game for HUD mods and settings. Move a widget, flip a mod on or off, or turn on keystrokes without alt-tabbing out of the match.",
        "chips": ["Keystrokes", "CPS and FPS", "Coordinates", "Armour status", "Potion timers", "Zoom"],
        "image": "/static/img/landscape.webp",
        "captions": [
            "Place HUD widgets anywhere on screen.",
            "Turn mods on and off without leaving the server.",
        ],
        "mainPanel": {
            "title": "MODS",
            "meta": "3 enabled",
            "items": [
                {"name": "Sodium", "state": "ON"},
                {"name": "Lithium", "state": "ON"},
                {"name": "Iris", "state": "ON"},
                {"name": "Zoom", "state": "ON"},
                {"name": "Keystrokes", "state": "OFF"},
                {"name": "CPS", "state": "OFF"},
            ],
        },
    },

    "rust": {
        "badgeNew": "New",
        "badge": "Experimental",
        "title": "The F Launcher core,<br>rebuilt in Rust.",
        "text": "The launcher, updater and in-game HUD now ship as a single Rust binary. No bundled runtime to install, a cold start under a second, and the same instances, mods and settings you already have.",
        "primary": {"label": "Meet the Rust core", "href": "/download"},
        "secondary": {"label": "Report a bug", "href": "/#faq"},
        "fine": "Built on the work of the open-source Rust ecosystem. Thank you to everyone who filed a bug.",
        "cards": [
            {"title": "Rebuilt in Rust", "text": "An engine written from the ground up in Rust: no Java needed to open the launcher, and it starts fast on old laptops too."},
            {"title": "Everything in one process", "text": "The HUD and its editor, Relay chat, the music player and the F Launcher menus share the same window."},
            {"title": "Experimental", "text": "Still rough in places. Found a bug? Tell us on Discord and we fix it."},
        ],
    },

    "smallthings": {
        "title": "Small things that add up.",
        "items": [
            {"icon": "wrench", "title": "Crash fixes", "text": "When the game crashes, F Launcher reads the log, finds the cause and offers a fix you can apply in one click."},
            {"icon": "bolt", "title": "Fast by default", "text": "Fabric instances start with Sodium and friends, so frames stay high without any setup."},
            {"icon": "sliders", "title": "HUD mods in game", "text": "Keystrokes, CPS, FPS, coordinates, armour status and more, placed where you want them."},
            {"icon": "shirt", "title": "Skins, not folders", "text": "Upload a skin once and every instance wears it. HD skins, slim or classic, synced to your account."},
            {"icon": "chat", "title": "Voice and chat", "text": "Talk to friends from the launcher or in game, and see where they are playing."},
            {"icon": "heart", "title": "Free for everyone", "text": "Every launcher feature is free: no paywalls, no ads, no locked settings. Just download and play."},
        ],
    },

    "servers": {
        "eyebrow": "Servers",
        "title": "Somewhere to play, tonight.",
        "items": [
            {"name": "CWR Esports", "initials": "CW", "color": "#b3282d", "playing": "72", "version": "1.20+", "desc": "Massive Economy SMP with player shops, spawners, Lifesteal PvP and competitive Practice duels.", "tags": ["Economy", "Lifesteal", "Practice"], "ip": "mc.cwresports.lk"},
            {"name": "CubeCraft", "initials": "CC", "color": "#2f9e44", "playing": "547", "version": "1.20+", "desc": "Eggwars, SkyWars, Parkour and seasonal minigames.", "tags": ["Minigames"], "ip": "play.cubecraft.net"},
            {"name": "Wynncraft", "initials": "W", "color": "#5c4b8a", "playing": "1,329", "version": "1.12+", "desc": "A full MMORPG with quests, dungeons, classes and a huge custom map.", "tags": ["RPG"], "ip": "play.wynncraft.com"},
            {"name": "PikaNetwork", "initials": "PK", "color": "#c9821f", "playing": "998", "version": "1.8+", "desc": "Bed Wars, Practice, Skyblock and Factions.", "tags": ["Minigames", "PvP"], "ip": "play.pika-network.net"},
            {"name": "ManaCube", "initials": "MC", "color": "#2b6cb0", "playing": "1,138", "version": "1.8+", "desc": "Skyblock, Prison, Parkour and Survival.", "tags": ["Skyblock", "Prison"], "ip": "play.manacube.com"},
            {"name": "Jartex", "initials": "JX", "color": "#3a4a63", "playing": "585", "version": "1.8+", "desc": "Bed Wars, Practice, Skyblock and Prison.", "tags": ["Minigames", "PvP"], "ip": "play.jartexnetwork.com"},
        ],
    },

    "partners": {
    "eyebrow": "Partnership",
    "title": "The people we build with.",
    "linkLabel": "Apply for Partnership",
    "linkHref": "/partnership",
    "card": {
        "kicker": "Partnership",
        "name": "Server partners",
        "title": "Give players a server that is already warm.",
        "text": "Approved partners get a listing inside F Launcher and on this site, with a one-click join straight into a matching instance. Every application is read by a person, and an approved listing shows only the contact details the partner agreed to publish.",
        "chips": [
            "Ryzen nodes",
            "NVMe storage",
            "Always-on DDoS protection",
            "One-click join"
        ],
        "primary": {
            "label": "Apply for Partnership",
            "href": "/partnership"
        },
        "secondary": {
            "label": "How it works",
            "href": "/partnership"
        }
    }
},

    "partnership": {
    "eyebrow": "Partnership",
    "title": "Apply for Partnership",
    "lede": "Run a Minecraft server? Apply below and a person reads it - no form robot, no auto-approval. Approved servers appear on this site with the contact details you agree to publish, and get a listing inside F Launcher."
},

    "news": {
        "title": "What’s new",
        "linkLabel": "All news",
        "items": [
            {
                "slug": "rust-core-is-here",
                "title": "The Rust core is here: F Launcher rebuilt, free for everyone",
                "category": "Announcement",
                "date": "2026-11-08",
                "cover": "/static/img/news-1.webp",
                "excerpt": "Startup, updates and the in-game HUD now run on a single Rust binary, and every feature stays free.",
                "body": "Today we are shipping the biggest change to F Launcher since the first build.\n\nThe launcher, the updater and the in-game HUD now run as one Rust binary. That means no bundled Java runtime to install just to open the app, a cold start measured in milliseconds, and a single place where crashes and fixes are reported.\n\nNothing about your instances changes. Your worlds, mods, skins and settings stay where they are — the new core reads the same folders the old one did.\n\nIt is still experimental in a few places. If something looks wrong, tell us on Discord and we will fix it.",
                "published": True,
                "featured": True,
            },
            {
                "slug": "flauncher-7-launches-november-1",
                "title": "F Launcher 7 launches November 1",
                "category": "Announcement",
                "date": "2026-10-25",
                "cover": "/static/img/news-2.webp",
                "excerpt": "Every version, every loader, one window — with the HUD editor, Relay and free hosting out of the box.",
                "body": "F Launcher 7 lands on November 1 for Windows and Linux.\n\nThis release folds the HUD editor, Relay chat and free server hosting into the same window as your instances, so you can go from opening the launcher to being in a world with friends in a couple of clicks.\n\nAuto-update will move everyone over. Portable builds keep working as before.",
                "published": True,
                "featured": False,
            },
            {
                "slug": "invite-rewards-are-live",
                "title": "Invite rewards are live",
                "category": "Feature",
                "date": "2026-11-15",
                "cover": "/static/img/news-3.webp",
                "excerpt": "Bring a friend, both unlock the Founder tag, and you keep it permanently.",
                "body": "Invites are now tracked in your account.\n\nWhen a friend joins through your link and plays for an hour, you both unlock the Founder tag. It is not a subscription: once you have it, it never expires.\n\nYou can find your invite link in the account panel of the launcher.",
                "published": True,
                "featured": False,
            },
        ],
    },

    "changelog": {
    "titleA": "Always improving.",
    "titleB": "Always evolving.",
    "text": "Frequent updates shipped directly through auto-update, driven by player feedback and community bug reports.",
    "button": {
        "label": "View full changelog",
        "href": "/#changelog"
    },
    "entries": [
        {
            "date": "Nov 26, 2026",
            "title": "F Launcher 1.8.2",
            "version": "v1.8.2",
            "text": "The in-game wardrobe now lists the store's own cosmetics instead of the three sets of made-up options: 16 cloaks with their real artwork, 6 wings, 12 headwear, 10 auras and 6 held items - every option in the menu is something you can buy, and anything you own applies by its own name with its own colours. The invented options and the shoulder pet are gone, and an older wardrobe row now points at the closest item the store still sells, so the menu can never sit on an option the game does not have. Shoes, emotes, kill effects and the non-wing back items are still listed but have no renderer in game yet. Pack 4.3.0 ships client mod 4.1.0; installer, portable build and patch republished for 1.8.2."
        },
        {
            "date": "Nov 26, 2026",
            "title": "F Launcher 1.8.1",
            "version": "v1.8.1",
            "text": "A fresh install stops freezing. The 26 mod jars were written in one blocking step on the window thread, which is what produced the Not Responding window; that work now yields between files behind a progress line. What you equip in the launcher is written into the instance config the client reads, so it shows up in game. Mods you already have are recognised instead of offering Install again, motion blur is out of the pack, and every wardrobe item has its own 3D model."
        },
        {
            "date": "Nov 26, 2026",
            "title": "F Launcher 1.8.0",
            "version": "v1.8.0",
            "text": "The client ships as FLauncher 1.8 and the old build codename is gone. All 44 wardrobe items now render in their own colours - the model was being handed a database id it did not recognise, which is why six wings drew the same default pair. Capes and cloaks join the set using the client's ten real cape designs. Installer, portable build and patch republished for 1.8.0."
        },
        {
            "date": "Nov 26, 2026",
            "title": "F Launcher 1.7.5",
            "version": "v1.7.5",
            "text": "Black-screen repair. 1.7.4's renderer asked for /assets/... from a file:// page, so the module 404'd, React never mounted and the window stayed black with no error anywhere. The entry is relative again, and three gates now refuse a build or a patch that carries an absolute asset URL."
        },
        {
            "date": "Nov 26, 2026",
            "title": "F Launcher 1.7.4",
            "version": "v1.7.4",
            "text": "Updates are code-only again - 18.1 MB down to 2.3 MB - because claiming the client pack in the patch manifest would have let an update sweep the player's mods and theme away. New cosmetics bridge writes config/f-launcher.json, the file the in-game client actually reads, so an equipped cosmetic finally appears in game."
        },
    ]
},

    "faq": {
        "badge": "FAQ",
        "title": "Questions, answered.",
        "sub": "Everything you need to know about F Launcher, versions, mods, accounts and platforms.",
        "help": {
            "title": "Still have a question?",
            "text": "Reach the team and community on Discord, or browse common crash & account fixes.",
            "primary": {"label": "Ask on Discord", "href": "https://discord.gg/JJUwWnenRg"},
            "secondary": {"label": "Support hub", "href": "/support"},
        },
        "items": [
            {"q": "Is F Launcher free?", "a": "Yes. Download it and sign in with a Microsoft account, a free F Launcher account, or play offline. Every feature in the launcher is available without paying."},
            {"q": "Which Minecraft versions and mod loaders are supported?", "a": "Every release from the classic 1.x line up to the newest 26.x versions, plus snapshots, with Vanilla, Fabric, Forge, NeoForge or Quilt. F Launcher installs the right loader build for you."},
            {"q": "Do I need to install Java myself?", "a": "No. F Launcher finds the Java runtimes on your machine and installs the right one (8, 17, 21 or 25) for each Minecraft version."},
            {"q": "Where do mods and modpacks come from?", "a": "Discover searches Modrinth and CurseForge together. Dependencies are offered before you install, and F Launcher checks your mods for updates."},
            {"q": "Do I need an F Launcher account?", "a": "No. You can sign in with Microsoft or play offline. A free F Launcher account adds a synced skin locker plus Relay friends and chat."},
            {"q": "Which platforms does it run on?", "a": "Windows 10 and 11 (installer or portable) and Linux (AppImage or .deb), on 64-bit machines."},
            {"q": "What is the Rust core?", "a": "An experimental rebuild of the launcher, updater and in-game HUD as one Rust binary. It is free, still rough in places, and runs on 64-bit Windows for now."},
            {"q": "Can I import my old instances?", "a": "Yes. Point F Launcher at your .minecraft folder or another launcher’s directory and it copies the instance, mods and settings across."},
        ],
    },

    "cta": {
        "title": "Ready to play?",
        "sub": "Free on Windows and Linux. Set up in a minute.",
        "primary": {"label": "Download F Launcher", "href": "/download"},
        "secondary": {"label": "Explore features", "href": "/#features"},
    },

    "download": {
        "title": "Download F Launcher.",
        "sub": "Free on Windows 10 and 11, 64-bit. Installer and a portable build of 1.8.2, both ready to run; every download reports its exact size and checksum before it starts.",
        "platforms": [
            {"os": "Windows", "label": "Windows 10 and 11", "file": "F Launcher Setup 1.8.2.exe", "size": "97.6 MB", "href": "https://drive.usercontent.google.com/download?id=1TzkIEwNz1V94OsWVB-JF4g6c6H-A4kwu&export=download&confirm=t", "note": "Installer · recommended", "primary": True},
            {"os": "Windows", "label": "Windows (portable)", "file": "F Launcher Portable 1.8.2.exe", "size": "89.5 MB", "href": "https://drive.usercontent.google.com/download?id=1VPw0tcAMECszf9guDCbr1ylGy9wHDrXT&export=download&confirm=t", "note": "No installer, runs from a folder", "primary": False},
            {"os": "Windows", "label": "Already installed?", "file": "F Launcher Patch 1.8.2.zip", "size": "17.5 MB", "href": "https://drive.usercontent.google.com/download?id=19ak2oEHiQ60e8578UBFSO4yrrpCMRHfV&export=download&confirm=t", "note": "Code-only update — keeps your mods", "primary": False},
        ],
        "requirementsTitle": "What you need",
        "requirements": [
            "Windows 10 or 11, 64-bit",
            "4 GB of RAM (8 GB for large modpacks)",
            "A Microsoft account, a free F Launcher account, or offline mode",
        ],
    },

    "footer": {
        "eyebrow": "F Launcher · Minecraft launcher",
        "word": "The Best Free<br>Minecraft<br>Launcher.",
        "columns": [
            {
                "title": "F Launcher",
                "links": [
                    {"label": "Download", "href": "/download"},
                    {"label": "Features", "href": "/#features"},
                    {"label": "Rust core", "href": "/#rust"},
                    {"label": "HUD mods", "href": "/#ingame"},
                    {"label": "Servers", "href": "/#servers"},
                    {"label": "News", "href": "/news"},
                ],
            },
            {
                "title": "Community",
                "links": [
                    {"label": "Servers", "href": "/#servers"},
                    {"label": "Partnership", "href": "/partnership"},
                    {"label": "Changelog", "href": "/#changelog"},
                    {"label": "Community", "href": "/#features"},
                ],
            },
            {
                "title": "Legal",
                "links": [
                    {"label": "Terms of Service", "href": "/terms"},
                    {"label": "Privacy Policy", "href": "/privacy"},
                    {"label": "Security", "href": "/security"},
                    {"label": "Support", "href": "/support"},
                ],
            },
            {
                "title": "Stay connected",
                "links": [
                    {"label": "Support", "href": "/support"},
                    {"label": "FAQ", "href": "/#faq"},
                    {"label": "Discord ↗", "href": "https://discord.gg/JJUwWnenRg"},
                    {"label": "YouTube ↗", "href": "https://www.youtube.com/@FLauncher"},
                ],
            },
        ],
        "socials": [
            {"label": "Discord", "icon": "discord", "href": "https://discord.gg/JJUwWnenRg"},
            {"label": "YouTube", "icon": "youtube", "href": "https://www.youtube.com/@FLauncher"},
        ],
        "legal": "Not an official Minecraft product. Not approved by or associated with Mojang Studios or Microsoft.",
        "bottomLinks": [
            {"label": "Terms of Service", "href": "/terms"},
            {"label": "Privacy Policy", "href": "/privacy"},
            {"label": "Security", "href": "/security"},
            {"label": "Support", "href": "/support"},
        ],
    },

    # legal + support pages (see content_pages.py)
    "pages": copy.deepcopy(PAGES),
}
