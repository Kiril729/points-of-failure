// Station resilience simulation engine (shared by Node tests and the game page)
(function (root) {
  // ---------- Infrastructure (schematic coordinates in a 1000 x 380 panel) ----------
  const PY = { P1: 50, P2: 100, P3: 160, P4: 210, P5: 270, P6: 320, P7: 365 };
  const PX0 = 400, PX1 = 600;
  const BASE_NODES = {
    WLw: { x: 30, y: 160, k: 'line', s: 'W' }, WLe: { x: 30, y: 210, k: 'line', s: 'W' },
    ELw: { x: 970, y: 160, k: 'line', s: 'E' }, ELe: { x: 970, y: 210, k: 'line', s: 'E' },
    W1: { x: 120, y: 160, k: 'sw', s: 'W' }, W2: { x: 200, y: 210, k: 'sw', s: 'W' }, WX: { x: 160, y: 185, k: 'xo', s: 'W' },
    W3: { x: 260, y: 160, k: 'sw', s: 'W' }, W5: { x: 320, y: 100, k: 'sw', s: 'W' },
    W4: { x: 290, y: 210, k: 'sw', s: 'W' }, W6: { x: 340, y: 270, k: 'sw', s: 'W' },
    E1: { x: 800, y: 160, k: 'sw', s: 'E' }, E2: { x: 880, y: 210, k: 'sw', s: 'E' }, EX: { x: 840, y: 185, k: 'xo', s: 'E' },
    E3: { x: 710, y: 160, k: 'sw', s: 'E' }, E5: { x: 680, y: 100, k: 'sw', s: 'E' },
    E4: { x: 740, y: 210, k: 'sw', s: 'E' }, E6: { x: 660, y: 270, k: 'sw', s: 'E' },
  };
  for (let i = 1; i <= 6; i++) BASE_NODES['P' + i] = { x: 500, y: PY['P' + i], k: 'plat', s: '-' };
  const BASE_EDGES = [
    ['WLw', 'W1'], ['WLe', 'W2'], ['W1', 'WX'], ['WX', 'W2'],
    ['W1', 'W3'], ['W3', 'P3'], ['W3', 'W5'], ['W5', 'P2'], ['W5', 'P1'],
    ['W2', 'W4'], ['W4', 'P4'], ['W4', 'W6'], ['W6', 'P5'], ['W6', 'P6'],
    ['ELw', 'E1'], ['ELe', 'E2'], ['E1', 'EX'], ['EX', 'E2'],
    ['E1', 'E3'], ['E3', 'P3'], ['E3', 'E5'], ['E5', 'P2'], ['E5', 'P1'],
    ['E2', 'E4'], ['E4', 'P4'], ['E4', 'E6'], ['E6', 'P5'], ['E6', 'P6'],
  ];
  const UPGRADES = [
    { id: 'WXo', cost: 4, side: 'W', kind: 'xo', nodes: { WXo: { x: 75, y: 185, k: 'xo', s: 'W' } },
      edges: [['WLe', 'WXo'], ['WLw', 'WXo'], ['WXo', 'W1'], ['WXo', 'W2']] },
    { id: 'EXo', cost: 4, side: 'E', kind: 'xo', nodes: { EXo: { x: 925, y: 185, k: 'xo', s: 'E' } },
      edges: [['ELe', 'EXo'], ['ELw', 'EXo'], ['EXo', 'E1'], ['EXo', 'E2']] },
    { id: 'WXi', cost: 3, side: 'W', kind: 'xo',
      nodes: { W7: { x: 380, y: 160, k: 'sw', s: 'W' }, W8: { x: 340, y: 210, k: 'sw', s: 'W' }, WXi: { x: 360, y: 185, k: 'xo', s: 'W' } },
      drop: [['W3', 'P3'], ['W4', 'P4']], edges: [['W3', 'W7'], ['W7', 'P3'], ['W4', 'W8'], ['W8', 'P4'], ['W7', 'WXi'], ['WXi', 'W8']] },
    { id: 'EXi', cost: 3, side: 'E', kind: 'xo',
      nodes: { E7: { x: 660, y: 160, k: 'sw', s: 'E' }, E8: { x: 620, y: 210, k: 'sw', s: 'E' }, EXi: { x: 640, y: 185, k: 'xo', s: 'E' } },
      drop: [['E3', 'P3'], ['E4', 'P4']], edges: [['E3', 'E7'], ['E7', 'P3'], ['E4', 'E8'], ['E8', 'P4'], ['E7', 'EXi'], ['EXi', 'E8']] },
    { id: 'P7', cost: 5, side: '-', kind: 'plat', nodes: { P7: { x: 500, y: PY.P7, k: 'plat', s: '-' } }, edges: [['W6', 'P7'], ['E6', 'P7']] },
  ];

  function buildLayout(ups) {
    const nodes = Object.assign({}, BASE_NODES);
    let edges = BASE_EDGES.slice();
    for (const u of UPGRADES) if (ups.includes(u.id)) {
      Object.assign(nodes, u.nodes);
      if (u.drop) edges = edges.filter(([a, b]) => !u.drop.some(([c, d]) => (a === c && b === d) || (a === d && b === c)));
      edges.push(...u.edges);
    }
    const adj = {}; for (const n in nodes) adj[n] = [];
    for (const [a, b] of edges) { adj[a].push(b); adj[b].push(a); }
    const plats = Object.keys(nodes).filter(n => nodes[n].k === 'plat').sort();
    const L = { nodes, edges, adj, plats, routes: {} };
    // precompute all routes: key line|platform -> list of node arrays (line node first, platform last).
    // A route must run monotonically in x (towards the platforms), so a train never reverses inside a
    // crossover: switches can only be passed in the direction their geometry allows.
    for (const side of ['W', 'E']) for (const line of [side + 'Lw', side + 'Le']) for (const p of plats) {
      const res = [], dir = side === 'W' ? 1 : -1, anchor = side === 'W' ? PX0 : PX1;
      const dfs = (n, path) => {
        if (path.length > 9) return;
        for (const m of adj[n]) {
          if (path.includes(m)) continue;
          if (m === p) { if ((anchor - nodes[n].x) * dir > 0) res.push(path.concat(m)); continue; }
          const nm = nodes[m]; if (nm.s !== side || nm.k === 'line') continue;
          if ((nm.x - nodes[n].x) * dir <= 0) continue;
          dfs(m, path.concat(m));
        }
      };
      dfs(line, [line]);
      res.sort((a, b) => a.length - b.length);
      L.routes[line + '|' + p] = res;
    }
    return L;
  }

  // ---------- Timetable ----------
  // t in minutes from 06:00. from/to: 'W' or 'E'. turn = originates/terminates here (can be short-turned)
  // extra train paths requested when traffic grows (taken in this order, per hour)
  const GROW = [
    { n: 'RE', m: 12, from: 'W', to: 'E', p: 'P5', dw: 2 },
    { n: 'RE', m: 42, from: 'E', to: 'W', p: 'P2', dw: 2 },
    { n: 'RB', m: 33, from: 'W', to: 'W', p: 'P6', dw: 12, turn: 1 },
    { n: 'RB', m: 3, from: 'E', to: 'E', p: 'P1', dw: 12, turn: 1 },
    { n: 'IC', m: 46, from: 'W', to: 'E', p: 'P4', dw: 2 },
    { n: 'IC', m: 16, from: 'E', to: 'W', p: 'P3', dw: 2 },
    { n: 'S', m: 57, from: 'W', to: 'W', p: 'P5', dw: 8, turn: 1 },
    { n: 'S', m: 27, from: 'E', to: 'E', p: 'P2', dw: 8, turn: 1 },
    { n: 'RE', m: 36, from: 'W', to: 'E', p: 'P4', dw: 2 },
    { n: 'RE', m: 6, from: 'E', to: 'W', p: 'P3', dw: 2 },
    { n: 'RB', m: 15, from: 'W', to: 'W', p: 'P6', dw: 14, turn: 1 },
    { n: 'RB', m: 45, from: 'E', to: 'E', p: 'P1', dw: 14, turn: 1 },
  ];
  // level: { peak, hours, growth (0..0.75 extra trains as share of the 16 peak trains/h) }
  // plan: layout the timetable is planned on (default: original). Paths that do not fit are rejected:
  // a terminating/starting train the planner would have to short-turn, or a through train shifted > 10 min.
  function timetable(level, planUps, planOpts) {
    const H = level.hours || 4, peak = level.peak, T = [];
    const extra = GROW.slice(0, Math.round((level.growth || 0) * 16));
    const pat = [
      { n: 'IC', m: 4, from: 'W', to: 'E', p: 'P4', dw: 2 },
      { n: 'RE', m: 19, from: 'W', to: 'E', p: 'P5', dw: 2 },
      { n: 'RB', m: 9, from: 'W', to: 'W', p: 'P6', dw: 16, turn: 1 },
      { n: 'IC', m: 34, from: 'E', to: 'W', p: 'P3', dw: 2 },
      { n: 'RE', m: 49, from: 'E', to: 'W', p: 'P2', dw: 2 },
      { n: 'RB', m: 39, from: 'E', to: 'E', p: 'P1', dw: 16, turn: 1 },
    ];
    const peakPat = [
      { n: 'RE', m: 49, from: 'W', to: 'E', p: 'P4', dw: 2 },
      { n: 'RB', m: 39, from: 'W', to: 'W', p: 'P5', dw: 14, turn: 1 },
      { n: 'RE', m: 19, from: 'E', to: 'W', p: 'P3', dw: 2 },
      { n: 'RB', m: 9, from: 'E', to: 'E', p: 'P2', dw: 14, turn: 1 },
      { n: 'S', m: 27, from: 'W', to: 'W', p: 'P6', dw: 8, turn: 1 },
      { n: 'S', m: 57, from: 'E', to: 'E', p: 'P1', dw: 8, turn: 1 },
      { n: 'RB', m: 52, from: 'W', to: 'W', p: 'P6', dw: 20, turn: 1 },
      { n: 'RB', m: 22, from: 'E', to: 'E', p: 'P2', dw: 20, turn: 1 },
      { n: 'IC', m: 31, from: 'W', to: 'E', p: 'P4', dw: 3 },
      { n: 'IC', m: 1, from: 'E', to: 'W', p: 'P3', dw: 3 },
    ];
    let id = 0;
    for (let h = 0; h < H; h++) {
      const list = (peak ? pat.concat(peakPat) : pat).concat(extra);
      for (const q of list) {
        const ah = h * 60 + q.m;
        T.push({ id: id++, name: q.n + ' ' + (q.from === 'W' ? '' : '') + (100 + id * 3 + (q.from === 'W' ? 0 : 1)), type: q.n, from: q.from, to: q.to,
          p0: q.p, ah, wish: ah, dw: q.dw, turn: !!q.turn });
      }
    }
    T.sort((a, b) => a.ah - b.ah);
    // turn the wish-list into a conflict-free plan: dispatch it once with no disruption on the old layout
    const plan = simulate(buildLayout(planUps || []), T, [], planOpts || {});
    const keep = []; let shift = 0;
    for (const r of plan) {
      const t = r.tr;
      if (r.cancel || r.dh - W0 - t.wish > 10) continue;
      t.ah = r.dh - W0; t.dw = r.dp - r.ap; t.p0 = r.p; t.inR0 = r.inR; t.outR0 = r.outR; shift += t.ah - t.wish;
      keep.push(t);
    }
    keep.sort((a, b) => a.ah - b.ah || a.id - b.id);
    keep.requested = T.length; keep.rejected = T.length - keep.length; keep.shift = shift;
    return keep;
  }

  const TAU = 2, EPS = 1, W0 = 1; // in/out running time, headway buffer, scheduled wait at home signal
  const WEIGHTS = { route: 0.25, plat: 2, delay: 15, cancel: 120 };
  // opts: { w: weights, rel: 'route' (complete route release) | 'sect' (sectional release, every detection section) }

  // ---------- Dispatcher (greedy, first-come-first-served, minimises the paper's weighted objective per train) ----------
  function simulate(L, trains, disr, opts) {
    opts = opts || {}; const Wt = Object.assign({}, WEIGHTS, opts.w || {}), sect = opts.rel === 'sect';
    const occ = {}; // node -> [[s,e]]
    for (const n in L.nodes) occ[n] = [];
    const down = {}; // node -> [[s,e]]
    for (const d of disr) for (const n of d.nodes) (down[n] = down[n] || []).push([d.t0, d.t0 + d.D]);
    const lastDh = {};
    const out = [];
    const pnum = p => +p.slice(1);
    const sigR = r => r.filter(n => n in BASE_NODES).join();
    const conflict = (n, s, e) => {
      let worst = -1;
      for (const iv of occ[n]) if (iv[0] < e && s < iv[1]) worst = Math.max(worst, iv[1]);
      if (down[n]) for (const iv of down[n]) if (iv[0] < e && s < iv[1]) worst = Math.max(worst, iv[1]);
      return worst; // -1 if free, else time when the blocking interval ends
    };
    const routeIv = (route, t, isIn) => { // intervals per node for a route starting at t
      const n = route.length, ivs = [];
      for (let i = 0; i < n; i++) {
        const node = route[i];
        if (L.nodes[node].k === 'plat') continue;
        // position from platform: for in-routes node order line->platform; sectional release frees nodes behind the train
        let e = t + TAU + EPS;
        if (sect) {
          const pos = isIn ? i + 1 : (n - 1 - i); // sections cleared so far (platform not counted)
          e = t + TAU * pos / (n - 1) + EPS;
        }
        ivs.push([node, t, e]);
      }
      return ivs;
    };
    const firstFree = ivs => { let w = -1; for (const [n, s, e] of ivs) w = Math.max(w, conflict(n, s, e)); return w; };

    // all ways to run one train against the current reservations; perPlat keeps the best option per platform track
    const evalTrain = (tr, perPlat) => {
      const inLine = tr.from + (tr.from === 'W' ? 'Le' : 'Lw');
      const outLine = tr.to + (tr.to === 'W' ? 'Lw' : 'Le');
      const plan = { inR: tr.inR0 || L.routes[inLine + '|' + tr.p0][0], outR: tr.outR0 || L.routes[outLine + '|' + tr.p0][0] };
      const dhS = tr.ah + W0, apS = dhS + TAU, dpS = apS + tr.dw;
      let best = null; const byP = [];
      const maxDelay = tr.turn ? 40 : 400;
      for (const p of L.plats) {
        const ins = L.routes[inLine + '|' + p], outs = L.routes[outLine + '|' + p];
        let bp = null;
        for (const inR of ins) for (const outR of outs) {
          const devIn = sigR(plan.inR) !== sigR(inR) ? 1 : 0, devOut = sigR(plan.outR) !== sigR(outR) ? 1 : 0;
          const base = Wt.route * (devIn + devOut) + Wt.plat * Math.abs(pnum(p) - pnum(tr.p0));
          const bound = perPlat ? (bp ? bp.cost : Infinity) : (best ? best.cost : Infinity);
          if (base >= bound) continue;
          let dh = Math.max(dhS, (lastDh[inLine] ?? -99) + EPS), ok = null, guard = 0;
          while (guard++ < 200) {
            if (dh - dhS > maxDelay + 30) break;
            if (base + Wt.delay * Math.max(0, dh - dhS) >= bound) break;
            const inIv = routeIv(inR, dh, true);
            const w = firstFree(inIv);
            if (w >= 0) { dh = w; continue; }
            const ap = dh + TAU;
            let dp = Math.max(ap + tr.dw, dpS), g2 = 0, okDp = null;
            while (g2++ < 100) {
              const outIv = routeIv(outR, dp, false);
              const w2 = firstFree(outIv);
              if (w2 >= 0) { dp = w2; continue; }
              const wp = conflict(p, dh, dp + EPS);
              if (wp >= 0) { okDp = { fail: wp }; break; }
              okDp = { dp, outIv }; break;
            }
            if (!okDp) break;
            if (okDp.fail !== undefined) { dh = Math.max(dh + 0.5, okDp.fail); continue; }
            ok = { dh, ap, dp: okDp.dp, inIv, outIv: okDp.outIv }; break;
          }
          if (!ok) continue;
          const delay = Math.max(0, Math.round((ok.dp - dpS) * 10) / 10);
          const cost = base + Wt.delay * delay;
          const c = { tr, cancel: false, dpS, apS, inLine, cost, p, inR, outR, devIn, devOut, delay, ...ok };
          if (!bp || cost < bp.cost) bp = c;
          if (!best || cost < best.cost) best = c;
        }
        if (bp) byP.push(bp);
      }
      const cancelRec = { tr, cancel: true, dpS, apS, delay: 0, cost: Wt.cancel };
      return { best, byP, cancelRec, stuck: { tr, cancel: true, stuck: true, dpS, apS, delay: 0, cost: 1e4 } };
    };
    // the greedy rule: cheapest option; a train that starts or ends here is short-turned if that is cheaper
    const greedy = tr => {
      const ev = evalTrain(tr, false);
      if (tr.turn && (!ev.best || ev.best.cost > Wt.cancel)) return ev.cancelRec;
      return ev.best || ev.stuck;
    };
    const commit = rec => {
      const tok = { pushed: [], line: null, prev: undefined };
      if (rec.cancel) return tok;
      for (const [n, s, e] of rec.inIv.concat(rec.outIv)) { occ[n].push([s, e]); tok.pushed.push(n); }
      occ[rec.p].push([rec.dh, rec.dp + EPS]); tok.pushed.push(rec.p);
      tok.line = rec.inLine; tok.prev = lastDh[rec.inLine]; lastDh[rec.inLine] = rec.dh;
      return tok;
    };
    const undo = tok => { for (let i = tok.pushed.length - 1; i >= 0; i--) occ[tok.pushed[i]].pop(); if (tok.line) { if (tok.prev === undefined) delete lastDh[tok.line]; else lastDh[tok.line] = tok.prev; } };
    const K = opts.look || 0;
    for (let i = 0; i < trains.length; i++) {
      const tr = trains[i];
      let rec = greedy(tr);
      // look-ahead: when the train cannot simply run as planned, try its best option on each platform track (and
      // short-turning), dispatch the next K trains greedily after each, and keep the choice with the lowest total cost
      if (K && rec.cost > 0) {
        const ev = evalTrain(tr, true);
        const cands = ev.byP.sort((a, b) => a.cost - b.cost).slice(0, 4);
        if (tr.turn) cands.push(ev.cancelRec);
        if (!cands.length) cands.push(ev.stuck);
        let bestTot = Infinity, pick = rec;
        for (const c of cands) {
          const toks = [commit(c)]; let tot = c.cost;
          for (let j = 1; j <= K && i + j < trains.length; j++) { const r2 = greedy(trains[i + j]); tot += r2.cost; toks.push(commit(r2)); if (tot >= bestTot) break; }
          for (let k = toks.length - 1; k >= 0; k--) undo(toks[k]);
          if (tot < bestTot - 1e-9) { bestTot = tot; pick = c; }
        }
        rec = pick;
      }
      commit(rec);
      out.push(rec);
    }
    return out;
  }

  function metrics(res, disr, win, w) {
    const Wt = Object.assign({}, WEIGHTS, w || {});
    const t0 = Math.min(...disr.map(d => d.t0)), tEnd = Math.max(...disr.map(d => d.t0 + d.D));
    let nR = 0, sumP = 0, nD = 0, nC = 0, totD = 0, lastAffected = tEnd;
    const pn = p => +p.slice(1);
    for (const r of res) {
      if (r.cancel) { nC++; lastAffected = Math.max(lastAffected, r.dpS); continue; }
      nR += r.devIn + r.devOut; const dp = Math.abs(pn(r.p) - pn(r.tr.p0)); sumP += dp;
      if (r.delay >= 1) { nD++; totD += r.delay; lastAffected = Math.max(lastAffected, r.dp); }
    }
    const OIS = Wt.route * nR + Wt.plat * sumP + Wt.delay * nD + Wt.cancel * nC;
    // capacity curve C(k): actual / scheduled movements in rolling window
    const W = 15, curve = [];
    for (let k = t0 - 20; k <= t0 + (win || 150); k++) {
      let a = 0, s = 0;
      for (const r of res) {
        if (r.apS > k - W && r.apS <= k) s++;
        if (r.dpS > k - W && r.dpS <= k) s++;
        if (!r.cancel) { if (r.ap > k - W && r.ap <= k) a++; if (r.dp > k - W && r.dp <= k) a++; }
      }
      curve.push(s ? a / s : 1);
    }
    return { OIS, nR, sumP, nD, nC, totD: Math.round(totD), rec: Math.max(0, Math.round(lastAffected - tEnd)), curve };
  }

  const ttCache = {}, planCache = {};
  // Capacity: the planner is greedy, so a richer layout could plan worse by accident. A real timetable planner can always
  // fall back to a plan that already works on a smaller layout, so we take the best plan over all subsets of the upgrades.
  function bestPlan(level, ups, rel) {
    let best = null;
    for (let m = 0; m < 1 << ups.length; m++) {
      const sub = ups.filter((_, i) => m >> i & 1), k = (level.growth || 0) + '/' + sub.join('+') + '/' + rel;
      const T = planCache[k] || (planCache[k] = timetable(level, sub, { rel }));
      if (!best || T.rejected < best.rejected || (T.rejected === best.rejected && T.shift < best.shift)) best = T;
    }
    return best;
  }
  function evaluate(ups, level, opts) {
    opts = opts || {};
    const own = !!level.planOwn, pu = own ? ups.slice().sort() : [];
    const L = buildLayout(ups), tk = (level.peak ? 1 : 0) + '/' + (level.hours || 4) + '/' + (level.growth || 0) + '/' + pu.join('+') + (own ? opts.rel : '');
    const T = ttCache[tk] || (ttCache[tk] = own ? bestPlan(level, pu, opts.rel) : timetable(level));
    const runs = level.instances.map(disr => { const res = simulate(L, T, disr, opts); return { res, m: metrics(res, disr, 150, opts.w) }; });
    const avg = k => runs.reduce((s, r) => s + r.m[k], 0) / runs.length;
    const len = runs[0].m.curve.length, curve = [];
    for (let i = 0; i < len; i++) curve.push(runs.reduce((s, r) => s + r.m.curve[i], 0) / runs.length);
    return { L, T, requested: T.requested, rejected: T.rejected, shift: T.shift, runs, OIS: avg('OIS'), nR: avg('nR'), sumP: avg('sumP'), nD: avg('nD'), nC: avg('nC'), totD: avg('totD'), rec: avg('rec'), curve };
  }

  root.SIM = { PY, PX0, PX1, TAU, EPS, UPGRADES, buildLayout, timetable, simulate, metrics, evaluate, WEIGHTS };
  if (typeof module !== 'undefined') module.exports = root.SIM;
})(typeof window !== 'undefined' ? window : globalThis);
