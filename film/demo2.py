"""Film 'One switch, one weak spot' from the game, frame by frame.
Usage: python3 film.py test   -> a few still frames to check
       python3 film.py all    -> render every scene to scenes/*.mp4 and join them
"""
import asyncio, json, os, subprocess, sys, shutil
from playwright.async_api import async_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 30
W, H, DSF = 1280, 720, 1.5  # -> 1920 x 1080

FILM_CSS = r"""
@font-face{font-family:Barlow;font-weight:400;src:url(file://__FONTS__/fontsource-barlow-5.3.1/files/barlow-latin-400-normal.woff2) format('woff2')}
@font-face{font-family:Barlow;font-weight:500;src:url(file://__FONTS__/fontsource-barlow-5.3.1/files/barlow-latin-500-normal.woff2) format('woff2')}
@font-face{font-family:Barlow;font-weight:600;src:url(file://__FONTS__/fontsource-barlow-5.3.1/files/barlow-latin-600-normal.woff2) format('woff2')}
@font-face{font-family:Barlow;font-weight:700;src:url(file://__FONTS__/fontsource-barlow-5.3.1/files/barlow-latin-700-normal.woff2) format('woff2')}
@font-face{font-family:'Barlow Condensed';font-weight:500;src:url(file://__FONTS__/fontsource-barlow-condensed-5.3.1/files/barlow-condensed-latin-500-normal.woff2) format('woff2')}
@font-face{font-family:'Barlow Condensed';font-weight:600;src:url(file://__FONTS__/fontsource-barlow-condensed-5.3.1/files/barlow-condensed-latin-600-normal.woff2) format('woff2')}
@font-face{font-family:'Barlow Condensed';font-weight:700;src:url(file://__FONTS__/fontsource-barlow-condensed-5.3.1/files/barlow-condensed-latin-700-normal.woff2) format('woff2')}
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
#card h1{font:700 76px/1.02 "Barlow Condensed",sans-serif;margin:0 0 18px;letter-spacing:-.01em;max-width:950px}
#card p{font-size:28px;line-height:1.4;max-width:900px;margin:0 0 14px;color:#c8d4d8}
#card .rule{width:120px;height:6px;background:#ffd23f;border-radius:3px;margin-bottom:26px}
#card .src{position:absolute;left:120px;bottom:48px;font-size:17px;color:#8fa1a7;max-width:1000px}
#card table{border-collapse:collapse;font-size:27px;margin-top:6px}
#card td,#card th{padding:10px 26px 10px 0;text-align:right;border-bottom:1px solid #2a373c}
#card th{font:500 20px Barlow,sans-serif;color:#8fa1a7}
#card td:first-child,#card th:first-child{text-align:left}
#card td{font-family:"Barlow Condensed",sans-serif;font-size:32px}
#card .good{color:#7fe0a0}
#card .big{font:700 120px/1 "Barlow Condensed",sans-serif;color:#3ad0e8}
"""

FILM_CSS = FILM_CSS.replace('__FONTS__', HERE + '/fonts')

SRC = 'Game: Points of Failure · based on Haque, Eisold & Bešinović (2026), Transportation Research Part A 211, 105085. Fictional station and timetable; simplified dispatcher.'


async def setup(pg):
    await pg.goto('file://' + HERE + '/film.html')
    await pg.wait_for_timeout(600)
    await pg.add_style_tag(content=FILM_CSS)
    await pg.evaluate('document.fonts.ready'); await pg.wait_for_timeout(300)
    await pg.evaluate("""() => {
      document.body.classList.add('film');
      document.body.insertAdjacentHTML('beforeend', '<div id="cap"></div><div id="card"></div>');
      const g = window.__g; g.S.lang = 'en'; g.go(1); g.setPlay(false);
      g.lv = g.LV[1]; g.o = g.evalC([], g.lv); g.y = g.evalC(['EXo'], g.lv);
      g.inst = g.lv.instances[0];
    }""")
    await pg.wait_for_timeout(300)


async def frame(pg, path, t=None, cap='', tag='', ring=None, card=None):
    await pg.evaluate("""([t, cap, tag, ring, card]) => {
      const g = window.__g;
      if (t !== null) { g.view.t = t; g.drawPanel(); }
      const svg = document.getElementById('pan');
      if (ring) for (const [x, y, label] of ring) svg.insertAdjacentHTML('beforeend',
        `<circle cx="${x}" cy="${y}" r="24" fill="none" stroke="#ffd23f" stroke-width="3.5" stroke-dasharray="7 5"/>` +
        (label ? `<text x="${x}" y="${y + 46}" text-anchor="middle" style="fill:#ffd23f;font-size:17px;font-weight:700">${label}</text>` : ''));
      document.getElementById('cap').innerHTML = cap ? (tag ? `<span class="tag">${tag}</span>` : '') + `<span>${cap}</span>` : '';
      const c = document.getElementById('card');
      if (card) { c.innerHTML = card; c.classList.add('on'); } else c.classList.remove('on');
    }""", [t, cap, tag, ring, card])
    await pg.screenshot(path=path, type='jpeg', quality=92)


def encode(frames_dir, out, fade_in=0.4, fade_out=0.4, n=None):
    dur = n / FPS
    vf = f"fade=t=in:st=0:d={fade_in},fade=t=out:st={max(0, dur - fade_out):.3f}:d={fade_out},format=yuv420p"
    tmp = out.replace('.mp4', '.tmp.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', f'{frames_dir}/%05d.jpg',
                    '-vf', vf, '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-r', str(FPS), tmp], check=True)
    os.replace(tmp, out)


def still(img, out, secs, fade_in=0.5, fade_out=0.5):
    tmp = out.replace('.mp4', '.tmp.mp4')
    vf = f"format=yuv420p,loop=-1:1,trim=duration={secs},fade=t=in:st=0:d={fade_in},fade=t=out:st={secs - fade_out}:d={fade_out}"
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', img, '-vf', vf,
                    '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-r', str(FPS), tmp], check=True)
    os.replace(tmp, out)


def hhmm(t):
    m = round(360 + t); return f'{m // 60:02d}:{m % 60:02d}'


async def main(mode):
    os.makedirs(HERE + '/scenes', exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        pg = await b.new_page(viewport={'width': W, 'height': H}, device_scale_factor=DSF)
        await setup(pg)
        nums = await pg.evaluate("""() => { const g = window.__g, f = e => ({ OIS: e.OIS, nC: e.nC, nD: e.nD, totD: e.totD, rec: e.rec, sumP: e.sumP, nR: e.nR }); return { o: f(g.o), y: f(g.y) }; }""")
        print(json.dumps(nums))
        o, y = nums['o'], nums['y']
        red = round(100 * (1 - y['OIS'] / o['OIS']))

        # ---------- scene definitions ----------
        E2 = [880, 210, '']
        def view_original():
            return pg.evaluate("() => { const g = window.__g; g.replay(g.o.L, g.o.runs[0].res, g.inst, null); g.setPlay(false); }")
        def view_upgraded():
            return pg.evaluate("() => { const g = window.__g; g.replay(g.y.L, g.y.runs[0].res, g.inst, g.o.runs[0].res); g.setPlay(false); }")

        # sim time is minutes after 06:00; the failure runs 80..125 (07:20-08:05)
        caps_orig = [
            (0, 'Morning peak at Weichenau Hbf. Every train leaving towards Ostbrück has to pass switch E2.', 'Original layout'),
            (10, '07:20  Switch E2 fails for 45 minutes. In this layout there is no other way out to the east.', 'Original layout'),
            (18, 'Eastbound trains stay on tracks 4–6, and arrivals from the west wait at home signal A.', 'Original layout'),
            (32, 'Regional trains that should turn back east from tracks 1–2 cannot leave either: they are cancelled.', 'Original layout'),
            (55, '08:05  E2 is repaired. The queue of delayed trains takes almost an hour to clear.', 'Original layout'),
        ]
        caps_up = [
            (0, 'Same failure, same timetable, now with a new outer crossover at the east end.', 'Upgraded layout'),
            (12, 'Regional trains turning on tracks 1–2 can now leave past E2, through E1 and the new crossover.', 'Upgraded layout'),
            (32, 'But eastbound trains on tracks 4–6 still wait: from that side, the crossover cannot be reached.', 'Upgraded layout'),
            (44, 'The cyan curve (upgraded) stays above the grey one (original): three trains run instead of being cancelled.', 'Upgraded layout'),
            (55, '08:05  E2 is repaired. Delays are exactly as before, but only one train was cancelled instead of four.', 'Upgraded layout'),
        ]
        def cap_at(caps, t, t0):
            c = caps[0]
            for x in caps:
                if t - t0 >= x[0]: c = x
            return c

        card_title = f"""<div class="k">Station resilience · demo 2</div><h1>One switch,<br>one weak spot</h1><div class="rule"></div>
          <p>What happens when the only exit switch of a station fails, and what one well-placed crossover changes.</p><div class="src">{SRC}</div>"""
        card_fix = """<div class="k">The fix</div><h1>An outer crossover at the east end</h1><div class="rule"></div>
          <p>Cost in the game: 4 M€. It gives trains on tracks 1–3 a second way out to the east, around switch E2.</p>
          <p>Same failure, same timetable, same dispatcher. Only the track layout changes.</p>"""
        def f1(v): return f'{v:.0f}' if abs(v) >= 10 else f'{v:.1f}'.rstrip('0').rstrip('.')
        def ch(a, b): return f'{round(100 * (b - a) / a):+d}%' if a else '–'
        rows = [('Impact score (OIS)', 'OIS'), ('Cancelled trains', 'nC'), ('Delayed trains', 'nD'), ('Total delay (min)', 'totD'), ('Recovery time (min)', 'rec')]
        card_res = f"""<div class="k">Result · switch E2 fails 07:20–08:05</div>
          <div style="display:flex;gap:70px;align-items:flex-start;flex-wrap:wrap"><div><div class="big">−{red}%</div><p style="margin-top:8px">operational impact</p></div>
          <table><tr><th></th><th>Original</th><th>Upgraded</th><th>Change</th></tr>{''.join(f'<tr><td>{l}</td><td>{f1(o[k])}</td><td>{f1(y[k])}</td><td class="{'good' if y[k] < o[k] else ''}">{ch(o[k], y[k]) if y[k] != o[k] else '±0%'}</td></tr>' for l, k in rows)}</table></div>
          <p style="margin-top:22px;font-size:26px">The whole gain comes from three cancellations avoided. Delays did not change at all.</p>
          <p style="font-size:20px;color:#8fa1a7">OIS = 0.25 × route changes + 2 × platform tracks moved + 15 × delayed trains + 120 × cancellations (weights from the paper).</p>"""
        card_end = f"""<div class="k">Take-away</div><h1>Resilience is a property of the layout</h1><div class="rule"></div>
          <p>Redundancy only helps the trains that can reach it. A crossover's direction decides which trains get a detour: here, only one side of the station.</p>
          <p style="color:#ffd23f">For discussion: the impact score fell by more than half, yet no passenger arrived any earlier. Does the score measure what matters? And what would protect tracks 4–6?</p><div class="src">{SRC}</div>"""

        scenes = []
        def S(name, **kw): scenes.append((name, kw))
        S('01_title', card=card_title, secs=6)
        S('02_original', view=view_original, t0=70, t1=150, speed=2.0, caps=caps_orig, ring_until=95)
        S('03_fix', card=card_fix, secs=7)
        S('04_upgraded', view=view_upgraded, t0=70, t1=150, speed=2.0, caps=caps_up, ring_until=110, ring2=True)
        S('05_result', card=card_res, secs=9)
        S('06_end', card=card_end, secs=8)

        if mode == 'test':
            await view_original()
            await frame(pg, HERE + '/test_a.jpg', 100, *cap_at(caps_orig, 100, 70)[1:], ring=[E2])
            await view_upgraded()
            await frame(pg, HERE + '/test_b.jpg', 91, *cap_at(caps_up, 91, 70)[1:], ring=[E2, [925, 185, 'new crossover']])
            await frame(pg, HERE + '/test_c.jpg', None, card=card_res)
            await frame(pg, HERE + '/test_d.jpg', None, card=card_title)
            await b.close(); return

        files = []
        for name, kw in scenes:
            out = f'{HERE}/scenes/{name}.mp4'
            if 'card' in kw:
                img = f'{HERE}/scenes/{name}.jpg'
                await frame(pg, img, None, card=kw['card'])
                still(img, out, kw['secs'])
            else:
                await kw['view']()
                d = f'{HERE}/frames_{name}'; shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
                n = int((kw['t1'] - kw['t0']) / kw['speed'] * FPS)
                hold = int(1.5 * FPS)  # hold the first frame while the first caption is read
                i = 0
                for k in range(-hold, n):
                    t = kw['t0'] + max(0, k) * kw['speed'] / FPS
                    c = cap_at(kw['caps'], t, kw['t0'])
                    ring = None
                    if t < kw['ring_until']:
                        ring = [E2] + ([[925, 185, '']] if kw.get('ring2') else [])
                    await frame(pg, f'{d}/{i:05d}.jpg', t, c[1], c[2], ring=ring)
                    i += 1
                encode(d, out, n=i)
                shutil.rmtree(d)
            files.append(out)
            print('done', name, flush=True)
        await b.close()
    lst = HERE + '/scenes/list.txt'
    open(lst, 'w').write(''.join(f"file '{f}'\n" for f in files))
    tmp = HERE + '/demo2.tmp.mp4'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', '-movflags', '+faststart', tmp], check=True)
    os.replace(tmp, HERE + '/One switch one weak spot - demo 2.mp4')
    print('finished')

asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else 'test'))
