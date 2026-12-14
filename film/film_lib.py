"""Shared helpers to film demo videos from the game page, frame by frame."""
import asyncio, os, subprocess, shutil
from playwright.async_api import async_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 30
W, H, DSF = 1280, 720, 1.5  # -> 1920 x 1080
SRC = 'Game: Points of Failure · based on Haque, Eisold & Bešinović (2026), Transportation Research Part A 211, 105085. Fictional station and timetable; simplified dispatcher.'

FONTS = '\n'.join(
    ["@font-face{font-family:Barlow;font-weight:%d;src:url(file://__FONTS__/fontsource-barlow-5.3.1/files/barlow-latin-%d-normal.woff2) format('woff2')}" % (w, w) for w in (400, 500, 600, 700)] +
    ["@font-face{font-family:'Barlow Condensed';font-weight:%d;src:url(file://__FONTS__/fontsource-barlow-condensed-5.3.1/files/barlow-condensed-latin-%d-normal.woff2) format('woff2')}" % (w, w) for w in (500, 600, 700)])

FILM_CSS = FONTS + r"""
body.film header, body.film main, body.film footer, body.film .legend, body.film #set, body.film #scen, body.film .ctl{display:none!important}
body.film{background:#0d1315}
body.film .panelband{padding:22px 0 0;background:radial-gradient(ellipse at 50% 0%,#18252a 0%,#0d1315 70%)}
body.film .wrap{max-width:1080px}
body.film .bar{padding:6px 4px}
body.film .clock{font-size:34px}
body.film #status{font-size:17px;color:#c8d4d8}
body.film .livefig{height:92px}
body.film .live{margin-top:2px}
#cap{position:fixed;left:0;right:0;bottom:0;height:96px;display:flex;align-items:center;gap:22px;padding:0 64px;background:rgba(9,13,15,.94);border-top:2px solid #ffd23f;font:500 25px/1.3 Barlow,sans-serif;color:#f2f6f7}
#cap .tag{flex:none;font:600 18px "Barlow Condensed",sans-serif;color:#1a1400;background:#ffd23f;border-radius:6px;padding:4px 10px}
#cap:empty{display:none}
#card{position:fixed;inset:0;z-index:10;display:none;flex-direction:column;justify-content:center;padding:0 120px;background:radial-gradient(ellipse at 70% 30%,#1b2a30 0%,#0d1315 70%);color:#e9eff1;font-family:Barlow,sans-serif}
#card.on{display:flex}
#card .k{font:600 26px "Barlow Condensed",sans-serif;color:#ffd23f;margin-bottom:10px}
#card h1{font:700 76px/1.02 "Barlow Condensed",sans-serif;margin:0 0 18px;letter-spacing:-.01em;max-width:1000px}
#card p{font-size:28px;line-height:1.4;max-width:980px;margin:0 0 14px;color:#c8d4d8}
#card .rule{width:120px;height:6px;background:#ffd23f;border-radius:3px;margin-bottom:26px}
#card .src{position:absolute;left:120px;bottom:48px;font-size:17px;color:#8fa1a7;max-width:1000px}
#card table{border-collapse:collapse;font-size:27px;margin-top:6px}
#card td,#card th{padding:10px 30px 10px 0;text-align:right;border-bottom:1px solid #2a373c}
#card th{font:500 20px Barlow,sans-serif;color:#8fa1a7}
#card td:first-child,#card th:first-child{text-align:left;white-space:nowrap}
#card td{font-family:"Barlow Condensed",sans-serif;font-size:32px}
#card .good{color:#7fe0a0}
#card .bad{color:#ff6b5e}
#card .big{font:700 120px/1 "Barlow Condensed",sans-serif;color:#3ad0e8}
#card .bars{display:grid;grid-template-columns:auto 1fr auto;gap:10px 18px;align-items:center;max-width:1300px;font-size:24px}
#card .bars .b{height:20px;border-radius:4px}
#card .bars .n{font:600 25px "Barlow Condensed",sans-serif;text-align:right}
#card .bars .d{grid-column:1/4;font:600 21px "Barlow Condensed",sans-serif;color:#e9eff1;margin-top:6px}
"""

FILM_CSS = FILM_CSS.replace('__FONTS__', HERE + '/fonts')


async def open_page(p, setup_js):
    b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    pg = await b.new_page(viewport={'width': W, 'height': H}, device_scale_factor=DSF)
    await pg.goto('file://' + HERE + '/film.html')
    await pg.wait_for_timeout(600)
    await pg.add_style_tag(content=FILM_CSS)
    await pg.evaluate('document.fonts.ready'); await pg.wait_for_timeout(300)
    await pg.evaluate("""() => {
      document.body.classList.add('film');
      document.body.insertAdjacentHTML('beforeend', '<div id="cap"></div><div id="card"></div>');
      const g = window.__g; g.S.lang = 'en'; g.go(1); g.setPlay(false);
    }""")
    await pg.evaluate(setup_js)
    await pg.wait_for_timeout(300)
    return b, pg


async def frame(pg, path, t=None, cap='', tag='', ring=None, card=None):
    await pg.evaluate("""([t, cap, tag, ring, card]) => {
      const g = window.__g;
      if (t !== null) { g.view.t = t; g.drawPanel(); }
      const svg = document.getElementById('pan');
      if (ring) for (const [x, y] of ring) svg.insertAdjacentHTML('beforeend',
        `<circle cx="${x}" cy="${y}" r="24" fill="none" stroke="#ffd23f" stroke-width="3.5" stroke-dasharray="7 5"/>`);
      document.getElementById('cap').innerHTML = cap ? (tag ? `<span class="tag">${tag}</span>` : '') + `<span>${cap}</span>` : '';
      const c = document.getElementById('card');
      if (card) { c.innerHTML = card; c.classList.add('on'); } else c.classList.remove('on');
    }""", [t, cap, tag, ring, card])
    await pg.screenshot(path=path, type='jpeg', quality=92)


def _ff(args):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error'] + args, check=True)


def encode(frames_dir, out, n, fade=0.4):
    dur = n / FPS
    tmp = out.replace('.mp4', '.tmp.mp4')
    _ff(['-framerate', str(FPS), '-i', f'{frames_dir}/%05d.jpg', '-vf',
         f"fade=t=in:st=0:d={fade},fade=t=out:st={max(0, dur - fade):.3f}:d={fade},format=yuv420p",
         '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-r', str(FPS), tmp])
    os.replace(tmp, out)


def still(img, out, secs, fade=0.5):
    tmp = out.replace('.mp4', '.tmp.mp4')
    _ff(['-framerate', str(FPS), '-i', img, '-vf',
         f"format=yuv420p,loop=-1:1,trim=duration={secs},fade=t=in:st=0:d={fade},fade=t=out:st={secs - fade}:d={fade}",
         '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-r', str(FPS), tmp])
    os.replace(tmp, out)


def cap_at(caps, t):
    """caps: list of (sim time, text, tag); the latest one whose time has passed is shown"""
    c = caps[0]
    for x in caps:
        if t >= x[0]: c = x
    return c


async def render(pg, scenes, sdir, outfile):
    """scenes: list of dicts. Card scene: {name, card, secs}. Replay scene: {name, view_js, segs, caps, rings, ring_until}."""
    os.makedirs(sdir, exist_ok=True)
    files = []
    for sc in scenes:
        out = f"{sdir}/{sc['name']}.mp4"
        if 'card' in sc:
            img = f"{sdir}/{sc['name']}.jpg"
            await frame(pg, img, None, card=sc['card'])
            still(img, out, sc['secs'])
        else:
            await pg.evaluate(sc['view_js'])
            d = f"{sdir}/frames_{sc['name']}"; shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
            times = []
            for (a, z, sp) in sc['segs']:
                times += [a + k * sp / FPS for k in range(int((z - a) / sp * FPS))]
            times = [sc['segs'][0][0]] * int(1.5 * FPS) + times
            for i, t in enumerate(times):
                c = cap_at(sc['caps'], t)
                ring = sc.get('rings') if t < sc.get('ring_until', -1) else None
                await frame(pg, f'{d}/{i:05d}.jpg', t, c[1], c[2], ring=ring)
            encode(d, out, n=len(times))
            shutil.rmtree(d)
        files.append(out)
        print('done', sc['name'], flush=True)
    lst = f'{sdir}/list.txt'
    open(lst, 'w').write(''.join(f"file '{f}'\n" for f in files))
    tmp = outfile.replace('.mp4', '.tmp.mp4')
    _ff(['-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', '-movflags', '+faststart', tmp])
    os.replace(tmp, outfile)
    print('finished', outfile)


def f1(v):
    return f'{v:.0f}' if abs(v) >= 10 else f'{v:.1f}'.rstrip('0').rstrip('.')
