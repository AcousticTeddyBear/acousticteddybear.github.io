#!/usr/bin/env python3
"""Build the Sealion 6 guide static site.

Usage:  python sealion6-guide-src/build.py            # writes to sealion6-guide/ (next to this folder)
        python sealion6-guide-src/build.py --out DIR  # writes somewhere else

The output folder is wiped and regenerated on every build. For safety the script
only wipes a folder that is empty or that it created before (marked by a
`.sealion6-build` file); anything else aborts the build.
"""
import argparse, hashlib, html, json, os, re, shutil, sys
from pathlib import Path
import markdown
from PIL import Image, ImageDraw

SRC = Path(__file__).resolve().parent
OUT = SRC.parent / 'sealion6-guide'  # overridden by --out
CROPS = SRC / 'manual-images'      # source PNG crops from the BYD manual
MARKER = '.sealion6-build'

PAGES = ['keys', 'driving', 'charging', 'controls', 'assists', 'lights', 'emergency', 'maintenance', 'tips']

ICON = {
 'key': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="7.5" cy="15.5" r="4.5"/><path d="M10.7 12.3L20 3M16 7l3 3M14 9l2 2"/></svg>',
 'dial': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M4 6h9M17 6h3M4 12h3M11 12h9M4 18h11M19 18h1"/><circle cx="15" cy="6" r="2"/><circle cx="9" cy="12" r="2"/><circle cx="17" cy="18" r="2"/></svg>',
 'wheel': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="2"/><path d="M3.5 10h17M12 14v7"/></svg>',
 'shield': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/></svg>',
 'bolt': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><path d="M13 2L4 14h7l-1 8 9-12h-7z"/></svg>',
 'alert': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="M12 3l10 18H2z"/><path d="M12 10v5M12 18v.5"/></svg>',
 'sos': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 8v4M12 16v.5"/></svg>',
 'wrench': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14.7 6.3a4 4 0 0 0 5 5L22 14l-8 8-2.3-2.3a4 4 0 0 0-5-5L4 12l8-8z"/></svg>',
 'pin': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><path d="M12 22s7-6.2 7-12a7 7 0 0 0-14 0c0 5.8 7 12 7 12z"/><circle cx="12" cy="10" r="2.5"/></svg>',
 'search': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>',
 'phone': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/></svg>',
 'chev': '<svg class="chev" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>',
 'tire': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="3.5"/></svg>',
 'tow': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><path d="M2 16V7h11v9M13 10h5l4 4v2h-9"/><circle cx="6.5" cy="17.5" r="2"/><circle cx="17.5" cy="17.5" r="2"/></svg>',
 'temp': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M14 14.8V4a2 2 0 0 0-4 0v10.8a4 4 0 1 0 4 0z"/></svg>',
 'drop': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><path d="M12 3s6 7 6 11a6 6 0 0 1-12 0c0-4 6-11 6-11z"/></svg>',
}
THEME_BTN = ('<button type="button" class="icon-btn" data-theme-toggle aria-label="Switch to dark mode">'
  '<svg class="i-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/></svg>'
  '<svg class="i-sun" style="display:none" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>'
  '</button>')

HEAD_THEME = ("<script>(function(){try{var t=localStorage.getItem('sealion6-theme')||'auto';"
  "var d=t==='dark'||(t==='auto'&&window.matchMedia&&matchMedia('(prefers-color-scheme: dark)').matches);"
  "document.documentElement.setAttribute('data-theme',d?'dark':'light');}catch(e){}})();</script>")

ROADSIDE = '''<section class="roadside" id="roadside" aria-labelledby="rs-h">
  <h2 id="rs-h">BYD 24/7 Roadside Assistance</h2>
  <p>Free towing up to ₱5,000 per event, up to 3 times a year, for 6 years from release (dealer-sold cars). Calls and Viber on the mobile number.</p>
  <a class="call primary" href="tel:+639171787434">''' + ICON['phone'].replace('<svg ', '<svg width="20" height="20" ') + ''' Call mobile · 0917 178 7434</a>
  <a class="call secondary" href="tel:+63284594755">Call landline · (02) 8459 4755</a>
  <p>BYD Contact Center (weekdays 7:30 AM–5:30 PM): <a href="tel:+63277581888" style="color:inherit;font-weight:600">(02) 7758 1888</a></p>
</section>'''

LEGEND = '''<div class="legend"><div class="r"><b>Stop now</b>Pull over safely as soon as you can</div><div class="a"><b>Check soon</b>Safe to drive gently; see the dealer soon</div></div>'''

LIGHTBOX = '''<div class="lb" id="lightbox" hidden role="dialog" aria-modal="true" aria-label="Zoomed picture">
  <div class="lb-bar"><div class="grp"><button type="button" data-out aria-label="Zoom out">−</button><button type="button" data-in aria-label="Zoom in">+</button></div><button type="button" data-close aria-label="Close">✕</button></div>
  <div class="lb-view"><img alt=""></div>
  <div class="lb-cap"></div>
</div>'''


# Always UTF-8 with \n line endings, so the build also works on Windows.
def read(path):
    return path.read_text(encoding='utf-8')


def write(path, text):
    path.write_text(text, encoding='utf-8', newline='\n')


def slug(s):
    s = re.sub(r'<[^>]+>', '', s).lower().replace('&amp;', 'and').replace('&', 'and')
    s = re.sub(r'[^a-z0-9]+', '-', s).strip('-')
    return s


def inline_md(s):
    h = markdown.markdown(s)
    return re.sub(r'^<p>|</p>$', '', h.strip())


def parse_front(text):
    m = re.match(r'---\n(.*?)\n---\n', text, re.S)
    meta = dict(l.split(': ', 1) for l in m.group(1).splitlines())
    return meta, text[m.end():]


def preprocess(md):
    out = []
    lights = []
    def flush():
        if lights:
            out.append('<div class="lights">' + ''.join(lights) + '</div>\n')
            lights.clear()
    for line in md.splitlines():
        if line.startswith(':::light '):
            sev, title, body = line[len(':::light '):].split('|', 2)
            tag = {'red': 'Stop now', 'amber': 'Check soon', 'info': 'Normal'}[sev]
            lights.append(f'<div class="light {sev}"><span class="tag">{tag}</span><h3>{inline_md(title)}</h3><p>{inline_md(body)}</p></div>')
            continue
        flush()
        if line.startswith(':::warn '):
            out.append(f'<div class="callout warn">{inline_md(line[8:])}</div>\n')
        elif line.startswith(':::tip '):
            out.append(f'<div class="callout tip">{inline_md(line[7:])}</div>\n')
        elif line.strip() == ':::roadside':
            out.append(ROADSIDE + '\n')
        elif line.strip() == ':::legend':
            out.append(LEGEND + '\n')
        else:
            out.append(line)
    flush()
    return '\n'.join(out)


def figures(h):
    # <p><img ...>\n<em>caption</em></p>  or  <p><img ...></p>
    def rep(m):
        img, cap = m.group(1), m.group(2)
        src = re.search(r'src="([^"]+)"', img).group(1)
        alt = re.search(r'alt="([^"]*)"', img).group(1)
        w, hgt = IMG_SIZES.get(src, (None, None))
        size = f' width="{w}" height="{hgt}"' if w else ''
        fig = (f'<figure><button type="button" class="zoom" aria-label="Zoom: {alt}">'
               f'<img src="{src}" alt="{alt}"{size} loading="lazy" decoding="async"><span class="hint" aria-hidden="true">Tap to zoom</span></button>')
        if cap:
            fig += f'<figcaption>{cap}</figcaption>'
        return fig + '</figure>'
    return re.sub(r'<p>(<img [^>]+>)\s*(?:<em>(.*?)</em>)?</p>', rep, h, flags=re.S)


def tables(h):
    def rep(m):
        t = m.group(0)
        heads = [re.sub(r'<[^>]+>', '', x) for x in re.findall(r'<th[^>]*>(.*?)</th>', t, re.S)]
        cls = 'tbl cards' if len(heads) >= 3 else 'tbl'
        def row(rm):
            cells = re.findall(r'<td[^>]*>(.*?)</td>', rm.group(0), re.S)
            return '<tr>' + ''.join(f'<td data-label="{html.escape(heads[i]) if i < len(heads) else ""}">{c}</td>' for i, c in enumerate(cells)) + '</tr>'
        t = re.sub(r'<tr>\s*(?:<td.*?</td>\s*)+</tr>', row, t, flags=re.S)
        return f'<div class="{cls}">{t}</div>'
    return re.sub(r'<table>.*?</table>', rep, h, flags=re.S)


def text_of(h):
    t = re.sub(r'<(script|style)[^>]*>.*?</\1>', ' ', h, flags=re.S)
    t = re.sub(r'<figure>.*?<figcaption>(.*?)</figcaption></figure>', r' \1. ', t, flags=re.S)
    t = re.sub(r'</(li|p|td|th|h3|div|figcaption)>', ' · ', t)
    t = re.sub(r'</?(strong|em|b|a|mark|span|code)\b[^>]*>', '', t)
    t = re.sub(r'<[^>]+>', ' ', t)
    t = re.sub(r'(\s*·\s*)+', ' · ', t)
    t = re.sub(r'([.:!?])\s*·', r'\1', t)
    t = html.unescape(t)
    return re.sub(r'\s+', ' ', t).strip()


def page_shell(title, body, desc, home=False):
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{html.escape(desc)}">
<meta name="robots" content="noindex, nofollow">
<meta name="theme-color" content="#FFFFFF">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<meta name="apple-mobile-web-app-title" content="Sealion 6">
<link rel="manifest" href="manifest.json">
<link rel="icon" href="icons/favicon-32.png" sizes="32x32">
<link rel="apple-touch-icon" href="icons/apple-touch-icon.png">
<link rel="stylesheet" href="assets/style.css?v={{V}}">
{HEAD_THEME}
</head>
<body>
<div class="wrap">
{body}
</div>
{LIGHTBOX}
<script src="assets/app.js?v={{V}}" defer></script>
</body>
</html>
'''


# Python-Markdown silently turns these bullets into numbered steps, so stop the build instead.
def check_lists(name, md):
    prev = None
    for line in md.splitlines():
        if not line.strip():
            continue
        m = re.match(r'( *)(\d+\.|[-*]) ', line)
        cur = (len(m[1]), m[2][0].isdigit()) if m else None
        if cur and 0 < cur[0] < 4:
            raise SystemExit(f'{name}.md: indent nested list items by 4 spaces: {line.strip()}')
        if cur and prev and cur[0] == prev[0] and cur[1] != prev[1]:
            raise SystemExit(f'{name}.md: put a line of text between the numbered and bulleted lists: {line.strip()}')
        prev = cur


def build_page(name, i, metas, index):
    meta, md = parse_front(read(SRC / 'content' / f'{name}.md'))
    check_lists(name, md)
    md = preprocess(md)
    parts = re.split(r'^## (.+)$', md, flags=re.M)
    intro = parts[0]
    secs = []
    for k in range(1, len(parts), 2):
        head = parts[k]
        title, chip = (head.split(' | ') + [None])[:2]
        secs.append((title.strip(), (chip or title).strip(), parts[k + 1]))
    mdx = lambda s: tables(figures(markdown.markdown(s, extensions=['tables'])))
    body_parts = []
    if intro.strip():
        body_parts.append(mdx(intro))
    chips = []
    for n, (title, chip, content) in enumerate(secs):
        sid = slug(title)
        inner = mdx(content)
        chips.append(f'<a class="chip" href="#{sid}">{html.escape(chip)}</a>')
        is_open = ' open' if n == 0 else ''
        body_parts.append(f'<details class="sec" id="{sid}"{is_open}><summary><h2>{inline_md(title)}</h2>{ICON["chev"]}</summary><div class="body">{inner}</div></details>')
        index.append({'page': name, 'pageTitle': meta['title'], 'title': re.sub(r'<[^>]+>', '', inline_md(title)), 'url': f'{name}.html#{sid}', 'text': text_of(inner)})
    if intro.strip() and name == 'emergency':
        chips.insert(0, '<a class="chip" href="#roadside">Roadside</a>')
        index.append({'page': name, 'pageTitle': meta['title'], 'title': 'BYD 24/7 Roadside Assistance', 'url': 'emergency.html#roadside', 'text': text_of(ROADSIDE) + ' tow towing hotline call help breakdown'})
    prev_ = PAGES[i - 1] if i > 0 else None
    next_ = PAGES[i + 1] if i + 1 < len(PAGES) else None
    pager = '<nav class="pager" aria-label="More pages">'
    if prev_:
        pager += f'<a class="prev" href="{prev_}.html"><span>‹ Previous</span>{html.escape(metas[prev_]["title"])}</a>'
    if next_:
        pager += f'<a class="next" href="{next_}.html"><span>Next ›</span>{html.escape(metas[next_]["title"])}</a>'
    pager += '</nav>'
    top = f'''<header class="top">
  <div class="top-row"><a class="back" href="./"><span aria-hidden="true">‹</span> Home</a>
  <div class="actions">{THEME_BTN}<a class="icon-btn" href="./#search" aria-label="Search the guide">{ICON["search"]}</a></div></div>
  <h1>{html.escape(meta["title"])}</h1>
  <nav class="chips" aria-label="Jump to section">{"".join(chips)}</nav>
</header>'''
    body = top + '\n<main>\n' + '\n'.join(body_parts) + '\n' + pager + '\n</main>\n<footer>Unofficial guide based on the BYD Sealion 6 DM-i owner\'s manual. Not affiliated with BYD.</footer>'
    write(OUT / f'{name}.html', page_shell(f'{meta["title"]} · Sealion 6 Guide', body, meta['desc']))


def build_home(metas):
    nav = ''.join(
        f'<a href="{p}.html"><span class="ic">{ICON[metas[p]["icon"]]}</span><span class="t"><b>{html.escape(metas[p]["title"])}</b><span>{html.escape(metas[p]["desc"])}</span></span><span class="go" aria-hidden="true">›</span></a>'
        for p in PAGES)
    sos = [
        ('r', 'tire', 'Flat tire', 'emergency.html#flat-tire'),
        ('r', 'alert', 'Warning light on', 'lights.html'),
        ('r', 'key', "Won't start / dead key", 'keys.html#key-fob-battery-low-or-dead'),
        ('r', 'tow', 'Need a tow', 'emergency.html#towing'),
        ('a', 'temp', 'Engine overheating', 'emergency.html#engine-overheating'),
        ('a', 'drop', 'Flooded road', 'emergency.html#floods-and-collisions'),
    ]
    sos_html = ''.join(f'<a class="{c}" href="{u}">{ICON[i]}<span>{t}</span></a>' for c, i, t, u in sos)
    body = f'''<header class="home-top">
  <div class="top-row"><span class="brand">Sealion 6 DM-i</span>
  <div class="actions"><span class="pill pending" id="offline"><i></i>Saving for offline…</span>{THEME_BTN}</div></div>
  <h1>Owner's Guide</h1>
  <div class="search" id="search">{ICON["search"]}<label for="q" class="sr">Search the guide</label><input id="q" type="search" placeholder="Search: tire pressure, V2L, lights…" autocomplete="off" enterkeyhint="search"><button type="button" class="clear" id="clear" aria-label="Clear search" hidden>×</button></div>
</header>
<main class="home">
<div id="results" hidden aria-live="polite"></div>
<div id="homeContent" style="display:flex;flex-direction:column;gap:12px">
  <div class="roadside"><div class="call-mini"><div style="flex:1;display:flex;flex-direction:column;gap:3px"><span class="label">BYD 24/7 Roadside</span><span class="num">0917 178 7434</span><span class="sub">Calls &amp; Viber · free towing up to ₱5,000</span></div><a class="call-circle" href="tel:+639171787434" aria-label="Call BYD roadside assistance">{ICON["phone"]}</a></div></div>
  <h2 class="h">In an emergency</h2>
  <div class="sos">{sos_html}</div>
  <h2 class="h">Browse the guide</h2>
  <nav class="nav" aria-label="Guide sections">{nav}</nav>
  <h2 class="h">Quick facts</h2>
  <div class="facts"><div><span>Tire pressure</span><b>250 kPa</b><span>≈ 36 psi, cold</span></div><div><span>Fuel</span><b>RON 91+</b><span>Regular is fine</span></div><div><span>Engine oil</span><b>0W-20</b><span>3.3 L w/ filter</span></div></div>
  <h2 class="h">Appearance</h2>
  <div class="card">
    <div class="seg" role="radiogroup" aria-label="Theme"><button type="button" role="radio" data-theme-set="auto" aria-checked="true">Auto</button><button type="button" role="radio" data-theme-set="light" aria-checked="false">Light</button><button type="button" role="radio" data-theme-set="dark" aria-checked="false">Dark</button></div>
    <p class="note">Saved on this phone. Auto follows your phone's setting.</p>
  </div>
  <div class="card"><b style="font-size:15px">Use it like an app, even offline</b><p class="note"><b>iPhone:</b> open in Safari, tap Share › Add to Home Screen.<br><b>Android:</b> open in Chrome, tap ⋮ › Install app (or Add to Home screen).</p></div>
</div>
</main>
<footer>Unofficial guide based on the BYD Sealion 6 DM-i owner's manual. Not affiliated with BYD. Your car's software may differ; when in doubt, ask your BYD dealer.</footer>'''
    write(OUT / 'index.html', page_shell("Sealion 6 Owner's Guide", body, 'Simplified BYD Sealion 6 DM-i owner\'s guide', home=True))


IMG_SIZES = {}


def images():
    (OUT / 'img').mkdir(parents=True, exist_ok=True)
    for f in sorted(CROPS.glob('*.png')):
        im = Image.open(f).convert('RGB')
        big = f.stem.startswith('warning_lights') or f.stem in ('cluster', 'dashboard', 'ev_mode_levers', 'light_stalk', 'tailgate_buttons')
        maxw = 1240 if big else 900
        if im.width > maxw:
            im = im.resize((maxw, round(im.height * maxw / im.width)), Image.LANCZOS)
        dst = OUT / 'img' / f'{f.stem}.webp'
        im.save(dst, 'WEBP', quality=82 if not f.stem.startswith('warning') else 88, method=6)
        IMG_SIZES[f'img/{f.stem}.webp'] = im.size


# App icon: the white car in icon/car.png (exported at 1024 px from icon/car.svg) on a teal gradient.
def icons():
    d = OUT / 'icons'
    d.mkdir(parents=True, exist_ok=True)
    S = 1024
    car = Image.open(SRC / 'icon' / 'car.png').convert('RGBA')
    car = car.crop(car.getbbox())
    top, bottom = (19, 131, 138), (5, 47, 54)

    def make(size, width=0.735, radius=224):
        im = Image.new('RGBA', (S, S))
        dr = ImageDraw.Draw(im)
        for y in range(S):
            dr.line([(0, y), (S, y)], fill=tuple(round(a + (b - a) * y / (S - 1)) for a, b in zip(top, bottom)) + (255,))
        w = round(S * width)
        c = car.resize((w, round(car.height * w / car.width)), Image.LANCZOS)
        im.alpha_composite(c, ((S - c.width) // 2, (S - c.height) // 2))
        if radius:
            mask = Image.new('L', (S, S), 0)
            ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], radius=radius, fill=255)
            im.putalpha(mask)
        return im.resize((size, size), Image.LANCZOS)

    make(192).save(d / 'icon-192.png')
    make(512).save(d / 'icon-512.png')
    # Android crops this one, so the car stays inside the middle 80%.
    make(512, width=0.62, radius=0).save(d / 'icon-maskable-512.png')
    make(180, radius=0).convert('RGB').save(d / 'apple-touch-icon.png')
    make(32, width=0.88).save(d / 'favicon-32.png')


def main():
    global OUT
    ap = argparse.ArgumentParser(description='Build the Sealion 6 guide site')
    ap.add_argument('--out', help='output folder (default: sealion6-guide/ next to this folder)')
    args = ap.parse_args()
    if args.out:
        OUT = Path(args.out).resolve()
    if OUT.exists() and any(OUT.iterdir()) and not (OUT / MARKER).exists():
        sys.exit(f'Refusing to wipe {OUT}: it has files this build did not create. Use --out to pick another folder.')
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    write(OUT / MARKER, 'Generated by sealion6-guide-src/build.py. Do not edit files in this folder by hand.\n')
    (OUT / 'assets').mkdir()
    images()
    icons()
    metas = {p: parse_front(read(SRC / 'content' / f'{p}.md'))[0] for p in PAGES}
    index = []
    for i, p in enumerate(PAGES):
        build_page(p, i, metas, index)
    build_home(metas)
    shutil.copy(SRC / 'assets' / 'style.css', OUT / 'assets' / 'style.css')
    shutil.copy(SRC / 'assets' / 'app.js', OUT / 'assets' / 'app.js')
    write(OUT / 'assets' / 'search.json', json.dumps(index, ensure_ascii=False))
    manifest = {
        'name': "Sealion 6 Owner's Guide", 'short_name': 'Sealion 6',
        'description': "Simplified BYD Sealion 6 DM-i owner's guide, works offline",
        'start_url': './', 'scope': './', 'display': 'standalone',
        'background_color': '#F3F5F6', 'theme_color': '#0B4F55',
        'icons': [
            {'src': 'icons/icon-192.png', 'sizes': '192x192', 'type': 'image/png'},
            {'src': 'icons/icon-512.png', 'sizes': '512x512', 'type': 'image/png'},
            {'src': 'icons/icon-maskable-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'maskable'},
        ],
    }
    write(OUT / 'manifest.json', json.dumps(manifest, indent=2))
    write(OUT / '.nojekyll', '')
    # version hash over all content
    files = sorted(p for p in OUT.rglob('*') if p.is_file() and p.name not in ('sw.js', MARKER))
    hsh = hashlib.sha256()
    for p in files:
        hsh.update(p.relative_to(OUT).as_posix().encode()); hsh.update(p.read_bytes())
    ver = hsh.hexdigest()[:10]
    for p in OUT.glob('*.html'):
        write(p, read(p).replace('{V}', ver))
    precache = ['./'] + [p.relative_to(OUT).as_posix() for p in files if p.name != '.nojekyll']
    precache = [u.replace('assets/style.css', f'assets/style.css?v={ver}').replace('assets/app.js', f'assets/app.js?v={ver}') for u in precache]
    sw = read(SRC / 'sw.template.js').replace('__VERSION__', ver).replace('__PRECACHE__', json.dumps(precache, indent=1))
    write(OUT / 'sw.js', sw)
    total = sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())
    print(f'built {len(precache)} cached files, version {ver}, total {total/1024:.0f} KB, {len(index)} search entries')


if __name__ == '__main__':
    main()
