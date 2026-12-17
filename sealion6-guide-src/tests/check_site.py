#!/usr/bin/env python3
"""End-to-end checks for the built Sealion 6 guide, in a phone-sized browser.

Usage:  python sealion6-guide-src/tests/check_site.py               # checks sealion6-guide/
        python sealion6-guide-src/tests/check_site.py --dir DIR     # checks another build
        python sealion6-guide-src/tests/check_site.py --shots       # also save screenshots

Serves the build under a sub-path (/sealion6-guide/) like GitHub Pages,
then checks: links and #anchors, every image loads, search, theme switching and
memory, section chips, picture zoom, and that every page works offline.
Exits non-zero if anything fails. Needs: pip install playwright && playwright install chromium
"""
import argparse, asyncio, functools, http.server, sys, threading
from pathlib import Path
from urllib.parse import urljoin, urldefrag

HERE = Path(__file__).resolve().parent
PAGES = ['', 'keys.html', 'driving.html', 'charging.html', 'controls.html', 'assists.html', 'lights.html',
         'emergency.html', 'maintenance.html', 'tips.html']


def serve(site_dir):
    prefix = '/sealion6-guide'
    class Quiet(http.server.SimpleHTTPRequestHandler):
        # Set here because Windows can have other types for these in its registry.
        extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                          '.js': 'text/javascript', '.css': 'text/css', '.html': 'text/html',
                          '.json': 'application/json', '.webp': 'image/webp', '.png': 'image/png'}
        def send_head(self):
            if not self.path.startswith(prefix + '/'):
                self.send_error(404)
                return None
            return super().send_head()
        def translate_path(self, path):
            return super().translate_path(path[len(prefix):])
        def log_message(self, *a):
            pass
    handler = functools.partial(Quiet, directory=str(Path(site_dir).resolve()))
    httpd = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f'http://localhost:{httpd.server_address[1]}/sealion6-guide/'


async def run(base, shots_dir):
    from playwright.async_api import async_playwright
    fails = []
    def check(ok, msg):
        print(('  ok   ' if ok else '  FAIL ') + msg)
        if not ok:
            fails.append(msg)

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                        is_mobile=True, has_touch=True, color_scheme='light')
        page = await ctx.new_page()
        errors = []
        page.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda e: errors.append(str(e)))

        print('Links, anchors and images')
        bad = []
        for pg in PAGES:
            await page.goto(base + pg)
            await page.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true);"
                                "document.querySelectorAll('img').forEach(i=>i.loading='eager')")
            await page.wait_for_timeout(600)
            for src, w in await page.eval_on_selector_all('main img', 'e=>e.map(i=>[i.getAttribute("src"),i.naturalWidth])'):
                if w == 0:
                    bad.append(f'{pg or "index"}: image failed {src}')
            for h in await page.eval_on_selector_all('a[href]', 'e=>e.map(a=>a.getAttribute("href"))'):
                if h.startswith(('http', 'tel:', 'mailto:')):
                    continue
                url, frag = urldefrag(urljoin(base + pg, h))
                r = await ctx.request.get(url)
                if r.status != 200:
                    bad.append(f'{pg or "index"}: {h} -> HTTP {r.status}')
                elif frag and frag != 'search' and f'id="{frag}"' not in await r.text():
                    bad.append(f'{pg or "index"}: missing anchor {h}')
        check(not bad, 'all links, anchors and images resolve' + ('' if not bad else ': ' + '; '.join(bad)))

        print('Search')
        await page.goto(base)
        for term in ['tire', 'v2l', 'coding', 'nfc', 'overheat', 'tailgate', 'wiper', 'window lock', 'hood']:
            await page.fill('#q', term)
            await page.wait_for_timeout(250)
            check(await page.locator('#results .group a').count() > 0, f'search "{term}" finds results')
        await page.fill('#q', 'key a')
        await page.wait_for_timeout(250)
        shown = await page.locator('#results').inner_text()
        check(await page.locator('#results mark').count() > 0 and '<' not in shown and '>' not in shown,
              'several search words highlight cleanly')
        await page.fill('#q', 'zzzz')
        await page.wait_for_timeout(250)
        check(await page.locator('#results .empty').count() == 1, 'no-match message shows')
        await page.fill('#q', '')

        print('Theme')
        await page.click('[data-theme-set="dark"]')
        await page.goto(base + 'keys.html')
        check(await page.evaluate('document.documentElement.dataset.theme') == 'dark', 'dark choice remembered on another page')
        await page.click('[data-theme-toggle]')
        check(await page.evaluate('document.documentElement.dataset.theme') == 'light', 'header button toggles to light')
        check(await page.evaluate("localStorage.getItem('sealion6-theme')") == 'light', 'choice saved in localStorage')
        await page.goto(base)
        await page.click('[data-theme-set="auto"]')
        await page.emulate_media(color_scheme='dark')
        await page.wait_for_timeout(150)
        check(await page.evaluate('document.documentElement.dataset.theme') == 'dark', 'Auto follows the phone setting')
        await page.emulate_media(color_scheme='light')

        print('Sections and zoom')
        await page.goto(base + 'emergency.html')
        await page.click('.chip:has-text("Towing")')
        await page.wait_for_timeout(400)
        check(await page.evaluate("document.getElementById('towing').open"), 'chip opens its section')
        await page.goto(base + 'keys.html#key-fob-battery-low-or-dead')
        await page.wait_for_timeout(300)
        check(await page.evaluate("document.getElementById('key-fob-battery-low-or-dead').open"), '#hash opens its section')
        await page.goto(base + 'lights.html')
        await page.click('#full-chart-from-the-manual summary')
        await page.click('#full-chart-from-the-manual .zoom >> nth=0')
        await page.wait_for_timeout(300)
        check(await page.is_visible('#lightbox'), 'picture zoom opens')
        await page.click('[data-close]')

        if shots_dir:
            shots_dir.mkdir(parents=True, exist_ok=True)
            for pg, name in [('', 'home'), ('emergency.html', 'emergency'), ('lights.html', 'lights')]:
                for scheme in ['light', 'dark']:
                    await page.evaluate(f"localStorage.setItem('sealion6-theme','{scheme}')")
                    await page.goto(base + pg)
                    await page.wait_for_timeout(300)
                    await page.screenshot(path=str(shots_dir / f'{name}-{scheme}.png'), full_page=True)
            await page.evaluate("localStorage.setItem('sealion6-theme','auto')")
            print(f'  screenshots saved to {shots_dir}')

        print('Offline')
        await page.goto(base)
        await page.evaluate('navigator.serviceWorker.ready.then(()=>true)')
        await page.wait_for_timeout(1500)
        await page.reload()
        await page.wait_for_timeout(500)
        check(await page.evaluate('!!navigator.serviceWorker.controller'), 'service worker installed and in control')
        await ctx.set_offline(True)
        off_bad = []
        for pg in PAGES + ['assets/search.json', 'img/warning_lights_2.webp']:
            try:
                r = await page.goto(base + pg)
                if not r or r.status != 200:
                    off_bad.append(pg or 'index')
            except Exception:
                off_bad.append(pg or 'index')
        check(not off_bad, 'every page loads with no connection' + ('' if not off_bad else ': ' + ', '.join(off_bad)))
        await page.goto(base)
        await page.fill('#q', 'flat')
        await page.wait_for_timeout(300)
        check(await page.locator('#results .group a').count() > 0, 'search works offline')
        await ctx.set_offline(False)

        check(not errors, 'no JavaScript errors' + ('' if not errors else ': ' + ' | '.join(errors[:5])))
        await browser.close()
    return fails


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', default=str(HERE.parent.parent / 'sealion6-guide'), help='built site folder')
    ap.add_argument('--shots', action='store_true', help='save screenshots to sealion6-guide-src/tests/shots/')
    a = ap.parse_args()
    if not (Path(a.dir) / 'index.html').exists():
        sys.exit(f'No build found in {a.dir}. Run: python sealion6-guide-src/build.py')
    httpd, base = serve(a.dir)
    try:
        fails = asyncio.run(run(base, HERE / 'shots' if a.shots else None))
    finally:
        httpd.shutdown()
    print('\nALL CHECKS PASSED' if not fails else f'\n{len(fails)} CHECK(S) FAILED')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
