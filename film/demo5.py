"""Demo 5: The penalty hierarchy in action.   python3 demo5.py test|all"""
import asyncio, json, sys
from playwright.async_api import async_playwright
from film_lib import *

SETS = [
    ('paper', 'Paper weights', {'route': 0.25, 'plat': 2, 'delay': 15, 'cancel': 120}),
    ('cancel', 'Cancellation 20', {'route': 0.25, 'plat': 2, 'delay': 15, 'cancel': 20}),
    ('plat', 'Platform change 50', {'route': 0.25, 'plat': 50, 'delay': 15, 'cancel': 120}),
    ('delay', 'Delay 1 per min', {'route': 0.25, 'plat': 2, 'delay': 1, 'cancel': 120}),
]
SETUP = """(sets) => {
  const g = window.__g; g.runs5 = {};
  for (const [k, , w] of sets) g.runs5[k] = g.SIM.evaluate([], { peak: 1, hours: 4, instances: [[{ nodes: ['W4'], t0: 110, D: 45 }]] }, { rel: 'route', w, look: 0 });
}"""
NUMS = """() => { const g = window.__g, out = {}; for (const k in g.runs5) { const e = g.runs5[k]; out[k] = { nC: e.nC, nD: e.nD, totD: e.totD, rec: e.rec, sumP: e.sumP, nR: e.nR }; } return out; }"""
def V(k): return "() => { const g = window.__g, e = g.runs5['%s']; g.replay(e.L, e.runs[0].res, [{ nodes: ['W4'], t0: 110, D: 45 }], null); g.setPlay(false); }" % k


def scenes(n):
    p, c, pl, d = n['paper'], n['cancel'], n['plat'], n['delay']
    T = {k: t for k, t, _ in SETS}
    caps = {
        'paper': [
            (0, "Switch W4 fails 07:50–08:35, as in demo 4. First with the paper's weights.", T['paper']),
            (112, 'Cancelling costs 120, as much as 8 minutes of delay: regional trains that turn back west are cancelled.', T['paper']),
            (130, 'Through trains are never cancelled. They wait at signal A, up to 45 minutes.', T['paper']),
            (160, f"Result: {p['nC']} cancelled, {p['nD']} late, {p['totD']:.0f} delay minutes. Back to normal around 09:35.", T['paper']),
        ],
        'cancel': [
            (0, 'Now a cancellation costs only 20, about as much as 1 minute and 20 seconds of delay.', T['cancel']),
            (112, 'The dispatcher cancels more readily: even a regional train from the east goes, rather than run 8 minutes late.', T['cancel']),
            (150, f"Result: {c['nC']} cancelled but only {c['nD']} late, and normal again by about 09:15. Punctual, with fewer trains.", T['cancel']),
        ],
        'plat': [
            (0, 'Now every platform track moved costs 50. Changing platforms becomes the worst option.', T['plat']),
            (112, 'Every train keeps its planned track and route. Nobody moves next door; they wait for their own track instead.', T['plat']),
            (150, f"Result: no train moved, but {pl['nC']} cancelled, {pl['nD']} late, and delays drag on until about 10:10.", T['plat']),
        ],
        'delay': [
            (0, 'Finally, delay costs only 1 per minute. Waiting is almost free.', T['delay']),
            (112, 'Nothing is cancelled. Every train from the west joins one long queue at signal A.', T['delay']),
            (150, f"Result: every train runs, but {d['nD']} are late by {d['totD']:.0f} minutes in total, until almost 10:30.", T['delay']),
        ],
    }
    fw = lambda v: str(v)
    ws = ''.join(f"<tr><td>{t}</td><td>{fw(w['route'])}</td><td>{fw(w['plat'])}</td><td>{fw(w['delay'])}</td><td>{fw(w['cancel'])}</td></tr>" for _, t, w in SETS)
    res = ''.join(f"<tr><td>{t}</td><td>{f1(n[k]['nC'])}</td><td>{f1(n[k]['nD'])}</td><td>{f1(n[k]['totD'])}</td><td>{f1(n[k]['sumP'])}</td><td>{f1(n[k]['nR'])}</td><td>{f1(n[k]['rec'])}</td></tr>" for k, t, _ in SETS)
    seg = [(100, 170, 3.5), (170, 240, 10.0)]
    sc = [
        dict(name='01_title', secs=7, card=f"""<div class="k">Station resilience · demo 5</div><h1>Same failure,<br>different values</h1><div class="rule"></div>
            <p>How the penalty weights steer a dispatcher's response to a disruption.</p><div class="src">{SRC}</div>"""),
        dict(name='02_weights', secs=11, card=f"""<div class="k">The dispatcher's four tools, each with a price</div>
            <table><tr><th>Setting</th><th>Route change</th><th>Platform change<br>(per track)</th><th>Delay<br>(per minute)</th><th>Cancellation</th></tr>{ws}</table>
            <p style="margin-top:22px">For every train, the dispatcher picks the cheapest option. Change the prices and you change the response.</p>
            <p style="font-size:21px;color:#8fa1a7">The paper sets its weights as a hierarchy: each penalty is larger than the largest possible penalty of the level below.</p>"""),
    ]
    for i, (k, t, _) in enumerate(SETS):
        sc.append(dict(name=f'0{3 + i}_{k}', view_js=V(k), segs=seg, caps=caps[k], rings=[[290, 210]], ring_until=118))
    sc += [
        dict(name='07_summary', secs=12, card=f"""<div class="k">Result · switch W4 fails 07:50–08:35 · original layout</div>
            <table><tr><th>Weights</th><th>Cancelled</th><th>Late trains</th><th>Delay (min)</th><th>Tracks moved</th><th>Route changes</th><th>Recovery (min)</th></tr>{res}</table>
            <p style="margin-top:22px">No response is neutral. Each one trades cancellations, delay and passenger confusion differently.</p>
            <p style="font-size:21px;color:#8fa1a7">Impact scores are not compared here: with different weights, the scores measure different things.</p>"""),
        dict(name='08_end', secs=10, card=f"""<div class="k">Take-away</div><h1>An optimal response is optimal for someone</h1><div class="rule"></div>
            <p>The weights encode whose interests count: operators judged on punctuality, passengers who need their train, infrastructure managers who want stable platform plans.</p>
            <p style="color:#ffd23f">For discussion: cheap cancellations made the station look more punctual by running fewer trains. Who should set these weights, and how would you check them?</p><div class="src">{SRC}</div>"""),
    ]
    return sc


async def main(mode):
    async with async_playwright() as pw:
        b, pg = await open_page(pw, "() => {}")
        await pg.evaluate(SETUP, [[k, t, w] for k, t, w in SETS])
        n = await pg.evaluate(NUMS); print(json.dumps(n))
        sc = scenes(n)
        if mode == 'test':
            for i, (k, at) in enumerate([('paper', 135), ('delay', 160)]):
                s = next(x for x in sc if x['name'].endswith(k))
                await pg.evaluate(s['view_js']); c = cap_at(s['caps'], at)
                await frame(pg, HERE + f'/t5_{k}.jpg', at, c[1], c[2])
            await frame(pg, HERE + '/t5_w.jpg', None, card=sc[1]['card'])
            await frame(pg, HERE + '/t5_s.jpg', None, card=sc[-2]['card'])
        else:
            await render(pg, sc, HERE + '/scenes5', HERE + '/Same failure different values - demo 5.mp4')
        await b.close()

asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else 'test'))
