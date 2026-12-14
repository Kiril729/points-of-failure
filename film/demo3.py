"""Film 'More track can make things worse' (demo 3) from the game, frame by frame.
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
#card .bad{color:#ff6b5e}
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
      g.lv = g.LV[1]; g.inst = g.lv.instances[0];
      const run = (ups, look) => g.SIM.evaluate(ups, g.lv, { rel: 'route', w: g.S.cfg.w, look });
      g.o0 = run([], 0); g.y0 = run(['WXi'], 0); g.o4 = run([], 4); g.y4 = run(['WXi'], 4);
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
    os.makedirs(HERE + '/scenes3', exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        pg = await b.new_page(viewport={'width': W, 'height': H}, device_scale_factor=DSF)
        await setup(pg)
        nums = await pg.evaluate("""() => { const g = window.__g, f = e => ({ OIS: e.OIS, nC: e.nC, nD: e.nD, totD: e.totD, rec: e.rec, sumP: e.sumP, nR: e.nR }); return { o0: f(g.o0), y0: f(g.y0), o4: f(g.o4), y4: f(g.y4) }; }""")
        print(json.dumps(nums))

        # ---------- scene definitions (demo 3) ----------
        o0, y0, o4, y4 = nums['o0'], nums['y0'], nums['o4'], nums['y4']
        XI = [360, 185, '']; E2 = [880, 210, '']
        def v_greedy():
            return pg.evaluate("() => { const g = window.__g; g.S.cfg.look = 0; g.replay(g.y0.L, g.y0.runs[0].res, g.inst, g.o0.runs[0].res); g.setPlay(false); }")
        def v_look():
            return pg.evaluate("() => { const g = window.__g; g.S.cfg.look = 4; g.replay(g.y4.L, g.y4.runs[0].res, g.inst, g.o4.runs[0].res); g.setPlay(false); }")
        TAG0, TAG4 = 'One train at a time', 'Look ahead 4 trains'
        caps_g = [
            (0, 'Same failure as in demo 2: switch E2 fails 07:20–08:05. This time we built the west inner crossover.', TAG0),
            (12, 'The dispatcher handles one train at a time: each takes its cheapest option, in arrival order.', TAG0),
            (23, 'IC 193 arrives from the west. Track 4 is taken, so it is sent over the new crossover to track 3 instead.', TAG0),
            (29, 'Knock-on: the westbound IC planned for track 3 has to use track 2 instead.', TAG0),
            (37, 'And track 3 also needs E2 to leave eastwards. IC 193 is stuck there until 08:08.', TAG0),
            (55, '08:05  E2 is repaired.', TAG0),
            (68, 'Yet small conflicts keep rippling through the timetable: trains run late until about 09:45.', TAG0),
        ]
        caps_l = [
            (0, 'Same layout, same failure. Now the dispatcher tests each option against the next 4 trains before deciding.', TAG4),
            (23, 'The first moves are the same: IC 193 still goes to track 3 and waits there for E2.', TAG4),
            (55, '08:05  E2 is repaired.', TAG4),
            (66, 'This time there is no ripple. Delays end around 08:45, just as without the crossover.', TAG4),
        ]
        # variable speed: (t_from, t_to, sim-minutes per second)
        seg_g = [(70, 140, 2.0), (140, 230, 5.0)]
        seg_l = [(70, 140, 2.0), (140, 200, 5.0)]
        def cap_at(caps, t, t0):
            c = caps[0]
            for x in caps:
                if t - t0 >= x[0]: c = x
            return c
        def f1(v): return f'{v:.0f}' if abs(v) >= 10 else f'{v:.1f}'.rstrip('0').rstrip('.')
        def ch(a, b):
            if a == b: return '<td>±0%</td>'
            c = round(100 * (b - a) / a)
            return f'<td class="{"good" if b < a else "bad"}">{c:+d}%</td>'
        rows = [('Impact score (OIS)', 'OIS'), ('Cancelled trains', 'nC'), ('Delayed trains', 'nD'), ('Total delay (min)', 'totD'), ('Recovery time (min)', 'rec')]
        def table(a, b, ha, hb):
            return f'<table><tr><th></th><th>{ha}</th><th>{hb}</th><th>Change</th></tr>' + ''.join(f'<tr><td>{l}</td><td>{f1(a[k])}</td><td>{f1(b[k])}</td>{ch(a[k], b[k])}</tr>' for l, k in rows) + '</table>'
        incr = round(100 * (y0['OIS'] / o0['OIS'] - 1))
        card_title = f"""<div class="k">Station resilience · demo 3</div><h1>More track can make<br>things worse</h1><div class="rule"></div>
          <p>The same failure, an extra crossover, and two dispatching rules. Is a result a property of the layout, or of the decisions made on it?</p><div class="src">{SRC}</div>"""
        card_setup = """<div class="k">The set-up</div><h1>West inner crossover, 3 M€</h1><div class="rule"></div>
          <p>Two new switches (W7, W8) and a crossover just before tracks 3 and 4. Trains from the west can now also reach track 3.</p>
          <p>The failure: switch E2, every eastbound train's way out, fails 07:20–08:05. Will the extra route help?</p>"""
        card_res_g = f"""<div class="k">Result · one train at a time</div>
          <div style="display:flex;gap:70px;align-items:flex-start;flex-wrap:wrap"><div><div class="big" style="color:#ff4d3d">+{incr}%</div><p style="margin-top:8px">operational impact</p></div>
          {table(o0, y0, 'Original', 'With crossover')}</div>
          <p style="margin-top:22px;font-size:26px">More track, worse result: 9 more delayed trains, and recovery takes 43 minutes longer.</p>"""
        card_look = """<div class="k">Same layout, smarter decisions</div><h1>Look ahead before committing</h1><div class="rule"></div>
          <p>When a train cannot run as planned, the dispatcher tries its best option on each platform track, dispatches the next 4 trains after each, and keeps the choice with the lowest total cost.</p>
          <p>Still far simpler than the optimisation model in the paper, which plans all trains together.</p>"""
        g4 = lambda a: f1(a['OIS'])
        card_res_all = f"""<div class="k">Result · two dispatchers × two layouts</div>
          <table style="margin-top:14px"><tr><th>Impact score (OIS)</th><th>Original</th><th>With crossover</th><th>Change</th></tr>
            <tr><td>One train at a time</td><td>{g4(o0)}</td><td>{g4(y0)}</td>{ch(o0['OIS'], y0['OIS'])}</tr>
            <tr><td>Look ahead 4 trains</td><td>{g4(o4)}</td><td>{g4(y4)}</td>{ch(o4['OIS'], y4['OIS'])}</tr>
            <tr><th style="padding-top:26px">Recovery time (min)</th><th></th><th></th><th></th></tr>
            <tr><td>One train at a time</td><td>{f1(o0['rec'])}</td><td>{f1(y0['rec'])}</td>{ch(o0['rec'], y0['rec'])}</tr>
            <tr><td>Look ahead 4 trains</td><td>{f1(o4['rec'])}</td><td>{f1(y4['rec'])}</td>{ch(o4['rec'], y4['rec'])}</tr></table>
          <p style="margin-top:26px;font-size:26px">The crossover cannot get anyone past E2, so with good decisions it changes almost nothing. The damage came from how the short-sighted rule used it.</p>"""
        card_end = f"""<div class="k">Take-away</div><h1>Layout and dispatching are judged together</h1><div class="rule"></div>
          <p>A simulated benefit of new infrastructure depends on the decision rule in the model. A short-sighted rule can make an extra route look harmful; an optimiser can make it look better than real operations would.</p>
          <p style="color:#ffd23f">For discussion: when you appraise a project by simulation, which dispatcher should represent real operations, and how would you test that choice?</p><div class="src">{SRC}</div>"""

        scenes = []
        def S(name, **kw): scenes.append((name, kw))
        S('01_title', card=card_title, secs=7)
        S('02_setup', card=card_setup, secs=8)
        S('03_greedy', view=v_greedy, segs=seg_g, caps=caps_g, ring_until=105, rings=[XI, E2])
        S('04_res_greedy', card=card_res_g, secs=9)
        S('05_look', card=card_look, secs=8)
        S('06_lookahead', view=v_look, segs=seg_l, caps=caps_l, ring_until=105, rings=[XI, E2])
        S('07_res_all', card=card_res_all, secs=11)
        S('08_end', card=card_end, secs=9)

        if mode == 'test':
            await v_greedy()
            await frame(pg, HERE + '/t3_a.jpg', 100, *cap_at(caps_g, 100, 70)[1:], ring=[XI, E2])
            await frame(pg, HERE + '/t3_b.jpg', 175, *cap_at(caps_g, 175, 70)[1:])
            await frame(pg, HERE + '/t3_c.jpg', None, card=card_res_all)
            await frame(pg, HERE + '/t3_d.jpg', None, card=card_res_g)
            await b.close(); return

        files = []
        for name, kw in scenes:
            out = f'{HERE}/scenes3/{name}.mp4'
            if 'card' in kw:
                img = f'{HERE}/scenes3/{name}.jpg'
                await frame(pg, img, None, card=kw['card'])
                still(img, out, kw['secs'])
            else:
                await kw['view']()
                d = f'{HERE}/frames_{name}'; shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
                times = []
                for (a, z, sp) in kw['segs']:
                    n = int((z - a) / sp * FPS)
                    times += [a + k * sp / FPS for k in range(n)]
                t0 = kw['segs'][0][0]
                times = [t0] * int(1.5 * FPS) + times
                i = 0
                for t in times:
                    c = cap_at(kw['caps'], t, t0)
                    ring = kw['rings'] if t < kw['ring_until'] else None
                    await frame(pg, f'{d}/{i:05d}.jpg', t, c[1], c[2], ring=ring)
                    i += 1
                encode(d, out, n=i)
                shutil.rmtree(d)
            files.append(out)
            print('done', name, flush=True)
        await b.close()
    lst = HERE + '/scenes3/list.txt'
    open(lst, 'w').write(''.join(f"file '{f}'\n" for f in files))
    tmp = HERE + '/demo3.tmp.mp4'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', '-movflags', '+faststart', tmp], check=True)
    os.replace(tmp, HERE + '/More track can make things worse - demo 3.mp4')
    print('finished')

asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else 'test'))
