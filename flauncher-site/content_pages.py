"""
Text for the legal and support pages: /terms, /privacy, /security, /support.

Voice: confident, warm, plain. Every page opens with three "short version" cards,
then short sections that answer the question the reader actually has. Nothing here
should read like a threat or a loophole — if a rule exists, say why it exists.

Editing from the dashboard ("Legal & support"): blank lines split paragraphs,
lines starting with "- " become bullets.
"""

TODAY = "30 November 2026"

LEGAL_PAGES = ["terms", "privacy", "security", "support"]


def page(eyebrow, title, intro, sections, highlights, **extra):
    d = {
        "eyebrow": eyebrow,
        "title": title,
        "intro": intro,
        "updated": TODAY,
        "highlights": [{"icon": i, "title": t, "note": n} for i, t, n in highlights],
        "sections": [{"heading": h, "body": b} for h, b in sections],
    }
    d.update(extra)
    return d


PAGES = {

    # ------------------------------------------------------------------ terms
    "terms": page(
        "Legal",
        "Terms of Service",
        "F Launcher is free, and these are the rules that keep it that way. Short sentences, "
        "no traps — if something here surprises you, tell us and we will rewrite it.",
        [
            ("The short version",
             "- F Launcher is free for everyone, with no premium tier, no ads and no upsell.\n"
             "- Your Microsoft account stays yours. We never see your password.\n"
             "- Your worlds, screenshots and chat stay on your computer.\n"
             "- We are an independent team, not Mojang or Microsoft.\n"
             "- Be decent to other players, and we will keep shipping for you."),
            ("Who we are",
             "We are a small independent team that plays Minecraft every day and got tired of "
             "launchers that felt like adverts. F Launcher is what we wanted to use ourselves: "
             "fast, free and honest about what it does.\n\n"
             "Minecraft is a trademark of Mojang Synergies AB, and your Minecraft licence comes "
             "from Microsoft. We are not affiliated with either of them — we just build a better "
             "way to launch the game you already own."),
            ("Your account stays yours",
             "You sign in with the Microsoft account that owns Minecraft: Java Edition, straight "
             "through Microsoft's own sign-in page. Your password never touches our servers, and "
             "your sign-in token is stored in your computer's secure credential store — Windows "
             "Credential Manager, macOS Keychain or the Linux Secret Service.\n\n"
             "You can sign out at any time, which deletes the token from that machine. We have no "
             "F Launcher account to delete, because we never needed one."),
            ("Free means free",
             "Every feature is available to everyone. There is no paid tier, no cosmetic shop, no "
             "early-access paywall and no advertising inside the launcher.\n\n"
             "You can install F Launcher on the computers you use, for as long as you like, at no "
             "cost. Please do not resell it or pass a rebranded copy off as your own product — "
             "the source is open, so if you want to change something, fork it and say where it "
             "came from."),
            ("Mods and modpacks belong to their authors",
             "Mods, modpacks, resource packs and shaders are downloaded from Modrinth and "
             "CurseForge through their public APIs, and they stay the work of the people who made "
             "them. Their licences are theirs to set, and we link you straight to the original "
             "page so you can read them.\n\n"
             "- We show you the author, version and source before you install anything.\n"
             "- A mod can change your game in surprising ways, so keep a copy of worlds you love.\n"
             "- If a mod asks for money, that is the author's choice, not ours — and never "
             "required to use F Launcher."),
            ("Hosted servers, made for friends",
             "Free hosted servers are sized for a handful of friends playing together, and they "
             "are included with the launcher rather than sold as a separate product.\n\n"
             "- Idle servers pause to save resources, and start again in seconds when you need them.\n"
             "- Gaming, building and hanging out are exactly what they are for. Crypto mining, "
             "bot farms and proxies are not — they cost every other player their free server.\n"
             "- If a server has to stop for any reason, we tell you in the launcher with time to "
             "download your world."),
            ("Being a good neighbour",
             "Keep F Launcher something you would recommend to a friend. Do not use it to attack "
             "or overload a service, to reach systems you were not invited into, or to harass "
             "other players. Do not pass yourself off as our team.\n\n"
             "We would rather fix a problem than police one: if something here is unclear, ask "
             "us at support@flauncher.site."),
            ("What we promise in return",
             "- We ship regular updates and write down what changed in the changelog.\n"
             "- We never add ads, telemetry you cannot switch off, or a paywall on something that "
             "used to be free.\n"
             "- If we ever discontinue a feature, we announce it before it happens and explain "
             "what to do instead.\n"
             "- Support is answered by the people who build the launcher."),
            ("The honest bit about software",
             "F Launcher is free software provided as it is. We test every build on Windows and "
             "Linux, but a launcher sits on top of Java, graphics drivers, mod loaders and a game "
             "that patches often, so a crash is always possible.\n\n"
             "We cannot promise the launcher will never fail, and we are not liable for indirect "
             "loss such as lost worlds or lost time. We will always help you recover what we can "
             "— that part is not a legal formality, it is simply what we do."),
            ("Changes to these terms",
             "If we change these terms we update the date at the top and write a plain-language "
             "note in the changelog. Continuing to use the launcher after that means the new "
             "version applies. If a change ever removes something you relied on, we will say so "
             "in advance."),
            ("Talk to us",
             "Questions, disagreements or something that reads badly: support@flauncher.site. A "
             "human reads every message, and wording suggestions have genuinely changed this "
             "page before."),
        ],
        [
            ("heart", "Plain language", "No walls of legalese — the same rules, written to be read."),
            ("bolt", "Free forever", "No premium tier, no ads, no upsell. Everything, for everyone."),
            ("lock", "Your account stays yours", "We never see your Microsoft password."),
        ],
        short="The rules, in plain language — free forever, your account stays yours.",
    ),

    # ---------------------------------------------------------------- privacy
    "privacy": page(
        "Legal",
        "Privacy Policy",
        "A launcher should not need to know much about you. Here is exactly what F Launcher "
        "touches, what it sends, and what we would never ask for.",
        [
            ("The short version",
             "- No F Launcher account, so there is no profile of you to build.\n"
             "- No advertising, no tracking pixels, no data brokers — ever.\n"
             "- Your worlds, chats and screenshots never leave your computer.\n"
             "- Crash reports are off until you choose to send one.\n"
             "- Anything you want deleted, we delete — just ask."),
            ("You are not the product",
             "F Launcher is free, and it stays free because we build it for ourselves and give it away. There is no advertising to show you, so there is nothing here that turns your attention into a product. "
             "There are no ads, no sponsored launcher tiles, no analytics dashboards about your "
             "behaviour and no third-party scripts on this website.\n\n"
             "We do not sell, rent or trade personal data. We have never done it, and there is no "
             "button in the code that could."),
            ("What stays on your computer",
             "The launcher keeps everything it needs in its own folder:\n\n"
             "- installed versions, libraries and assets;\n"
             "- the instances, mods and settings you created;\n"
             "- logs you can open, share or delete whenever you like;\n"
             "- your Minecraft sign-in token, stored in the operating system's secure credential "
             "store rather than a plain file.\n\n"
             "Uninstall the launcher and delete that folder and it is all gone — no account, no "
             "leftover profile on our side."),
            ("What the launcher sends, and why",
             "Every network request the launcher makes exists to do a job you asked for:\n\n"
             "- version manifests and update checks, so the launcher stays current;\n"
             "- mod searches and file downloads, using the words you typed, to Modrinth and "
             "CurseForge;\n"
             "- Microsoft sign-in, handled entirely by Microsoft;\n"
             "- an anonymous usage ping (app version, operating system, Java version) so we know "
             "which builds to support — no identifier, and it can be switched off in Settings;\n"
             "- a crash report, only if you press send, containing the error trace and your mod "
             "list. Never your world, never your chat."),
            ("This website",
             "Our server keeps the ordinary access log every web server keeps: IP address, browser "
             "user agent, page requested and time. We use it to spot abuse, keep it for 30 days, "
             "then it is deleted automatically.\n\n"
             "Cookies: one remembers whether you prefer light or dark, and one is a session cookie "
             "for the staff dashboard. That is the whole list — no analytics, no advertising, no "
             "third-party embeds that phone home."),
            ("Keeping the dashboard safe",
             "The dashboard on this site has a single staff account. Its password is stored as a "
             "salted PBKDF2-SHA256 hash rather than text, sessions are signed HttpOnly cookies "
             "that expire after seven days, and repeated failed attempts are slowed down. The "
             "full detail is on the Security page, because we think you should be able to check."),
            ("The services we rely on",
             "- Microsoft — Minecraft sign-in and game ownership.\n"
             "- Modrinth and CurseForge — mod catalogues and downloads.\n"
             "- Discord — only if you choose to join our community server.\n\n"
             "Each has its own privacy policy, and we send them only what the feature needs. We "
             "pick partners who are as careful with data as we are."),
            ("What we will never ask for",
             "Your Microsoft password. Your world saves. Your in-game chat. Your screenshots. Your "
             "real name, phone number or address.\n\n"
             "If anyone claiming to be from F Launcher asks for any of those, it is not us — "
             "forward it to support@flauncher.site and we will warn everyone else."),
            ("Your rights, and how easy they are",
             "Wherever you live — GDPR in the EU and UK, CCPA in California, and similar laws "
             "elsewhere — you can ask to see, correct, export or delete whatever personal data we "
             "hold, and object to how it is used.\n\n"
             "In practice we hold almost nothing: a log line with your IP address, and your emails "
             "if you wrote to us. Email support@flauncher.site and we will sort it within 30 days. "
             "No forms, no account, no run-around."),
            ("Young players",
             "F Launcher is built for people aged 13 and over (16 in the European Economic Area), "
             "in line with the minimum age of a Microsoft account. We do not ask anyone's age, "
             "because we do not need it — we simply do not collect personal data from anyone.\n\n"
             "If you believe a child has sent us personal information, write to us and we will "
             "delete it the same day."),
            ("How long we keep things",
             "Server logs: 30 days. Support emails: until your problem is solved, then up to two "
             "years in case the same issue returns. Crash reports you chose to send: 90 days. "
             "Anything on your own computer stays until you delete it, which is entirely up to you."),
            ("Questions?",
             "Write to support@flauncher.site. Privacy questions get answered in plain language by "
             "someone who can actually change the code, and if a policy here does not match what "
             "the launcher really does, that is a bug we want to hear about."),
        ],
        [
            ("heart", "No ads. No trackers.", "Not now, not later, not for a free trial."),
            ("lock", "We never sell data", "There is no account and nothing to sell."),
            ("cube", "Your worlds are yours", "Saves, screenshots and chat never leave your PC."),
        ],
        short="What we touch, what we never touch, and how to have your data deleted.",
    ),

    # --------------------------------------------------------------- security
    "security": page(
        "Legal",
        "Security",
        "You hand a launcher your Microsoft sign-in, so it has to earn that. Here is exactly how "
        "F Launcher protects your account, your files and this site — in terms you can check.",
        [
            ("How we think about it",
             "Three rules shape every decision: download over HTTPS only, publish a checksum so "
             "you can verify every file yourself, and keep the code that touches your token as "
             "small as it can be while still working.\n\n"
             "We would rather explain our security than ask you to take it on faith. Nothing here "
             "is secret, and if you think we have got something wrong, telling us makes the "
             "launcher safer for thousands of players."),
            ("Every download is checked",
             "- Releases come from our own HTTPS host, never a mirror of unknown origin.\n"
             "- Every build has a SHA-256 checksum on the download page, so you can verify the "
             "file yourself before running it.\n"
             "- The built-in updater verifies that checksum before it replaces anything on disk.\n"
             "- Windows builds are code signed, so SmartScreen shows a verified publisher.\n"
             "- The updater will not quietly downgrade you, and a pulled release is never offered "
             "again."),
            ("Your Microsoft account stays yours",
             "- Sign-in happens on Microsoft's own page. Your password never reaches us.\n"
             "- The token we receive is stored in the operating system's secure credential store, "
             "not a plain text file.\n"
             "- Tokens refresh quietly in the background; signing out deletes the token from your "
             "machine immediately.\n"
             "- We will never ask for your password by email, in-game or in a Discord DM. If "
             "someone does, it is an impersonator — report it and we will warn everyone."),
            ("How this website is protected",
             "- The whole site is served over HTTPS, and cookies are HttpOnly, SameSite=Lax and "
             "Secure on HTTPS.\n"
             "- The staff dashboard password is hashed with PBKDF2-SHA256 at 200,000 rounds — "
             "never stored or logged as text.\n"
             "- Sessions are signed with a server-side secret and expire after seven days; "
             "changing the password or resetting the account invalidates all of them.\n"
             "- Repeated failed sign-ins are rate limited, so guessing is not practical.\n"
             "- The dashboard is not linked from the public site, and every path under it — plus "
             "the content API — refuses to answer without a valid session."),
            ("Your files stay yours",
             "Worlds, screenshots, mods and logs live in the launcher folder on your machine and "
             "are not uploaded anywhere. The only files that leave your computer are the ones you "
             "attach to a support email yourself."),
            ("Reporting a problem — and being thanked for it",
             "Email security@flauncher.site with the details and, if you can, the steps to "
             "reproduce. You will get a human reply within 48 hours, an update until it is fixed, "
             "and credit on the changelog if you would like it.\n\n"
             "- We ask for 90 days before public disclosure, or sooner if we agree a fix is live.\n"
             "- Good-faith research on your own accounts is welcome and we will never pursue you "
             "for it. If you can see someone else's data, stop and tell us straight away.\n"
             "- We are a small team without a cash bounty programme, and we say that openly rather "
             "than pretend otherwise. What we can promise is a fast reply, a real fix and public "
             "thanks."),
            ("Staying current",
             "Security fixes ship in the normal release channel and are described in the changelog "
             "without the exploit detail. The launcher checks for updates when it starts, and the "
             "newest build is always the one we support."),
        ],
        [
            ("lock", "Signed, checked builds", "A SHA-256 checksum on every file, verified by the updater."),
            ("search", "Open about our limits", "We say what we do, and what we are still working on."),
            ("chat", "A human, in 48 hours", "Every security report gets a reply and a real fix."),
        ],
        short="How builds are verified, how sign-in works, and how to report a problem.",
    ),

    # ---------------------------------------------------------------- support
    "support": page(
        "Support",
        "We answer every message.",
        "Something broken, a world that will not load, a server that will not start? Write to us. "
        "One team reads every email — the same people who write the launcher.",
        [
            ("Most problems are fixed in five minutes",
             "Start here before you write — these clear up the majority of reports:\n\n"
             "- Game will not start — install Java 17 or newer, or let the launcher fetch its own "
             "copy from Settings → Java.\n"
             "- Mods are not loading — check the mod matches both the loader and the exact "
             "Minecraft version of the instance. A Fabric mod will not load on Forge.\n"
             "- Signed out again — sign in once with the Microsoft account that owns the game, "
             "then restart the launcher.\n"
             "- Crash on world load — remove the newest mod, or start the instance with mods "
             "disabled to narrow it down.\n"
             "- Hosted server will not start — idle servers pause themselves; press Start in the "
             "Servers tab and give it a minute."),
            ("What to put in your email",
             "Two minutes of detail saves us a round trip:\n\n"
             "- launcher version, from Settings → About;\n"
             "- your operating system and version;\n"
             "- what you expected, and what happened instead;\n"
             "- the last ~50 lines of launcher.log, or the crash report file;\n"
             "- the mod list, if the problem involves mods.\n\n"
             "Attach the files rather than pasting walls of text, and never send your Microsoft "
             "password — we will never ask for it."),
            ("Where the logs live",
             "Windows: %APPDATA%\\.f-launcher\\logs\\launcher.log\n"
             "Linux: ~/.local/share/f-launcher/logs/launcher.log\n"
             "Settings → About has an \"Open logs folder\" button that takes you straight there, "
             "and older logs sit next to the current one."),
            ("Server hosting questions",
             "Free servers are sized for a handful of friends. If yours stops on its own, it is "
             "almost always idle pause or a memory limit — both are explained in the Servers tab. "
             "Allow-lists, ports and backups live in the server's own Settings page."),
            ("Reporting a person or a server",
             "If someone is harassing players, running a malicious mod or impersonating our team, "
             "send the server address, the player name, screenshots and roughly when it happened. "
             "We read abuse reports within two business days and act on every one."),
            ("Free means free, with nothing to buy",
             "There is no store, no premium tier and no subscription, so there is nothing to "
             "cancel and nothing to refund. If any page ever asks you to pay for F Launcher, it "
             "is not us — tell us where you saw it and we will get it taken down."),
            ("Still stuck?",
             "Write to support@flauncher.site with the details above. We would rather ask you for "
             "one more log than close a ticket, and fixes that come from your report are credited "
             "in the changelog if you want them to be."),
        ],
        [
            ("chat", "A real person replies", "No bots, no ticket maze — the builders answer."),
            ("bolt", "One business day", "Most emails are answered the same day they arrive."),
            ("heart", "Free help, always", "Support is part of the launcher, not a paid add-on."),
        ],
        short="Email support, quick fixes, and exactly what to include in a report.",
        email="support@flauncher.site",
        emailNote="Replies usually arrive within one business day, Monday to Friday. Reports with "
                  "logs get priority, and every message gets an answer.",
        cards=[
            {"icon": "chat", "title": "Email", "value": "support@flauncher.site",
             "note": "The only official support channel — and it goes straight to the team.",
             "href": "mailto:support@flauncher.site"},
            {"icon": "lock", "title": "Security", "value": "security@flauncher.site",
             "note": "Vulnerability reports, answered within 48 hours.",
             "href": "mailto:security@flauncher.site"},
            {"icon": "bolt", "title": "First reply", "value": "1 business day",
             "note": "Abuse reports are handled within two business days."},
        ],
    ),
}
