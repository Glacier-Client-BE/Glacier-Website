#!/usr/bin/env python3
"""Builds the Glacier Client website: every page, the search index, the sitemap and robots.txt.

The site is plain static files served by GitHub Pages. Pages are generated from this file plus:
  tools/en.json               English strings (the keys match js/modules/i18n.js, so the 21 translations keep working)
  tools/content/*.html        legal, best-client copy
  tools/content/meta.json     page titles and descriptions
  assets/data/*.json          downloads, launcher releases, mods, FAQ (kept fresh by the workflows)
Run:  python tools/build.py        (idempotent; only rewrites files whose content changed)
"""
import hashlib, html, json, os, re, sys, datetime

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SITE = 'https://glacierclient.xyz'
DISCORD = 'https://discord.glacierclient.xyz/'
CONFIG = 'https://config.glacierclient.xyz/'
AD_CLIENT = 'ca-pub-3797529826447427'
AD = {'home': '5966424262', 'features': '5966424262', 'downloads': '4954539589', 'docs': '9714097582', 'community': '5966424262'}


def rd(p, enc='utf-8'):
    with open(os.path.join(ROOT, p), encoding=enc) as f:
        return f.read()


def wr(p, text):
    full = os.path.join(ROOT, p)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    if os.path.exists(full) and rd(p) == text:
        return False
    with open(full, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    return True


EN = json.loads(rd('tools/en.json'))
META = json.loads(rd('tools/content/meta.json'))
LD = rd('tools/content/ld.json')
MODS = json.loads(rd('assets/data/mods.json'))
FAQ = json.loads(rd('assets/data/faq.json'))
DL = json.loads(rd('assets/data/downloads.json'))
LATEST = DL['clients']['working'][0]
VERSION = os.environ.get('VERSION') or hashlib.md5((rd('css/site.css') + ''.join(rd('js/' + p) for p in ('site.js', 'lib/shell.js', 'lib/data.js', 'lib/scene.js', 'lib/pages.js', 'lib/util.js'))).encode()).hexdigest()[:12]
YEAR = datetime.date.today().year

esc = lambda s: html.escape(str(s), quote=True)


def tx(k):
    assert k in EN, 'missing i18n key ' + k
    return html.escape(EN[k], quote=False)


def ta(k):
    assert k in EN, 'missing i18n key ' + k
    return 'data-i18n="%s"' % k


def th(k):
    assert k in EN, 'missing i18n key ' + k
    return EN[k]


FA = {'arrow': 'arrow-right', 'chev': 'chevron-right', 'chevl': 'chevron-left', 'down': 'download', 'search': 'magnifying-glass', 'globe': 'globe', 'home': 'house',
      'grid': 'layer-group', 'users': 'user-group', 'menu': 'bars', 'star': 'star', 'x': 'xmark', 'up': 'chevron-up', 'sun': 'sun', 'play': 'play',
      'sliders': 'sliders', 'heart': 'heart', 'book': 'book-open', 'bolt': 'bolt', 'palette': 'palette', 'rotate': 'rotate', 'windows': 'windows', 'cubes': 'cubes',
      'gear': 'gear', 'shield': 'shield-halved', 'film': 'film', 'mobile': 'mobile-screen', 'desktop': 'display', 'gamepad': 'gamepad', 'feather': 'feather-pointed', 'check': 'check',
      'video': 'circle-play', 'coffee': 'mug-hot', 'qa': 'circle-question', 'file': 'file-lines', 'image': 'image'}
BRANDS = {'Discord': 'discord', 'GitHub': 'github', 'YouTube': 'youtube', 'X': 'x-twitter', 'Instagram': 'instagram', 'TikTok': 'tiktok', 'paypal': 'paypal', 'windows': 'windows'}


def ic(n, extra=''):
    fam = 'fa-brands' if n in ('windows',) else ('fa-regular' if n == 'star' else 'fa-solid')
    return '<i class="%s fa-%s ico%s" aria-hidden="true"></i>' % (fam, FA[n], (' ' + extra) if extra else '')


def brand(name):
    return '<i class="fa-brands fa-%s ico" aria-hidden="true"></i>' % BRANDS[name]


LANGS = [('en', 'English'), ('fr', 'Français'), ('de', 'Deutsch'), ('es', 'Español'), ('es-MX', 'Español (México)'), ('it', 'Italiano'), ('pt', 'Português'), ('pt-BR', 'Português (Brasil)'), ('ru', 'Русский'), ('zh', '简体中文'), ('zh-TW', '繁體中文'), ('ja', '日本語'), ('ko', '한국어'), ('th', 'ไทย'), ('hi', 'हिन्दी'), ('id', 'Bahasa Indonesia'), ('tl', 'Tagalog'), ('vi', 'Tiếng Việt'), ('pl', 'Polski'), ('tr', 'Türkçe'), ('ar', 'العربية')]
NAV = [('features', '/features/', 'nav.features', 'Features'), ('mods', '/mods/', None, 'Mods'), ('downloads', '/downloads/', 'nav.downloads', 'Downloads'), ('community', '/community/', 'nav.community', 'Community'), ('docs', '/docs/', 'nav.help', 'Help'), ('donate', '/donate/', 'nav.donate', 'Donate')]
SOCIAL = [('Discord', DISCORD), ('GitHub', 'https://github.com/Glacier-Client-BE'), ('YouTube', 'https://youtube.com/@glacierclient'), ('X', 'https://x.com/glacierclientbe'), ('Instagram', 'https://www.instagram.com/glacierclientmcbe'), ('TikTok', 'https://www.tiktok.com/@glacierclientmcbe')]
N = len(MODS)
VER = LATEST['version'].replace('Glacier ', '')
LAU = json.loads(rd('assets/data/launcher.json'))[0]
LAU_EXE = next(a for a in LAU['assets'] if a['name'].lower().endswith('.exe'))
LAU_MB = '%.1f MB' % (LAU_EXE['size'] / 1048576)
SEARCH = []
SEARCH_PAGES = []


def T(key, tag='span', cls=''):
    """An element whose text is a translated string."""
    return '<%s%s %s>%s</%s>' % (tag, ' class="%s"' % cls if cls else '', ta(key), tx(key), tag)


def ext(h):
    return ' target="_blank" rel="noopener"' if h.startswith('http') else ''


def btn(label, href, cls='', icon=''):
    return '<a class="gl-btn big %s" href="%s"%s>%s%s</a>' % (cls, href, ext(href), icon, label)


def head_scripts():
    # Google AdSense. In the EEA, UK and Switzerland the same script also shows the Google consent message
    # that is switched on under AdSense > Privacy & messaging. LootLabs and Linkvertise are explicit buttons only
    # (js/lib/data.js): no third-party script may rewrite links on this site.
    return '<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=%s" crossorigin="anonymous"></script>\n' % AD_CLIENT


def adw(slot):
    return ('<div class="w sec ad-wrap"><div class="ad"><small>Advertisement</small><ins class="adsbygoogle" style="display:block" data-ad-client="%s" data-ad-slot="%s" data-ad-format="auto" data-full-width-responsive="true"></ins>'
            '<script>(adsbygoogle = window.adsbygoogle || []).push({});</script></div></div>') % (AD_CLIENT, slot)


def header(sec):
    cur = lambda k: ' aria-current="page"' if k == sec else ''
    links = ''.join('<a href="%s"%s%s>%s</a>' % (h, cur(k), ' ' + ta(t) if t else '', tx(t) if t else n) for k, h, t, n in NAV)
    sheet = ''.join('<a class="it" href="%s"%s%s>%s</a>' % (h, cur(k), ' ' + ta(t) if t else '', tx(t) if t else n) for k, h, t, n in NAV)
    langs = ''.join('<button type="button" data-value="%s">%s</button>' % (c, esc(n)) for c, n in LANGS)
    opts = ''.join('<option value="%s">%s</option>' % (c, esc(n)) for c, n in LANGS)
    return f"""<header class="shb{' night' if sec == 'home' else ''}">
<div class="sh"><a class="logo" href="/"><img src="/assets/logo.png" alt="" width="34" height="34">Glacier <span class="ver" data-latest>{esc(VER)}</span></a>
<nav aria-label="Main">{links}</nav>
<button class="gl-icon-btn ghost" type="button" data-cmdk aria-label="Search" title="Search (Ctrl+K)">{ic('search')}</button>
<div class="lang opt" id="lang"><button class="gl-icon-btn ghost" id="langBtn" type="button" aria-expanded="false" aria-controls="langMenu" aria-label="Language">{ic('globe')}</button><div class="gl-menu" id="langMenu">{langs}</div></div>
<button class="gl-icon-btn ghost opt" type="button" data-theme-toggle aria-label="Switch theme">{ic('sun')}</button>
<a class="gl-btn opt" href="/downloads/#launcher">Get the launcher</a>
<button class="gl-icon-btn ghost burger" id="burger" type="button" aria-label="Menu" aria-expanded="false" aria-controls="menu">{ic('menu')}</button></div>
<div class="sheet" id="menu" hidden><nav aria-label="Menu">{sheet}</nav><div class="row g8" style="padding-top:16px"><label class="vh" for="langSel">Language</label><select id="langSel">{opts}</select><button class="gl-btn big" type="button" data-theme-toggle>{ic('sun')}<span>Theme</span></button></div></div>
</header>"""


def footer():
    a = lambda h, label, key=None: '<a href="%s"%s%s>%s</a>' % (h, ext(h), (' ' + ta(key)) if key else '', tx(key) if key else label)
    col = lambda key, links: '<div>%s%s</div>' % (T(key, 'b'), ''.join(links))
    soc = ''.join('<a href="%s" target="_blank" rel="noopener" aria-label="%s" title="%s">%s</a>' % (u, n, n, brand(n)) for n, u in SOCIAL)
    return f"""<footer class="sf"><div class="in">
<div><b style="font-size:18px">Glacier Client</b><p style="max-width:34ch;font-size:14px;line-height:22px" {ta('footer.blurb')}>{tx('footer.blurb')}</p><p class="dim" data-discord-line hidden style="margin-top:8px"><i class="gl-dot ok"></i> <span data-discord-online></span> {T('footer.onlineDiscord')}</p><div class="soc row" style="margin:12px 0 0 -12px">{soc}</div></div>
{col('footer.product', [a('/features/', '', 'nav.features'), a('/mods/', '', 'nav.mods'), a('/gallery/', '', 'gallery.title'), a('/downloads/', '', 'nav.downloads'), a(CONFIG, '', 'hero.config')])}
{col('footer.resources', [a('/docs/', '', 'docs.title'), a('/faq/', '', 'nav.faq'), a('/best-bedrock-client/', 'Best Bedrock client'), a('/mediakit/', 'Media kit')])}
{col('footer.community', [a('/community/#showcases', 'Showcases'), a(DISCORD, 'Discord server'), a('/donate/', '', 'nav.donate')])}
{col('footer.legal', [a('/license/', '', 'legal.license'), a('/tos/', '', 'legal.tos'), a('/privacy/', '', 'legal.privacy'), '<a href="/privacy/" data-ad-choices hidden>Ad and cookie choices</a>'])}
</div><div class="legal">&copy; {YEAR} Glacier Productions. {T('footer.notAffiliated')}</div></footer>"""


def dock():
    return f"""<button class="gl-icon-btn totop" type="button" aria-label="Back to top">{ic('up')}</button>
<dialog class="cmdk" id="cmdk" aria-label="Search the site"><div class="gl-field">{ic('search')}<input class="gl-input" id="ckIn" type="search" placeholder="{esc(EN['search.placeholder'])}" data-i18n-ph="search.placeholder" autocomplete="off" aria-label="Search"></div><ul id="ckList"></ul><p class="empty" id="ckEmpty">Nothing matches. Try another word</p><p class="ck-h dim"><span class="gl-key">↑</span> <span class="gl-key">↓</span> move &nbsp; <span class="gl-key">Enter</span> open &nbsp; <span class="gl-key">Esc</span> close</p></dialog>"""


def page(path, key, body, sec, desc=None, noindex=False, title=None):
    title = title or META['titles'].get(key, 'Glacier Client')
    desc = desc or META['meta'].get(key, '')
    url = SITE + path
    preload = '<link rel="preload" as="image" href="/assets/BG.webp" fetchpriority="high">\n' if path == '/' else ''
    ld = ('<script type="application/ld+json">%s</script>\n' % LD) if path == '/' else ''
    note = f"""<div class="note" id="ann" role="status"><span id="annText"></span><a href="/downloads/" {ta('btn.download')}>{tx('btn.download')}</a><button class="gl-icon-btn ghost" id="annClose" type="button" style="width:44px;height:44px" aria-label="{tx('toast.dismiss')}" data-i18n-aria="toast.dismiss">{ic('x')}</button></div>"""
    top = body if sec == 'home' else header(sec) + '\n<main id="main">\n' + body + '\n</main>'
    return f'''<!DOCTYPE html>
<html lang="en" data-theme="dark" class="nojs">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="site-build" content="{VERSION}">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
{'<meta name="robots" content="noindex">' if noindex else ''}
<meta name="theme-color" content="#0a0b14">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/assets/og-image.jpg">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/png" href="/assets/logo.png">
{preload}<link rel="preload" as="font" type="font/woff2" href="/assets/fonts/Roboto-latin.woff2" crossorigin>
<link rel="preload" as="font" type="font/woff2" href="/assets/fonts/PlusJakartaSans-latin.woff2" crossorigin>
<script>document.documentElement.classList.remove('nojs');try{{var t=localStorage.getItem('gc-theme');if(t==='light'||t==='dark')document.documentElement.setAttribute('data-theme',t)}}catch(e){{}}</script>
<link rel="stylesheet" href="/assets/fa/css/all.min.css">
<link rel="stylesheet" href="/css/site.css?v={VERSION}">
<script type="module" src="/js/site.js?v={VERSION}"></script>
{head_scripts()}{ld}</head>
<body class="pg" data-sec="{sec}">
<a class="skip" href="#main" {ta('a11y.skip')}>{tx('a11y.skip')}</a>
{note}
{top}
{footer()}
{dock()}
</body>
</html>
'''


def ph(name, h1, lead, extra='', h1a='', la=''):
    return f'<div class="w ph"><nav class="crumb" aria-label="Breadcrumb"><a href="/">Glacier</a> / {name}</nav><h1 {h1a}>{h1}</h1><p class="lead" {la}>{lead}</p>{extra}</div>'


END = '<div class="end"></div>'
mod_title = lambda m: EN[m['titleKey']]
mod_desc = lambda m: EN[m['descKey']]


def mod_tile(m, fav=False):
    cats = ' '.join(m['categories'])
    q = esc((mod_title(m) + ' ' + mod_desc(m) + ' ' + cats).lower())
    star = '<button class="star" type="button" aria-label="Favorite %s" aria-pressed="false"><i class="fa-solid fa-star" aria-hidden="true"></i></button>' % esc(mod_title(m)) if fav else ''
    return (f'<article class="mod" data-id="{m["id"]}" data-cats="{cats}" data-q="{q}"><img class="mi" src="/{m["icon"]}" alt="" width="32" height="32" loading="lazy">'
            f'<div>{T(m["titleKey"], "b")}{T(m["descKey"], "small")}</div>{star}</article>')


def faq_item(f, opened=False):
    q = re.sub(r'<[^>]+>', ' ', f['question'] + ' ' + f['answer']).lower()
    qk = 'faqq.' + f['id']
    label = T(qk) if qk in EN else '<span>%s</span>' % esc(f['question'])
    return '<details class="q faq-item" id="%s" data-cat="%s" data-q="%s"%s><summary>%s</summary><div class="prose" style="padding:0 40px 24px 0" data-i18n-html="faqa.%s">%s</div></details>' % (f['id'], esc(f['category']), esc(q), ' open' if opened else '', label, f['id'], f['answer'])


SHOWS = [('vkaY68eebOA', 'Glacier v7 Official Teaser | MCBE/PE v26+ | Coming Soon!', 'Glacier Productions', ''), ('aHUHPdzQ6-Y', 'The BEST Minecraft Bedrock Client! [MOBILE TOO]', 'Apup', '23K views'), ('ocWqAqCTILY', 'The NEW King of Minecraft Bedrock Clients?', 'PatarHD', '15K views'), ('3McOOk1c7xI', 'Glacier Client || Best Client For Minecraft Pocket Edition (26.0+) MCPE', 'FlareRite', '2.2K views'), ('LhOfcg1zi_0', 'NEW Minecraft Bedrock Launcher JUST Dropped [Mobile Support]', 'Apup', '17K views'), ('9AONoKL11YE', 'Glacier Client V5 For MCPE 1.21+ ( Mod Menu, FPS Boost) No lag', 'BRAVE SHAHEEN YT', '7.6K views'), ('Xa2ndRECHo0', 'Glacier Launcher v2 | Official Trailer', 'Glacier Productions', 'official trailer')]


def yt(v, title):
    return f'<div class="yt" data-yt="{v}" data-title="{esc(title)}"><img src="https://i.ytimg.com/vi/{v}/hqdefault.jpg" alt="" width="480" height="360" loading="lazy"><button type="button" class="play" aria-label="Play: {esc(title)}">{ic("play")}</button></div>'


def vrow(s, small=False):
    v, t, c, n = s
    return f'<li><a class="vrow" href="https://www.youtube.com/watch?v={v}" target="_blank" rel="noopener"><img class="thumb{" s" if small else ""}" src="https://i.ytimg.com/vi/{v}/mqdefault.jpg" alt="" width="320" height="180" loading="lazy"><span><b>{esc(t)}</b><span class="dim">{esc(c)}{", " + n if n else ""}</span></span></a></li>'


def shot(src, w, h, alt, ex='', lazy=True):
    return f'<img class="shot" src="{src}" width="{w}" height="{h}" alt="{esc(alt)}"{" loading=lazy" if lazy else ""} style="{ex}">'


MENU = ('/assets/mod_menu.webp', 1110, 659)
START = ('/assets/start_screen.webp', 1915, 1077)
PAUSE = ('/assets/pause_screen.webp', 1920, 1080)
LHOME = ('/assets/launcher/home.webp', 1600, 1000)
PAYPAL, KOFI = 'https://paypal.me/PepeOnPayPal', 'https://ko-fi.com/pepeonkofi'


def donate_band():
    return f'<section class="w sec"><div class="panel row g24"><div style="flex:1 1 320px"><h3><i class="fa-solid fa-heart" aria-hidden="true" style="color:var(--pink)"></i> Glacier stays free</h3><p style="font-size:15px">Donations are optional and help fund development</p></div><div class="row g8 stackb">{btn(T("donate.paypal.btn"), PAYPAL, "", brand("paypal"))}{btn(T("donate.kofi.btn"), KOFI, "", ic("coffee"))}</div></div></section>'


def home():
    tabs = [('pause', T('showcase.tabs.pauseScreen'), 'The grid button, bottom left, opens the mod menu', shot(*PAUSE, 'Glacier pause screen')), ('menu', T('showcase.tabs.modMenu'), 'Every module in one place, each with its own settings', shot(*MENU, 'Glacier mod menu')), ('start', T('showcase.tabs.startScreen'), 'A calmer main menu, with the changelog one click away', shot(*START, 'Glacier start screen')), ('tour', 'Video tour', 'The menu, the HUD and the screens in motion', '<video class="shot" controls muted playsinline preload="none" poster="/assets/mod_menu.webp" width="1280" height="720"><source src="/assets/hero-tour.mp4" type="video/mp4"></video>')]
    seg = ''.join(f'<button type="button" data-tab="{k}" aria-pressed="{"true" if i == 0 else "false"}">{t}</button>' for i, (k, t, _, _s) in enumerate(tabs))
    views = ''.join(f'<figure style="margin:0" data-view="{k}"{" class=on" if i == 0 else ""}>{m}<figcaption class="dim" style="margin-top:12px">{d}</figcaption></figure>' for i, (k, _, d, m) in enumerate(tabs))
    pick = ('armorhud', 'coordinates', 'fpscounter', 'crosshairchanger', 'hitbox', 'inventoryhud', 'targethud', 'waypointsplus', 'speedometer')
    body = f"""<div class="gl-night hero">{header('home')}
<div class="w"><div class="hero-t" style="margin-left:33%;max-width:800px;padding-top:56px"><h1 {ta('hero.title')}>{tx('hero.title')}</h1><p class="lead" style="margin-top:20px;color:var(--on-night-dim)" {ta('hero.subtitle')}>{tx('hero.subtitle')}</p>
<div class="row g12 stackb" style="margin-top:28px" id="heroCta"><a class="gl-btn big primary" data-for="windows" href="/downloads/#launcher">{ic('windows')}Download for Windows</a><a class="gl-btn big" data-for="pack" href="/downloads/#pack">Get the pack</a></div>
<p style="margin-top:12px;font-size:14px;line-height:22px;color:var(--on-night-dim)">Launcher <span data-lv>{esc(LAU['tag_name'])}</span>, <span data-ls>{LAU_MB}</span>. Pack <span data-latest>{esc(VER)}</span>, <span data-pack-size>{esc(LATEST['size'])}</span></p></div></div>
<div class="w" style="margin-top:56px"><img class="shot heroimg" src="/assets/mod_menu.webp" width="1110" height="659" alt="The Glacier mod menu with its Modules tab open" style="width:86%;margin:0 auto;box-shadow:var(--shadow-pop)" fetchpriority="high"></div></div>
<main id="main">
<div class="w"><div class="facts"><div><b data-total-dl>{sum(c['downloads'] for k in ('working', 'legacy') for c in DL['clients'][k]):,}</b><span class="dim">pack {T('dl.downloadsWord')}</span></div><div><b>{N}</b><span class="dim">modules in one menu</span></div><div><b data-pack-size>{esc(LATEST['size'])}</b>{T('hero.packSize', 'span', 'dim')}</div><div data-discord-line hidden><b data-discord-online></b>{T('hero.online', 'span', 'dim')}</div></div></div>
<section class="w sec"><div class="two">{T('core.title', 'h2', 's6')}<p class="s6">Turn any module on mid-game, drag it where you want it, and get back to playing. These are the screens you get on day one</p></div>
<div data-tabs><div class="row" style="margin:32px 0 16px;justify-content:space-between;gap:16px" data-need-js><div class="seg" data-wide>{seg}</div><a href="/gallery/">All screenshots</a></div><div class="view">{views}</div></div></section>
<section class="w sec"><div class="two"><div class="s7">{shot(*LHOME, 'Glacier Launcher, home screen')}</div><div class="s5"><h2>On Windows, let the launcher do it</h2><p style="margin:16px 0 24px">Install and launch Glacier in one place, with the config editor, themes and updates built in</p><ul class="lines"><li>{T('adv.config.title', 'h3')}<p>Change every option without opening a file</p></li><li>{T('adv.themes.title', 'h3')}<p>Pick the look you like</p></li><li>{T('adv.autoupdate.title', 'h3')}<p>New versions install themselves</p></li></ul><div class="row g12 stackb" style="margin-top:24px">{btn('Get the launcher', '/downloads/#launcher')}{btn('Watch the trailer', 'https://www.youtube.com/watch?v=Xa2ndRECHo0', 'ghost', ic('play'))}</div></div></div></section>
{adw(AD['home'])}
<section class="w sec"><div class="row" style="justify-content:space-between;gap:16px;margin-bottom:32px"><h2>{N} modules, one menu</h2>{btn('See all %d' % N, '/mods/')}</div><div class="mods">{''.join(mod_tile(m) for m in MODS if m['id'] in pick)}</div></section>
<section class="w sec"><div class="row" style="justify-content:space-between;gap:16px;margin-bottom:32px"><h2>Watch it in play</h2><a href="/community/#showcases">All videos</a></div><div class="two" style="align-items:start"><div class="s7">{yt(*SHOWS[0][:2])}<p class="dim" style="margin-top:12px">Glacier v7, official teaser</p></div><ul class="lines s5">{''.join(vrow(s, True) for s in SHOWS[1:4])}</ul></div></section>
<section class="w sec"><div class="two" style="align-items:start"><div class="s4"><h2>Before you install</h2><p style="margin-top:16px">Anything else is in the <a href="/faq/">FAQ</a>, or ask on <a href="{DISCORD}" target="_blank" rel="noopener">Discord</a></p></div><div class="s8">{''.join(faq_item(f) for f in FAQ[:3])}</div></div></section>
{adw(AD['docs'])}
{donate_band()}
<section class="w sec end"><div class="two"><div class="s7"><h2>Free, and playing in three minutes</h2><p style="margin:16px 0 24px">Pick your device and Glacier shows the right file and the steps for it</p>{btn('Choose your device', '/downloads/')}</div><div class="s5"><div class="bear-wrap" aria-hidden="true"><div class="bear-box"></div><img class="bear-fall" src="/assets/logo.png" alt="" width="240" height="240" loading="lazy"></div></div></div></section>
</main>"""
    return page('/', 'home', body, 'home')


def features():
    body = f"""{ph(tx('nav.features'), tx('core.title'), 'What Glacier adds to your game, and what it leaves alone', '', ta('core.title'))}
<section class="w">{shot(*MENU, 'Glacier mod menu', 'max-height:620px;object-fit:cover;object-position:top', False)}<div class="two" style="margin-top:24px;align-items:start">{T('feat.modules.title', 'h2', 's6')}{T('feat.modules.desc', 'p', 's6')}</div></section>
<section class="w sec"><div class="two"><div class="s4">{T('feat.draggable.title', 'h2')}<p style="margin:16px 0 24px" {ta('feat.draggable.desc')}>{tx('feat.draggable.desc')}</p>{btn(T('hero.config'), CONFIG)}</div><div class="s8">{shot(*PAUSE, 'Glacier pause screen, with the HUD editor button bottom left')}</div></div></section>
<section class="w sec"><div class="two"><div class="s8">{shot(*START, 'Glacier start screen')}</div><div class="s4">{T('showcase.startScreen.heading', 'h2')}<p style="margin-top:16px" {ta('showcase.startScreen.body')}>{tx('showcase.startScreen.body')}</p></div></div></section>
<section class="w sec"><div class="two" style="align-items:start"><div class="s5"><h2>More with the launcher</h2><p style="margin:16px 0 24px">Windows only. Everyone else gets the same pack, installed by hand</p>{btn('Download for Windows', '/downloads/#launcher', 'primary', ic('windows'))}</div><ul class="lines s7">{''.join('<li>%s%s</li>' % (T('adv.%s.title' % k, 'h3'), T('adv.%s.desc' % k, 'p')) for k in ('config', 'themes', 'autoupdate'))}</ul></div></section>
{adw(AD['features'])}
<section class="w sec end"><div class="panel row g24"><div style="flex:1 1 360px"><h3><span data-pack-size>{esc(LATEST['size'])}</span>, and no injector</h3><p style="font-size:15px">Glacier is a resource pack. It does not promise more FPS, and the <a href="/faq/#boost-fps">FAQ says why</a></p></div>{btn('See all %d mods' % N, '/mods/')}</div></section>"""
    return page('/features/', 'features', body, 'features')


def mods_page():
    cats = [('all', 'mods.filter.all'), ('hud', 'mods.filter.hud'), ('cosmetic', 'mods.filter.cosmetic'), ('pvp', 'mods.filter.pvp'), ('utility', 'mods.filter.utility'), ('visual', 'mods.filter.visual'), ('fav', 'mods.filter.favorites')]
    count = lambda c: N if c == 'all' else 0 if c == 'fav' else sum(c in m['categories'] for m in MODS)
    chips = ''.join('<button class="gl-chip" type="button" data-cat="%s" aria-pressed="%s">%s <small>%d</small></button>' % (c, 'true' if c == 'all' else 'false', T(k), count(c)) for c, k in cats)
    body = f"""{ph(tx('nav.mods'), '%d modules, one menu' % N, 'Search, filter, and star the ones you use')}
<div class="w"><div class="row g16" data-need-js><div class="gl-field" style="flex:1 1 300px">{ic('search')}<input class="gl-input" id="modQ" type="search" placeholder="Search mods" autocomplete="off" aria-label="Search mods"></div><div class="row g8" role="group" aria-label="{esc(EN['mods.filter'])}">{chips}</div></div>
<p class="dim" style="margin:20px 0 16px" aria-live="polite"><span id="modCount">{N}</span> of {N}</p>
<div class="mods" id="mods">{''.join(mod_tile(m, True) for m in MODS)}</div><p class="empty" id="modEmpty" {ta('mods.empty')}>{tx('mods.empty')}</p></div>
{adw(AD['features'])}{END}"""
    for m in MODS:
        SEARCH.append({'t': mod_title(m), 'd': 'Mod · ' + ' · '.join(EN[t] for t in m['tags']), 'u': '/mods/?q=' + mod_title(m).replace('+', '%2B').replace(' ', '+'), 'k': mod_desc(m)})
    return page('/mods/', 'mods', body, 'mods')


def gallery():
    def fig(k, s, title, desc, cls, ex=''):
        return f'<figure class="{cls}" style="margin:0"><button class="zoom" type="button" data-zoom="{s[0]}" data-alt="{esc(title)}" aria-label="Enlarge: {esc(title)}">{shot(*s, title, ex)}</button><figcaption style="margin-top:12px">{k}<br>{desc}</figcaption></figure>'
    g = lambda k: (T('gallery.%s.title' % k, 'b'), EN['gallery.%s.title' % k], T('gallery.%s.desc' % k, 'span', 'dim'))
    a, b, c = g('pauseScreen'), g('modMenu'), g('startScreen')
    crop = 'aspect-ratio:16/9;object-fit:cover;object-position:top'
    body = f'''{ph(tx('gallery.title'), tx('gallery.title'), 'The client in game, and the launcher on Windows', '', ta('gallery.title'))}
<div class="w two end" style="align-items:start;row-gap:48px">{fig(a[0], PAUSE, a[1], a[2], 's12')}{fig(b[0], MENU, b[1], b[2], 's6', crop)}{fig(c[0], START, c[1], c[2], 's6', crop)}{fig('<b>Launcher</b>', LHOME, 'Launcher', '<span class="dim">Continue a world, or launch</span>', 's6', crop)}<figure class="s6" style="margin:0"><video class="shot" controls muted playsinline preload="none" poster="/assets/start_screen.webp" width="1280" height="720" style="aspect-ratio:16/9"><source src="/assets/peek-inside.mp4" type="video/mp4"></video><figcaption style="margin-top:12px"><b>In motion</b><br><span class="dim">A quick look at the menu and the HUD</span></figcaption></figure></div>
<dialog class="lb" id="lightbox" aria-label="Screenshot"><button class="gl-icon-btn" type="button" data-close aria-label="Close">{ic('x')}</button><img alt="" src="data:,"></dialog>'''
    return page('/gallery/', 'gallery', body, 'features')


def steps(xs):
    return '<ol class="steps">%s</ol>' % ''.join('<li><span>%s</span></li>' % x for x in xs)


def downloads():
    P = [('windows', 'Windows', ic('windows')), ('android', 'Android', ic('mobile')), ('ios', 'iPhone and iPad', ic('mobile')), ('console', 'Console', ic('gamepad'))]
    seg = ''.join(f'<button type="button" data-plat="{k}" aria-pressed="{"true" if i == 0 else "false"}">{icn}{t}</button>' for i, (k, t, icn) in enumerate(P))
    y = lambda u, t: f'<p class="dim" style="margin-top:16px"><a href="{u}" target="_blank" rel="noopener">{t}</a></p>'
    how = {'windows': steps(['Download and run the setup', 'Pick Bedrock and install Glacier', 'Press Launch']),
           'android': steps(['Download the pack', 'If the file ends in <code>.zip</code>, rename it to <code>.mcpack</code> with ZArchiver', 'Open it, and Minecraft imports it', 'Turn it on under Global Resources']) + y('https://youtu.be/RrTHx6V-zp4', 'Watch it on Android'),
           'ios': steps(['Download the pack', 'If the file ends in <code>.zip</code>, rename it so it ends in <code>.mcpack</code>', 'Open it, and Minecraft imports it', 'Turn it on under Global Resources']) + y('https://youtu.be/oaQCtVdNUXg', 'Watch it on iPhone and iPad'),
           'console': steps(['Install the pack on Mobile or PC first', 'Activate it on a Realm', 'On your console, open Realm Settings, then Resource Packs, then Download', 'Turn it on under Global Resources']) + y('https://www.youtube.com/watch?v=1f7P9J-W8aM', 'Watch it on a console')}
    opt = {o['name']: o['url'] for o in LATEST['options']}
    noscript = lambda u: f'<noscript><p><a class="gl-btn big primary" href="{esc(u)}">LootLabs</a></p></noscript>'
    lau = f"""<h2>Glacier Launcher <span data-lv>{esc(LAU['tag_name'])}</span></h2><p class="dim" style="margin-top:8px">Released <span data-ld>{LAU['published_at'][:10]}</span>, <span data-ls>{LAU_MB}</span></p><div class="row g8 stackb gate-links" id="launcherGates">{noscript(LAU_EXE['loot_url'])}</div><p class="dim"><a id="launcherGh" href="https://github.com/Glacier-Client-BE/Glacier-Launcher/releases" target="_blank" rel="noopener" {ta('dl.viewOnGithub')}>{tx('dl.viewOnGithub')}</a></p>"""
    pack = f"""<h2>Glacier <span data-latest>{esc(VER)}</span></h2><p class="dim" style="margin-top:8px">Released <span data-latest-date>{esc(LATEST['release'])}</span>, <span data-pack-size>{esc(LATEST['size'])}</span>, .mcpack, <span data-latest-dl>{LATEST['downloads']:,}</span> {T('dl.downloadsWord')}</p><div class="row g8 stackb gate-links" id="packGates">{noscript(opt.get('LootLabs', DISCORD))}</div><p class="dim">{T('dl.alsoAvailableOn')} {' and '.join('<a href="%s" target="_blank" rel="noopener">%s</a>' % (esc(m['url']), esc(m['name'])) for m in LATEST.get('mirrors', []))}</p>"""
    log = LATEST['changelog'][0]
    faq_id = lambda s: s
    body = f"""{ph(tx('nav.downloads'), 'Download Glacier', 'Pick what you play on. Glacier shows the right file and how to install it')}
<div class="w panes" id="choose"><span id="launcher"></span><span id="pack"></span><div class="seg" data-wide data-need-js role="group" aria-label="What you play on" style="margin-bottom:16px">{seg}</div>
<div class="panel two" style="align-items:start"><div class="s6"><div data-pane="windows">{lau}</div><div data-pane="android ios console" id="packPane">{pack}</div></div><div class="s6"><h3 style="margin-bottom:12px">How to install</h3>{''.join(f'<div data-pane="{k}">{h}</div>' for k, h in how.items())}</div></div>
<p class="dim" style="margin-top:16px">LootLabs and Linkvertise show ads before the file. They pay for Glacier, so the client stays free</p></div>
<section class="w sec"><div class="two" style="align-items:start"><div class="s5"><h2>What changed in {esc(VER)}</h2><p style="margin:16px 0 0">{esc(log['title'].split(': ', 1)[-1].rstrip('.'))}</p></div><ul class="lines s7">{''.join('<li><p data-i18n="changelog.%s.note%d">%s</p></li>' % (log['version'], i, esc(n.rstrip('.'))) if 'changelog.%s.note%d' % (log['version'], i) in EN else '<li><p>%s</p></li>' % esc(n.rstrip('.')) for i, n in enumerate(log['notes']))}</ul></div></section>
<section class="w sec"><h2>Extensions for v6</h2><p style="margin:12px 0 24px">Small packs that go on top of Glacier</p><div id="extNow"></div></section>
{adw(AD['downloads'])}
<section class="w sec" id="older"><h2 style="margin-bottom:24px">Older versions</h2><details class="q" open><summary>The pack</summary><div style="padding-bottom:24px" id="packOld"></div></details><details class="q"><summary>Launcher, last 10 versions</summary><div style="padding-bottom:24px" id="launcherOld"></div></details><details class="q"><summary>Extensions for v4 and v5</summary><div style="padding-bottom:24px" id="extOld"></div></details></section>
<section class="w sec" id="dev"><div class="two" style="align-items:start"><div class="s5"><h2>In development</h2><p style="margin:16px 0 24px">Builds appear here when they are ready. Until then, news is on Discord</p>{btn(T('btn.joinDiscord'), DISCORD, '', brand('Discord'))}</div><ul class="lines s7"><li><h3>MCBE DLL</h3>{T('dl.dll.desc', 'p')}</li><li><h3>Java clients</h3>{T('dl.java.desc', 'p')}</li></ul></div></section>
{donate_band()}{END}"""
    SEARCH.append({'t': 'Downloads', 'd': 'Page · Latest ' + LATEST['version'], 'u': '/downloads/', 'k': 'download install mcpack launcher'})
    return page('/downloads/', 'downloads', body, 'downloads')


def community():
    body = f"""{ph(tx('nav.community'), 'Join other Glacier players', 'Get help, suggest modules and talk to the developers')}
<div class="w two" style="align-items:start"><div class="panel s5"><h2 style="font-size:28px;line-height:34px">Discord</h2><p class="dim" style="margin-top:8px" data-discord-line hidden><i class="gl-dot ok"></i> <span data-discord-online></span> {T('hero.online')}</p><ul class="lines" style="margin-top:16px">{''.join('<li>%s</li>' % T('community.li%d' % i, 'p') for i in (1, 2, 3, 4))}</ul><div class="stackb" style="margin-top:24px">{btn(T('btn.joinDiscord'), DISCORD, 'primary', brand('Discord'))}</div></div><div class="s7">{yt(*SHOWS[0][:2])}<p class="dim" style="margin-top:12px">Glacier v7, official teaser</p></div></div>
<section class="w sec" id="showcases">{T('showcases.title', 'h2')}<ul class="lines" style="margin-top:24px">{''.join(vrow(s) for s in SHOWS[1:])}</ul></section>
{adw(AD['community'])}
<section class="w sec end">{T('follow.title', 'h2')}<div class="row g8" style="margin-top:24px">{''.join(btn(n, u, '', brand(n)) for n, u in SOCIAL)}</div></section>"""
    return page('/community/', 'community', body, 'community')


def table(cols, widths, rows):
    return '<div class="scroll" tabindex="0"><table class="tb"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (''.join('<th scope="col" style="width:%d%%">%s</th>' % (w, c) for c, w in zip(cols, widths)), ''.join('<tr><th scope="row">%s</th>%s</tr>' % (r[0], ''.join('<td>%s</td>' % c for c in r[1:])) for r in rows))


def docs():
    paths = [('Android and iOS', 'Android/data/com.mojang.minecraftpe/files/games/com.mojang/resource_packs/Glacier/config.json'), ('Windows', r'%userprofile%\AppData\Local\Packages\Microsoft.MinecraftUWP_8wekyb3d8bbwe\LocalState\games\com.mojang\resource_packs\Glacier\config.json'), ('Windows, GDK version', r'%userprofile%\AppData\Roaming\Minecraft Bedrock\Users\Shared\games\com.mojang\resource_packs\Glacier\config.json')]
    pth = ''.join(f'<h3 style="margin:24px 0 8px;font-size:16px">{t}</h3><div class="path"><span>{esc(p)}</span><button class="gl-icon-btn" type="button" style="width:44px;height:44px" data-copy="{esc(p)}" aria-label="Copy the path for {t}"><i class="fa-solid fa-copy" aria-hidden="true"></i></button></div>' for t, p in paths)
    ok, part = '<span class="gl-tag ok">Supported</span>', '<span class="gl-tag warn">Partial</span>'
    vt = table([T('docs.versions.col.platform'), T('docs.versions.col.status'), T('docs.versions.col.notes')], [36, 24, 40], [('Official release, Mobile and PC', ok, 'Recommended'), ('Xbox and PlayStation', ok, 'Through Realms'), ('Preview and beta builds', part, 'Mojang changes the core UI often'), ('Minecraft Java Edition', 'In development', 'Follow Discord for progress')])
    toc = ''.join('<a href="#%s" %s>%s</a>' % (i, ta(k), tx(k)) for i, k in (('installation', 'docs.toc.install'), ('configuration', 'docs.toc.config'), ('versions', 'docs.toc.versions'), ('troubleshooting', 'docs.toc.troubleshoot')))
    body = f'''{ph(tx('nav.help'), tx('docs.title'), 'Install, configure and fix Glacier Client', f'<div class="row g8 stackb" style="margin-top:24px">{btn(T("hero.config"), CONFIG, "primary")}{btn("Read the FAQ", "/faq/")}{btn(T("btn.joinDiscord"), DISCORD, "ghost", brand("Discord"))}</div>', ta('docs.title'))}
<div class="w two" style="align-items:start"><nav class="toc s4" aria-label="{esc(EN['docs.tocLabel'])}">{toc}</nav><div class="s8">
<section id="installation"><h2 style="margin-bottom:16px" {ta('docs.install.title')}>{tx('docs.install.title')}</h2><ol class="steps">{''.join('<li>%s</li>' % T('docs.install.s%d' % i) for i in (1, 2, 3))}</ol><p style="margin-top:16px" data-i18n-html="docs.install.faqLink">{th('docs.install.faqLink')}</p></section>
<section id="configuration"><h2 style="margin:64px 0 16px" {ta('docs.config.title')}>{tx('docs.config.title')}</h2><p data-i18n-html="docs.config.body">{th('docs.config.body')}</p>{pth}</section>
<section id="versions"><h2 style="margin:64px 0 24px" {ta('docs.versions.title')}>{tx('docs.versions.title')}</h2>{vt}</section>
<section id="troubleshooting"><h2 style="margin:64px 0 16px" {ta('docs.troubleshoot.title')}>{tx('docs.troubleshoot.title')}</h2><p style="margin-bottom:24px" data-i18n-html="docs.troubleshoot.body">{th('docs.troubleshoot.body')}</p>{''.join(faq_item(f) for f in FAQ if f['category'] == 'Troubleshooting')}</section>
</div></div>
{adw(AD['docs'])}{END}'''
    for i, k in (('installation', 'docs.install.title'), ('configuration', 'docs.config.title'), ('versions', 'docs.versions.title'), ('troubleshooting', 'docs.troubleshoot.title')):
        SEARCH.append({'t': EN[k], 'd': 'Docs', 'u': '/docs/#' + i, 'k': 'help guide config.json install'})
    return page('/docs/', 'docs', body, 'docs')


def faq_page():
    cats = list(dict.fromkeys(f['category'] for f in FAQ))
    chips = '<button type="button" class="gl-chip" data-faqcat="all" aria-pressed="true">%s</button>' % T('faq.allQuestions') + ''.join('<button type="button" class="gl-chip" data-faqcat="%s" aria-pressed="false">%s</button>' % (esc(c), T('faqcat.' + c)) for c in cats)
    out = ''
    for n, c in enumerate(cats):
        out += '<section class="faq-cat" data-cat="%s" style="margin-bottom:56px"><h2 style="margin-bottom:16px;font-size:26px;line-height:32px" %s>%s</h2>%s</section>' % (esc(c), ta('faqcat.' + c), tx('faqcat.' + c), ''.join(faq_item(f) for f in FAQ if f['category'] == c))
        for f in FAQ:
            if f['category'] == c:
                SEARCH.append({'t': f['question'], 'd': 'FAQ · ' + c, 'u': '/faq/#' + f['id'], 'k': re.sub(r'<[^>]+>', ' ', f['answer'])[:160]})
    body = f'''{ph(tx('nav.faq'), tx('faq.title'), tx('faq.sub'), '', ta('faq.title'), ta('faq.sub'))}
<div class="w two" style="align-items:start"><div class="s4"><div data-need-js><div class="gl-field" style="margin-bottom:16px">{ic('search')}<input class="gl-input" id="faqQ" type="search" placeholder="Search questions" autocomplete="off" aria-label="Search questions"></div><div class="row g8" role="group" aria-label="Topics">{chips}</div></div><p class="dim" style="margin-top:24px">Not here? <a href="{DISCORD}" target="_blank" rel="noopener">Ask on Discord</a></p></div>
<div class="s8" id="faq">{out}<p class="empty" id="faqEmpty">No questions match your search</p></div></div>
{adw(AD['docs'])}{END}'''
    return page('/faq/', 'faq', body, 'docs')


def donate():
    row = lambda icon, t, d, b: f'<li class="row g24"><div style="flex:1 1 340px"><h3>{icon} {t}</h3>{d}</div>{b}</li>'
    body = f"""{ph(tx('nav.donate'), 'Keep Glacier free', 'Donations pay for development and hosting. They are optional, and nothing is locked behind them')}
<div class="w end"><ul class="lines">{row(brand('paypal'), 'PayPal', T('donate.paypal.desc', 'p'), btn(T('donate.paypal.btn'), PAYPAL, 'primary'))}{row(ic('coffee'), 'Ko-fi', T('donate.kofi.desc', 'p'), btn(T('donate.kofi.btn'), KOFI))}{row(brand('Discord'), T('donate.community.title'), T('donate.community.desc', 'p'), btn(T('btn.joinDiscord'), DISCORD))}</ul><p class="dim" style="margin-top:24px">Donations are generally non-refundable. The <a href="/tos/">terms</a> have the details</p></div>"""
    return page('/donate/', 'donate', body, 'donate')


def split_fragment(name):
    t = rd('tools/content/%s.html' % name)
    i = t.index('<h3')
    head, rest = t[:i], t[i:]
    h1 = re.search(r'<h1>(.*?)</h1>', head, re.S).group(1).strip()
    p = re.search(r'<p>(.*?)</p>', head, re.S)
    return h1, (p.group(1).strip() if p else ''), re.sub(r'<h3', '<h2', rest.replace('</h3>', '</h2>'))


LEGAL = (('/license/', 'legal.license'), ('/tos/', 'legal.tos'), ('/privacy/', 'legal.privacy'))


def legal(name, route, key):
    h1, intro, rest = split_fragment(name)
    toc = ''.join('<a href="%s"%s %s>%s</a>' % (h, ' aria-current="page"' if h == route else '', ta(k), tx(k)) for h, k in LEGAL)
    SEARCH.append({'t': h1, 'd': 'Legal', 'u': route, 'k': intro})
    return page(route, key, f'{ph(h1, h1, intro)}<div class="w two end" style="align-items:start"><nav class="toc s4" aria-label="Legal pages">{toc}</nav><article class="prose s8">{rest}</article></div>', 'legal')


def best():
    h1, intro, rest = split_fragment('bbc')
    rest = re.sub(r'<h2>\s*<span>(.*?)</span>\s*</h2>', r'<h2>\1</h2>', rest, flags=re.S).replace('{SIZE}', esc(LATEST['size'])).replace('{MODS}', str(N))
    facts = ''.join('<dt>%s</dt><dd>%s</dd>' % x for x in (('Type', 'Resource pack'), ('Modules', N), ('Size', esc(LATEST['size'])), ('Runs on', 'Mobile, PC, Console'), ('Price', 'Free')))
    SEARCH.append({'t': h1, 'd': 'Guide', 'u': '/best-bedrock-client/', 'k': 'best minecraft bedrock client guide'})
    return page('/best-bedrock-client/', 'best-bedrock-client', f'''{ph('Best Bedrock client', h1, intro)}<div class="w two end" style="align-items:start"><article class="prose s7">{rest}</article><aside class="panel s5"><h3 style="margin-bottom:12px">Glacier at a glance</h3><dl class="gl-facts" style="font-size:15px">{facts}</dl><div class="stackb" style="margin-top:24px">{btn('Download Glacier', '/downloads/', 'primary', ic('down'))}</div></aside></div>''', 'docs')


def mediakit():
    sw = [('Accent', '#7289da'), ('Accent text', '#aebae8'), ('Night', '#0a0b14'), ('Panel', '#121526'), ('Text', '#eaecf6'), ('Text dim', '#9aa1b8'), ('Success', '#43b581'), ('Danger', '#f04747')]
    sws = ''.join(f'<button type="button" data-copy="{h}" style="border:0;padding:0;background:none;color:inherit;text-align:left;cursor:pointer"><span class="sw" style="display:block;background:{h}"></span><b style="display:block;margin-top:8px;font-weight:600">{t}</b><span class="dim">{h}</span></button>' for t, h in sw)
    pic = lambda t, view, file: f'<figure class="s6" style="margin:0"><img class="shot" src="{view}" alt="{t}" loading="lazy" style="aspect-ratio:16/9;object-fit:cover;object-position:top"><figcaption class="row" style="justify-content:space-between;margin-top:8px"><b style="font-weight:600">{t}</b><a href="{file}" download>Download</a></figcaption></figure>'
    pics = ''.join(pic(*x) for x in (('Mod menu', '/assets/mod_menu.webp', '/assets/mod_menu.png'), ('Start screen', '/assets/start_screen.webp', '/assets/start_screen.png'), ('Pause screen', '/assets/pause_screen.webp', '/assets/pause_screen.png'), ('Background', '/assets/BG.webp', '/assets/BG.png')))
    body = f'''{ph('Media kit', 'Media kit', 'Logo, pictures, colours and type for reviews and videos. The <a href="/license/">license</a> says how you may use them')}
<section class="w"><div class="panel" style="display:flex;justify-content:center;padding:56px;background:#0a0b14"><img src="/assets/logo.png" alt="Glacier Client logo" width="180" height="180"></div><div class="row" style="justify-content:space-between;margin-top:8px"><b style="font-weight:600">Logo</b><a href="/assets/logo.png" download>Download</a></div></section>
<section class="w sec"><h2 style="margin-bottom:24px">Pictures</h2><div class="two" style="align-items:start">{pics}</div></section>
<section class="w sec"><h2>Colours</h2><p style="margin:12px 0 24px">Select a colour to copy its code</p><div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(240px,40%),1fr));gap:24px">{sws}</div></section>
<section class="w sec end"><h2 style="margin-bottom:24px">Type</h2><ul class="lines"><li class="row g24"><span style="flex:1 1 300px;font:600 44px/52px var(--font-web-heading)">Roboto</span><p style="flex:1 1 260px">Website headlines, semibold</p></li><li class="row g24"><span style="flex:1 1 300px;font:400 32px/44px var(--font-body)">Plus Jakarta Sans</span><p style="flex:1 1 260px">Everything else, regular and semibold</p></li></ul></section>'''
    SEARCH.append({'t': 'Media kit', 'd': 'Page · logo, colors, screenshots', 'u': '/mediakit/', 'k': 'press brand guidelines assets'})
    return page('/mediakit/', 'mediakit', body, 'docs')


def notfound():
    body = f'''<div class="w sec end"><div class="two"><div class="s6"><p class="dim">404</p><h1>Page not found</h1><p class="lead" style="margin:16px 0 28px">That page does not exist. Try the downloads or the mods</p><div class="row g8 stackb">{btn('Go to the home page', '/', 'primary')}{btn(T('nav.downloads'), '/downloads/')}{btn('Mods', '/mods/')}</div></div><div class="s6" style="text-align:center"><img src="/assets/logo.png" alt="" width="280" height="280" style="max-width:100%;height:auto"></div></div></div>'''
    t = page('/404', 'home', body, 'none', noindex=True, title='Page not found | Glacier Client', desc='That page does not exist.')
    return t.replace('<link rel="canonical" href="%s/404">\n' % SITE, '')


def build():
    files = {}
    files['index.html'] = home()
    files['features/index.html'] = features()
    files['mods/index.html'] = mods_page()
    files['gallery/index.html'] = gallery()
    files['downloads/index.html'] = downloads()
    files['community/index.html'] = community()
    files['docs/index.html'] = docs()
    files['faq/index.html'] = faq_page()
    files['donate/index.html'] = donate()
    files['license/index.html'] = legal('license', '/license/', 'license')
    files['tos/index.html'] = legal('tos', '/tos/', 'tos')
    files['privacy/index.html'] = legal('privacy', '/privacy/', 'privacy')
    files['best-bedrock-client/index.html'] = best()
    files['mediakit/index.html'] = mediakit()
    files['404.html'] = notfound()
    changed = [p for p, t in files.items() if wr(p, t)]
    pri = {'/': 1.0, '/downloads/': .9, '/features/': .9, '/docs/': .8, '/best-bedrock-client/': .8, '/community/': .6, '/mods/': .6, '/gallery/': .5, '/faq/': .5, '/donate/': .4, '/mediakit/': .3, '/license/': .2, '/tos/': .2, '/privacy/': .2}
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join('  <url><loc>%s%s</loc><priority>%s</priority></url>\n' % (SITE, p, v) for p, v in pri.items()) + '</urlset>\n'
    wr('sitemap.xml', sm)
    wr('robots.txt', 'User-agent: *\nAllow: /\nDisallow: /cloudflare-worker.js\n\nSitemap: %s/sitemap.xml\n' % SITE)
    pages_idx = [{'t': 'Home', 'd': 'Page', 'u': '/', 'k': 'glacier client'}, {'t': 'Features', 'd': 'Page', 'u': '/features/', 'k': 'hud modules config'}, {'t': 'Downloads', 'd': 'Page', 'u': '/downloads/', 'k': 'download latest launcher'}, {'t': 'Community', 'd': 'Page', 'u': '/community/', 'k': 'discord showcases'}, {'t': 'Help', 'd': 'Page', 'u': '/docs/', 'k': 'docs documentation'}, {'t': 'FAQ', 'd': 'Page', 'u': '/faq/', 'k': 'questions'}, {'t': 'All Mods', 'd': 'Page', 'u': '/mods/', 'k': 'modules'}, {'t': 'Gallery', 'd': 'Page', 'u': '/gallery/', 'k': 'screenshots'}, {'t': 'Donate', 'd': 'Page', 'u': '/donate/', 'k': 'support paypal kofi'}, {'t': 'Config Editor', 'd': 'External', 'u': CONFIG, 'k': 'config json editor'}, {'t': 'Discord', 'd': 'External', 'u': DISCORD, 'k': 'community support'}]
    wr('assets/data/search-index.json', json.dumps(pages_idx + SEARCH, ensure_ascii=False, separators=(',', ':')))
    print('built %d pages (%d rewritten), version %s' % (len(files), len(changed), VERSION))


if __name__ == '__main__':
    build()
