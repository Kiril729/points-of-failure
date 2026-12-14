"""Demo 4: Switch or platform, which hurts more?   python3 demo4.py test|all"""
import asyncio, json, sys
from playwright.async_api import async_playwright
from film_lib import *

SETUP = """() => {
  const g = window.__g, SW = ['W1','W2','WX','W3','W4','W5','W6','E1','E2','EX','E3','E4','E5','E6'], PL = ['P1','P2','P3','P4','P5','P6'];
  const o = { rel: 'route', w: g.S.cfg.w, look: 0 };
  const one = n => g.SIM.evaluate([], { peak: 1, hours: 4, instances: [[{ nodes: [n], t0: 110, D: 45 }]] }, o);
  g.w4 = one('W4'); g.p4 = one('P4');
  g.bars = [15, 30, 45, 60].map(D => [D,
    g.SIM.evaluate([], { peak: 1, hours: 4, instances: SW.flatMap(n => [50, 110].map(t0 => [{ nodes: [n], t0, D }])) }, o).OIS,
    g.SIM.evaluate([], { peak: 1, hours: 4, instances: PL.flatMap(n => [50, 110].map(t0 => [{ nodes: [n], t0, D }])) }, o).OIS]);
}"""
NUMS = """() => { const g = window.__g, f = e => ({ OIS: e.OIS, nC: e.nC, nD: e.nD, totD: e.totD, rec: e.rec, sumP: e.sumP, nR: e.nR });
  return { w4: f(g.w4), p4: f(g.p4), bars: g.bars }; }"""
V_W4 = "() => { const g = window.__g; g.replay(g.w4.L, g.w4.runs[0].res, [{ nodes: ['W4'], t0: 110, D: 45 }], null); g.setPlay(false); }"
V_P4 = "() => { const g = window.__g; g.replay(g.p4.L, g.p4.runs[0].res, [{ nodes: ['P4'], t0: 110, D: 45 }], null); g.setPlay(false); }"


def scenes(n):
    w, p = n['w4'], n['p4']
    T1, T2 = 'Switch W4 fails', 'Track 4 closed'
    caps_w = [
        (0, 'Original layout, morning peak. Switch W4 links the west entry with platform tracks 4–6.', T1),
        (108, '07:50  W4 fails for 45 minutes. Trains from the west can only reach tracks 4–6, so they cannot get in at all.', T1),
        (120, 'They queue at home signal A. Through trains wait up to 45 minutes.', T1),
        (133, 'Regional trains that turn back west cannot get in or out: five are cancelled.', T1),
        (155, '08:35  W4 is repaired. The queue enters, but delays last until about 09:35.', T1),
    ]
    caps_p = [
        (0, 'Same time, same timetable. This time platform track 4 is closed instead.', T2),
        (108, '07:50  Track 4 closes for 45 minutes.', T2),
        (113, 'Trains planned for track 4 simply use tracks 5 and 6: the routes to them are still open.', T2),
        (136, 'The cost: trains moved to other tracks and one regional train cancelled, but almost no delay.', T2),
        (155, '08:35  Track 4 reopens. There is nothing left to recover.', T2),
    ]
    rows = [('Impact score (OIS)', 'OIS'), ('Cancelled trains', 'nC'), ('Delayed trains', 'nD'), ('Total delay (min)', 'totD'), ('Platform tracks moved', 'sumP'), ('Recovery time (min)', 'rec')]
    tab = '<table><tr><th></th><th>Switch W4 fails</th><th>Track 4 closed</th></tr>' + ''.join(
        f'<tr><td>{l}</td><td>{f1(w[k])}</td><td>{f1(p[k])}</td></tr>' for l, k in rows) + '</table>'
    mx = max(b[1] for b in n['bars'])
    bars = ''.join(f'<div class="d">{D} min</div><span>switch failure</span><div class="b" style="width:{100 * a / mx:.1f}%;background:#ff8a1f"></div><span class="n">{a:.0f}</span>'
                   f'<span>platform closure</span><div class="b" style="width:{max(1, 100 * b / mx):.1f}%;background:#8a9ba1"></div><span class="n">{b:.0f}</span>' for D, a, b in n['bars'])
    ratio = sum(a / b for _, a, b in n['bars']) / len(n['bars'])
    return [
        dict(name='01_title', secs=7, card=f"""<div class="k">Station resilience · demo 4</div><h1>Switch or platform:<br>which hurts more?</h1><div class="rule"></div>
            <p>The same station, the same moment in the morning peak, two different failures.</p><div class="src">{SRC}</div>"""),
        dict(name='02_predict', secs=7, card="""<div class="k">Before you watch</div><h1>Make a prediction</h1><div class="rule"></div>
            <p>A failed switch or a closed platform track, both for 45 minutes. Which one does more damage to operations, and by how much?</p>
            <p style="color:#ffd23f">Pause the video and decide.</p>"""),
        dict(name='03_switch', view_js=V_W4, segs=[(100, 160, 2.0), (160, 220, 5.0)], caps=caps_w, rings=[[290, 210]], ring_until=130),
        dict(name='04_platform', view_js=V_P4, segs=[(100, 165, 2.5)], caps=caps_p, rings=[[500, 210]], ring_until=125),
        dict(name='05_pair', secs=9, card=f"""<div class="k">One example · both failures at 07:50 for 45 min</div>
            <div style="display:flex;gap:70px;align-items:center;flex-wrap:wrap">{tab}<div><div class="big" style="color:#ff8a1f">{w['OIS'] / p['OIS']:.1f}×</div><p style="margin-top:8px">higher impact score<br>for the switch</p></div></div>"""),
        dict(name='06_experiment', secs=11, card=f"""<div class="k">The full experiment · every switch and every platform track, one at a time</div>
            <p style="font-size:22px;color:#8fa1a7;margin-bottom:6px">Mean impact score per failure · original layout · failures starting 06:50 or 07:50</p>
            <div class="bars" style="font-size:20px;gap:3px 18px">{bars}</div>
            <p style="margin-top:14px">Switch failures cost about {ratio:.1f}× as much as platform closures, at every duration.</p>"""),
        dict(name='07_why', secs=11, card="""<div class="k">Why</div><h1>A switch carries routes, a platform only stops</h1><div class="rule"></div>
            <p>A failed switch removes every route that passes it, often cutting tracks off from an entry. A closed platform removes one place to stop; the routes around it stay intact, so trains move next door.</p>
            <p style="font-size:24px;color:#8fa1a7">The paper found switch failures 30–50% worse at a real station with 52 switches. This model station has only 14, so each one matters more and the gap is larger.</p>"""),
        dict(name='08_end', secs=9, card=f"""<div class="k">Take-away</div><h1>Critical switches come first</h1><div class="rule"></div>
            <p>Maintenance, monitoring, spare parts and fast repair teams should be prioritised by how many routes an asset carries, not by how visible it is.</p>
            <p style="color:#ffd23f">For discussion: at 07:50, switches W2 and W4 cost about 820 points each, while W5 and E6 cost almost nothing. How would you rank the switches at your own station?</p><div class="src">{SRC}</div>"""),
    ]


async def main(mode):
    async with async_playwright() as p:
        b, pg = await open_page(p, SETUP)
        n = await pg.evaluate(NUMS); print(json.dumps(n))
        sc = scenes(n)
        if mode == 'test':
            await pg.evaluate(V_W4); c = cap_at(sc[2]['caps'], 125)
            await frame(pg, HERE + '/t4_a.jpg', 125, c[1], c[2], ring=[[290, 210]])
            await pg.evaluate(V_P4); c = cap_at(sc[3]['caps'], 118)
            await frame(pg, HERE + '/t4_b.jpg', 118, c[1], c[2], ring=[[500, 210]])
            await frame(pg, HERE + '/t4_c.jpg', None, card=sc[5]['card'])
            await frame(pg, HERE + '/t4_d.jpg', None, card=sc[4]['card'])
        else:
            await render(pg, sc, HERE + '/scenes4', HERE + '/Switch or platform - demo 4.mp4')
        await b.close()

asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else 'test'))
