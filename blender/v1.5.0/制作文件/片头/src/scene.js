'use strict';
/* dsh opening. Everything on screen is a pure function of time: render(t, n) draws second t of frame n.
   World units are the 1080x1920 frame at camera scale 1. Interface sizes were measured on the recording and redrawn. */
(() => {
const W = 1080, H = 1920, CX = 540, CY = 960, PD = 1500, TAU = Math.PI * 2, SS = 2;
const $ = id => document.getElementById(id);
const clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x, mix = (a, b, k) => a + (b - a) * k;
const sm = (x, a, b) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); };
const s5 = (x, a, b) => { x = clamp((x - a) / (b - a)); return x * x * x * (x * (6 * x - 15) + 10); };
const eo = (x, a, b, p = 3) => 1 - Math.pow(1 - clamp((x - a) / (b - a)), p);
const ei = (x, a, b, p = 3) => Math.pow(clamp((x - a) / (b - a)), p);
const crit = (t, w) => t <= 0 ? 0 : 1 - (1 + w * t) * Math.exp(-w * t);
const spring = (t, f = 3.2, z = .55) => { if (t <= 0) return 0; const w = TAU * f, d = w * Math.sqrt(1 - z * z); return 1 - Math.exp(-z * w * t) * (Math.cos(d * t) + z * w / d * Math.sin(d * t)); };
const hit = (t, tau) => t <= 0 ? 0 : t / tau * Math.exp(1 - t / tau);
const dec = (t, tau) => t < 0 ? 0 : Math.exp(-t / tau);
const seeded = a => () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
const rgb = (a, b, k) => a.map((v, i) => Math.round(mix(v, b[i], k)));
const css = (c, a = 1) => `rgba(${c[0]},${c[1]},${c[2]},${a})`;
const BLUE = [71, 139, 241], SKY = [129, 201, 250], ICE = [211, 235, 255], RED = [255, 42, 65];
let DIM = 0, TL, E, b, START, HIT, FPS, back, front, WH, LINES, GROUPS, TRACK, FILM = [], HEARTA, HEARTB, HEARTC, C = {};
/* sum of critically damped steps: overlapping moves without dead stops. keys: [time, value, speed] */
const follow = (t, keys) => { let v = keys[0][1]; for (let i = 1; i < keys.length; i++) { if (t <= keys[i][0]) break; v += (keys[i][1] - keys[i - 1][1]) * crit(t - keys[i][0], keys[i][2] || 12); } return v; };

/* ---------- camera ---------- */
let CAM;
function buildCamera() {
  const k = (x, X, Y, s, yaw, pitch, roll, w) => ({ t: b(x), X, Y, s: Math.log(s), yaw, pitch, roll, w });
  const q = [k(-9, 560, 1020, 1.0, 0, -3, 0, 9), k(.15, 540, 930, 1.0, 0, 0, 0, 9), k(1.35, 540, 960, .985, 0, 2, 0, 9),
    k(E.click_model - .3, 588, 1000, 1.34, -9, 5, .6, 10), k(E.click_row1 - .13, 575, 872, 1.38, -7, 3, 0, 11), k(E.pick - .03, 612, 1010, 1.43, 6, 5, -.5, 12),
    k(E.main2 + .1, 572, 1012, 1.42, 8, 4, 0, 9), k(E.click_max - .06, 540, 1062, .965, 1, 9, 0, 11), k(E.main3 - .16, 574, 1002, 1.4, -7, 4, .4, 10),
    k(E.toggle + .1, 540, 800, .925, 2, 7, 0, 8.5), k(E.click_mode - .42, 575, 1290, 1.1, -7, 3, 0, 10), k(E.click_create - .06, 520, 1090, .95, 3, 13, 0, 10),
    k(E.click_create + .32, 455, 1070, 1.42, 5, 5, 0, 9), k(E.type0 + 1.35, 440, 1085, 1.47, -3, 4, 0, 4.5), k(E.send - .55, 640, 1080, 1.2, -5, 4, 0, 9.5), k(E.send + .02, 540, 900, 1.0, 0, 0, 0, 9)];
  const keys = f => q.map(o => [o.t, o[f], o.w]);
  CAM = { X: keys('X'), Y: keys('Y'), s: keys('s'), yaw: keys('yaw'), pitch: keys('pitch'), roll: keys('roll') };
}
const IMPACTS = [];
function camera(t) {
  let sx = 0, sy = 0;
  for (const [ti, a] of IMPACTS) if (t > ti && t < ti + .7) { const e = a * dec(t - ti, .11); sx += e * Math.sin((t - ti) * 83 + 1); sy += e * Math.cos((t - ti) * 97); }
  const live = 1 - sm(t, b(E.send) - .06, b(E.send) + .22);
  const c = { X: follow(t, CAM.X) + sx, Y: follow(t, CAM.Y) + sy, s: Math.exp(follow(t, CAM.s)), yaw: follow(t, CAM.yaw) + 1.3 * Math.sin(t * 1.1) * live, pitch: follow(t, CAM.pitch) + .9 * Math.sin(t * 1.43 + 1) * live, roll: follow(t, CAM.roll) + .25 * Math.sin(t * .9) * live };
  const y = c.yaw * Math.PI / 180, p = c.pitch * Math.PI / 180, r = c.roll * Math.PI / 180;
  c.m = [Math.cos(y), Math.sin(y), Math.cos(p), Math.sin(p), Math.cos(r), Math.sin(r)];
  return c;
}
function proj(c, x, y, z) {
  x = (x - c.X) * c.s; y = (y - c.Y) * c.s; z *= c.s;
  const [cy, sy, cp, sp, cr, sr] = c.m;
  const x1 = x * cy + z * sy, z1 = -x * sy + z * cy, y2 = y * cp - z1 * sp, z2 = y * sp + z1 * cp;
  const x3 = x1 * cr - y2 * sr, y3 = x1 * sr + y2 * cr, k = PD / Math.max(60, PD - z2);
  return [CX + x3 * k, CY + y3 * k, k * c.s, z2];
}

/* ---------- pointer ---------- */
const PX = [768, 742, 762, 770, 778], ROW = [889, 980, 1071], LTOP = 530, LIST = [201.4, 292.6, 450.3, 541.5].map(y => LTOP + y), MODE = [0, 1, 2, 3, 4].map(i => 1017 + 177 * i);
let CUR;
function buildCursor() {
  const e = E, T = e.ticks, M = e.mode_ticks, k = (x, X, Y, w) => [b(x), X, Y, w];
  const q = [k(-9, 1180, 1560, 9), k(1.55, 742, 1192, 11), k(2.36, 520, ROW[0] + 6, 17), k(T[0] - .2, PX[0], LIST[TL.hover[0]] + 8, 30),   // the pointer stays right of the names so that they can be read
    ...T.slice(1).map((x, i) => k(x - .085, PX[i + 1], LIST[TL.hover[i + 1]] + 8, 40)), k(e.lock - .02, 600, 1100, 13), k(e.row2 - .22, 575, ROW[1] + 8, 20),
    k(e.maxhover - .08, 590, ROW[2] + 8, 40), k(e.click_max + .25, 720, 1330, 9), k(e.row3 - .34, 560, ROW[2] + 6, 15), k(e.click_row3 + .1, 812, 905, 17), k(e.toggle + .25, 1000, 1390, 7),
    k(e.click_mode - .6, 545, 872, 12), ...M.map((x, i) => k(x - .08, 560 + 14 * i, MODE[i] + 14, 40)), k(e.click_create + .2, 930, 1700, 8), k(e.send - .8, 962, 1196, 13), k(e.send + .15, 1010, 1330, 10)];
  CUR = { x: q.map(o => [o[0], o[1], o[3]]), y: q.map(o => [o[0], o[2], o[3]]) };
}
let CLICKS;
const cursorAt = t => ({ x: follow(t, CUR.x), y: follow(t, CUR.y) });

/* ---------- whale: the logo path, bent along its spine ---------- */
function flatten(d) {
  const ns = 'http://www.w3.org/2000/svg', parts = d.split(/(?<=z)/i).filter(s => s.trim());
  // relative subpaths need their absolute start, so measure them inside one growing path
  const svg = document.createElementNS(ns, 'svg'), out = []; svg.style.position = 'absolute'; svg.style.visibility = 'hidden'; document.body.appendChild(svg);
  let acc = '', len = 0;
  for (const p of parts) {
    acc += p; const e = document.createElementNS(ns, 'path'); e.setAttribute('d', acc); svg.appendChild(e);
    const L = e.getTotalLength(), n = Math.max(14, Math.round((L - len) * 4.4)), q = [];
    for (let i = 0; i < n; i++) { const o = e.getPointAtLength(len + (L - len) * (i + .5) / n); q.push([o.x - 12, o.y - 12.2]); }
    out.push(q); len = L;
  }
  svg.remove(); return out;
}
function whalePath(ctx, wag, ph) {
  ctx.beginPath();
  for (const part of WH) {
    part.forEach(([x, y], i) => {
      const u = clamp((x * .87 - y * .5 + 9.5) / 21), g = wag * Math.sin(ph - 2.1 * u) * u * u * 4.2 + wag * .35 * Math.sin(ph + .6) * (1 - u) * (1 - u);
      const X = x + .5 * g, Y = y + .87 * g; i ? ctx.lineTo(X, Y) : ctx.moveTo(X, Y);
    });
    ctx.closePath();
  }
}
/* q: x,y,size,rot,flip (−1..1), wag, ph, col, a, glow */
function whale(ctx, q) {
  if (q.a <= .004 || q.size < .5) return;
  ctx.save(); ctx.translate(q.x, q.y);
  if (q.glow > .01) {
    const r = q.size * 1.15, g = ctx.createRadialGradient(0, 0, 0, 0, 0, r); g.addColorStop(0, css(q.gc || BLUE, .38 * q.glow * q.a)); g.addColorStop(.45, css(q.gc || BLUE, .13 * q.glow * q.a)); g.addColorStop(1, css(q.gc || BLUE, 0));
    ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = g; ctx.fillRect(-r, -r, 2 * r, 2 * r); ctx.globalCompositeOperation = 'source-over';
  }
  if (q.m) ctx.transform(...q.m); ctx.rotate(q.rot || 0);
  const f = q.flip === undefined ? 1 : q.flip, k = q.size / 24; ctx.scale(k * (Math.abs(f) < .12 ? (f < 0 ? -.12 : .12) : f), k);
  whalePath(ctx, q.wag || 0, q.ph || 0); ctx.globalAlpha = q.a; ctx.fillStyle = css(q.col || [251, 251, 253]); ctx.fill('evenodd'); velvet(ctx,q); ctx.restore();
}

/* ---------- sea of light points ---------- */
const SEA = 1575, RIPPLES = [];
function seaHeight(x, z, t, act) {
  let h = 24 * Math.sin(x * .0041 + z * .0023 + t * 1.75) + 17 * Math.sin(-x * .0030 + z * .0056 + t * 2.35) + 8 * Math.sin(x * .0108 - z * .0041 + t * 3.2);
  for (const r of act) { const d = Math.hypot(x - r.x, (z - r.z) * 1.1) - r.f; if (d < 3.2 * r.w && d > -3.2 * r.w) h += r.a * Math.exp(-((d / r.w) ** 2)) * Math.cos(d * r.k); }
  return h;
}
function sea(ctx, t, c, vis, wire) {
  if (vis <= .01) return;
  const act = RIPPLES.filter(r => t > r.t && t < r.t + r.life).map(r => ({ x: r.x, z: r.z, f: (t - r.t) * r.c, w: r.w, k: 2.4 / r.w, a: r.a * dec(t - r.t, r.life * .36) * sm(t - r.t, 0, .05) }));
  const N = 9, bk = Array.from({ length: N }, () => []), rows = [], dz = 74, dx = 62;
  for (let j = 0; j < 72; j++) {
    const z = 1000 - j * dz, far = sm(z, -4300, -1500), row = [];
    for (let i = -46; i <= 62; i++) {
      const x = i * dx + (j & 1 ? dx / 2 : 0), p0 = proj(c, x, SEA, z); if (p0[0] < -60 || p0[0] > W + 60 || p0[3] > PD - 150) { row.push(null); continue; }
      const h = seaHeight(x, z, t, act), p = proj(c, x, SEA - h, z); if (p[1] > H + 40 || p[1] < -40) { row.push(null); continue; }
      const crest = clamp((h + 34) / 120), a = vis * far * (.27 + .95 * crest * crest) * clamp((1000 - z) / 500 + .25);
      row.push([p[0], p[1], a, p[2], h, x, z]);
      const n = Math.min(N - 1, Math.floor(a * N)); if (a > .02) bk[n].push([p[0], p[1], clamp(2.15 * p[2] * (.7 + .9 * crest), .7, 8)]);
    }
    rows.push(row);
  }
  ctx.save(); ctx.globalCompositeOperation = 'lighter';
  if (wire) {
    const lb = Array.from({ length: 8 }, () => new Path2D()), seg = (p, q) => { if (!p || !q) return; const d = Math.hypot(p[5] - wire.x, p[6] - wire.z), k = sm(wire.r - d, 0, 260) * wire.a * (.35 + 1.5 * Math.exp(-(((wire.r - d - 130) / 230) ** 2))) * Math.min(1, p[2] * 2.2 + .15); const n = Math.min(7, Math.floor(k * 8)); if (k > .03) { lb[n].moveTo(p[0], p[1]); lb[n].lineTo(q[0], q[1]); } };
    for (let j = 0; j < rows.length; j++) for (let i = 0; i < rows[j].length; i++) { seg(rows[j][i], rows[j][i + 1]); if (j) { seg(rows[j][i], rows[j - 1][i]); seg(rows[j][i], rows[j - 1][i + (j & 1 ? 1 : -1)]); } }
    ctx.lineWidth = 1.3; lb.forEach((p, i) => { ctx.strokeStyle = css(rgb(BLUE, SKY, i / 8), (i + .6) / 8 * .75); ctx.stroke(p); });
  }
  bk.forEach((q, n) => { if (!q.length) return; const p = new Path2D(); for (const [x, y, r] of q) { p.moveTo(x + r, y); p.arc(x, y, r, 0, TAU); } ctx.fillStyle = css(rgb([89, 158, 208], ICE, n / N * .85), clamp((n + .7) / N * 1.05)); ctx.fill(p); });
  ctx.restore();
}

/* ---------- droplets ---------- */
let DROPS = [];
function buildDrops() {
  const r = seeded(11), T = b(E.leap);
  for (let i = 0; i < 330; i++) { const a = r() * TAU, v = 240 + 860 * r() ** 1.4; DROPS.push({ t: T - .05 + .16 * r(), p: [600 + 90 * Math.cos(a), SEA - 20, 40 + 90 * Math.sin(a)], v: [Math.cos(a) * v, -(1150 + 2050 * r() ** .8), Math.sin(a) * v * .8], s: 2.4 + 17 * r() ** 4.2, g: 3700, k: r() }); }
  for (let i = 0; i < 10; i++) { const a = r() * TAU; DROPS.push({ t: T + .02 * r(), p: [560 + 260 * Math.cos(a), SEA - 40, 560 + 180 * r()], v: [Math.cos(a) * 520, -(1500 + 1500 * r()), 200 * r()], s: 13 + 17 * r(), g: 3700, k: r(), soft: 1 }); }
  // water that runs off the whale during the jump
  for (let i = 0; i < 90; i++) { const u = .06 + .66 * r(), t0 = whaleTime(u), p = heroPath(u), q = heroPath(u + .02); DROPS.push({ t: t0, p: [p.x + (r() - .5) * p.size * .55, p.y + (r() - .3) * p.size * .5, 60], v: [(q.x - p.x) * 7 + (r() - .5) * 260, (q.y - p.y) * 9 - 60 * r(), (r() - .5) * 200], s: 2.2 + 7 * r() ** 2, g: 3000, k: r() }); }
  // splashes of the four companions, where they break through and where they dive
  E.whales.forEach((x, i) => { for (const [ti, X] of [[b(x), JX[i]], [b(x) + JT * .93, JX[i] - JD]]) for (let j = 0; j < 26; j++) { const a = (r() - .5) * 1.9; DROPS.push({ t: ti + .03 * r(), p: [X + 34 * (r() - .5), 934, -20], v: [Math.sin(a) * 420, -Math.cos(a) * (380 + 700 * r()), 60 * r()], s: 2.4 + 7 * r() ** 2.4, g: 2700, k: r(), life: .7, back: 1 }); } });
  // title characters flick a little water
  E.chars.forEach((x, i) => { for (let j = 0; j < 9; j++) { const a = (r() - .5) * 2.2; DROPS.push({ t: b(x) + .03, p: [346 + 74 * i + 30 * (r() - .5), 770, 10], v: [Math.sin(a) * 260, -Math.cos(a) * (250 + 420 * r()), 0], s: 1.8 + 3.8 * r() ** 2, g: 2300, k: r(), life: .55 }); } });
}
function drops(ctx, t, c, behind) {
  ctx.save(); ctx.globalCompositeOperation = 'lighter';
  for (const d of DROPS) {
    const u = t - d.t; if (!!d.back !== behind || u < 0 || u > (d.life || 1.25)) continue;
    const at = v => proj(c, d.p[0] + d.v[0] * v, d.p[1] + d.v[1] * v + d.g * v * v / 2, d.p[2] + d.v[2] * v), p = at(u); if (!d.life && d.p[1] + d.v[1] * u + d.g * u * u / 2 > SEA + 10) continue;
    const a = (d.life ? 1 - sm(u, d.life * .45, d.life) : 1 - sm(u, .75, 1.2)) * (d.soft ? .075 : .6 + .4 * d.k), r = d.s * p[2] * .5, col = rgb(SKY, [246, 249, 255], d.k);
    if (d.soft) { const R = r * 3, g = ctx.createRadialGradient(p[0], p[1], 0, p[0], p[1], R); g.addColorStop(0, css(col, a * .8)); g.addColorStop(.78, css(SKY, a)); g.addColorStop(.9, css(SKY, a * .7)); g.addColorStop(1, css(SKY, 0)); ctx.fillStyle = g; ctx.beginPath(); ctx.arc(p[0], p[1], R, 0, TAU); ctx.fill(); continue; }
    const q = at(u + .004), an = Math.atan2(q[1] - p[1], q[0] - p[0]), sp = Math.hypot(q[0] - p[0], q[1] - p[1]) / .004, el = 1 + Math.min(.55, sp / 5200);
    ctx.beginPath(); ctx.ellipse(p[0], p[1], r * el, r / Math.sqrt(el), an, 0, TAU);
    if (r < 3) { ctx.fillStyle = css(col, a); ctx.fill(); continue; }
    // larger drops are little lenses: faint body, lit rim, one highlight
    ctx.fillStyle = css(BLUE, a * .3); ctx.fill(); ctx.lineWidth = Math.max(1, r * .2); ctx.strokeStyle = css(col, a * .62); ctx.stroke();
    ctx.beginPath(); ctx.ellipse(p[0], p[1], r * .66, r * .66, 0, .25, 1.75); ctx.lineWidth = Math.max(1, r * .26); ctx.lineCap = 'round'; ctx.strokeStyle = css(ICE, a * .55); ctx.stroke();
    ctx.beginPath(); ctx.arc(p[0] - r * .34, p[1] - r * .38, r * .2, 0, TAU); ctx.fillStyle = css([255, 255, 255], a); ctx.fill();
  }
  ctx.restore();
}

/* ---------- the big whale ---------- */
const SLOT = { x: 236, y: 731, size: 97 };
const whaleTime = u => mix(b(E.leap), b(E.land), u);
function heroPath(u) {
  u = clamp(u); const k = 1 - u, y = k * k * (SEA + 60) + 2 * k * u * -190 + u * u * SLOT.y, x = mix(660, SLOT.x, Math.pow(sm(u, .1, 1), 1.25));
  return { x, y, size: SLOT.size + 590 * (1 - Math.pow(s5(u, .3, 1), .92)), rot: mix(1.42, -.42, sm(u, .02, .86)) * (1 - s5(u, .86, 1)) };
}
function hero(t, c) {
  const tl = b(E.land), u = (t - b(E.leap)) / (tl - b(E.leap));
  let q = heroPath(u), wag, ph = t * 15;
  const land = t - tl, sq = land > 0 ? .3 * dec(land, .16) * Math.sin(land * 30) : 0;
  wag = mix(1.15, .16, sm(t, tl - .1, tl + .3)) + .7 * dec(t - b(E.max), .3) + .6 * dec(t - b(E.lock), .25);
  const p = proj(c, q.x, q.y, 0), px = proj(c, q.x + 1, q.y, 0), py = proj(c, q.x, q.y + 1, 0);
  const w = { main:true, x: p[0], y: p[1], m: [px[0] - p[0], px[1] - p[1], py[0] - p[0], py[1] - p[1], 0, 0], size: q.size, rot: q.rot + sq * .5, flip: 1 + sq * .25, wag, ph, a: 1, glow: .9 * (1 - sm(t, tl - .1, tl + .5)) + .5 * dec(t - b(E.max), .5), col: [251, 251, 253] };
  // later it leaves the title and becomes the assistant's portrait
  const g0 = b(E.send) + .1, g1 = b(E.reply[0]) - .03, k = s5(t, g0, g1);
  if (k > 0) {
    const s0 = SLOT.size * p[2], X = mix(p[0], 98, k), Y = mix(p[1], 378, k) - 150 * Math.sin(Math.PI * k);
    return { ...w, x: X, y: Y, m: null, size: mix(s0, 70, k) * (1 + .5 * Math.sin(Math.PI * k)), rot: -.7 * Math.sin(TAU * k) * (1 - k), wag: .16 + 1.1 * Math.sin(Math.PI * k) + .3 * dec(t - b(E.heart), .4), glow: .5 * Math.sin(Math.PI * k), a: 1 - sm(t, HIT + .55, HIT + .85) };
  }
  return w;
}

/* ---------- companions ---------- */
const JX = [905, 705, 505, 305], JD = 170, JT = .76, JH = i => 2230 + 110 * i, TINT = [[98, 128, 255], [126, 152, 255], [158, 180, 255], [190, 206, 255]];
function companion(i, t, c) {
  const t0 = b(E.whales[i]), u = (t - t0) / JT; if (u < 0) return null;
  const jx = v => JX[i] - JD * v, jy = v => 965 - JH(i) * v * (1 - v), size = 172 - 9 * i;
  let x, y, z = -45, rot, flip = 1, wag = .9, a = 1, sz = size;
  // idle: swim along under the composer, hopping a little with the typing
  const id = v => { const s = v * 1.25 + i * 1.55; let hop = 0; for (const tt of HOPS) hop += hit(v - tt - i * .02, .09) * 20; return { x: 225 + 205 * i + 46 * Math.sin(s), y: 1392 + 34 * Math.sin(s * 1.7 + i) + 26 * (i & 1) - hop, f: Math.cos(s) > 0 ? -1 : 1, fl: -Math.tanh(Math.cos(s) * 5) }; };
  if (u < 1) { x = jx(u); y = jy(u); rot = Math.atan2(-JH(i) * (1 - 2 * u), JD) * -.66; }
  else { const k = s5(t, t0 + JT + .05, t0 + JT + .75), o = id(t); x = mix(jx(1), o.x, k); y = mix(965, o.y, k) + 90 * Math.sin(Math.PI * k); rot = -.12 * Math.sin(t * 2 + i); flip = mix(1, o.fl, k); wag = .5; sz = mix(size, 104, k); }
  const p = proj(c, x, y, z); return { x: p[0], y: p[1], size: sz * p[2], rot, flip, wag, ph: t * 17 + i * 1.7, a, col: TINT[i], glow: .75 };
}
let HOPS = [];
/* the drawing tour, in film coordinates */
const spl = (P, u) => { u = clamp(u) * (P.length - 1); const i = Math.min(P.length - 2, Math.floor(u)), f = u - i, g = j => P[clamp(j, 0, P.length - 1)], [p0, p1, p2, p3] = [g(i - 1), g(i), g(i + 1), g(i + 2)]; return [0, 1].map(d => .5 * (2 * p1[d] + (p2[d] - p0[d]) * f + (2 * p0[d] - 5 * p1[d] + 4 * p2[d] - p3[d]) * f * f + (3 * p1[d] - p0[d] - 3 * p2[d] + p3[d]) * f * f * f)); };
const TOUR = [
  u => { const y = mix(455, 985, Math.pow(u, .92)), R = mix(40, 285, Math.pow(clamp((y - 455) / 330), .8)) * (1 - .15 * u), th = -1.2 + u * TAU * 2.6; return [mix(690, 600, clamp((y - 455) / 400)) + R * Math.cos(th), y + 26 * Math.sin(th), Math.sin(th)]; },
  u => [...spl([[1150, 640], [985, 610], [880, 800], [960, 880], [700, 905], [500, 965], [640, 1080], [800, 960], [900, 1150], [1010, 1010]], u), .4],
  u => [...spl([[-80, 960], [20, 640], [140, 620], [215, 820], [90, 900], [250, 1000], [390, 940], [470, 1080], [230, 1120], [110, 1190]], u), .4],
  u => [mix(95, 960, u), 1228 + 92 * Math.sin(u * TAU * 2.5 + .6), .6 + .4 * Math.cos(u * TAU * 2.5)]];
function tourAt(i, t) {
  const t0 = b(E.draw0) - .06, t1 = b(E.draw1), u = (t - t0) / (t1 - t0 - .16);
  const P = TOUR[i](clamp(u)), ring = b(E.pulse[1]) - .08 + i * .02, k = s5(t, ring, ring + .42), an = i * TAU / 4 + (t - ring) * 2.6 - .5, R = 142 + 10 * Math.sin(t * 9 + i) - 30 * hit(t - b(E.pulse[2]), .1);
  return { x: mix(P[0], 317 + R * 1.12 * Math.cos(an), k), y: mix(P[1], 1216 + R * Math.sin(an), k), d: mix(P[2], .8, k), k };
}
function painter(i, t, c) {
  const w = companion(i, t, c); if (!w) return null; const k = s5(t, b(E.send) + .04 + i * .02, b(E.draw0) + .05 + i * .02); if (k <= 0) return w;
  const p = tourAt(i, t), q = tourAt(i, t + .012), dx = (q.x - p.x) / .012, dy = (q.y - p.y) / .012, sp = Math.hypot(dx, dy) + 1, out = t - HIT;
  let X = mix(w.x, p.x, k), Y = mix(w.y, p.y, k), a = 1, size = mix(w.size, mix(66, 98, .5 + .5 * p.d), k);
  if (out > 0) { const an = i * TAU / 4 + (HIT - b(E.pulse[1]) + .08) * 2.6 - .5, v = 1 - Math.exp(-out * 3.2); X += Math.cos(an) * 900 * v; Y += Math.sin(an) * 700 * v - 420 * v + 900 * out * out; a = 1 - sm(out, .22, .55); }
  return { ...w, x: X, y: Y, size, a: a * mix(1, .62 + .38 * clamp(p.d * 1.4 + .6), k), flip: mix(w.flip, -Math.tanh(dx / 260), k), rot: mix(w.rot, clamp(Math.atan2(dy, Math.abs(dx) + 160), -1.1, 1.1) * Math.tanh(dx / 260) * .85, k), wag: mix(w.wag, clamp(.5 + sp / 1900, .5, 1.25), k), ph: t * 22 + i * 1.7, glow: 1 };
}

/* ---------- campus line drawing ---------- */
const LSTY = { sign: [[255, 247, 238], 3, 1], bar: [[176, 196, 255], 1.9, .7], tower: [[134, 170, 255], 2.2, .98], lib: [[118, 156, 255], 2, .86], tree: [[102, 140, 246], 1.9, .75], leaf: [[84, 116, 214], 1.35, .62], step: [[100, 134, 226], 1.5, .6], grass: [[76, 108, 212], 1.6, .68] };
function buildLines() {
  const r = seeded(5), D0 = b(E.draw0), D1 = b(E.draw1) - .16;
  const near = (i, x, y) => { let best = 1e9, bu = 0; for (let j = 0; j <= 220; j++) { const p = TOUR[i](j / 220), d = Math.hypot(p[0] - x, (p[1] - y) * (i === 0 ? 2.4 : 1)); if (d < best) { best = d; bu = j / 220; } } return [bu, best]; };
  for (const L of LINES) {
    let l = 0; L.s = [0]; for (let i = 1; i < L.p.length; i++) L.s.push(l += Math.hypot(L.p[i][0] - L.p[i - 1][0], L.p[i][1] - L.p[i - 1][1])); L.len = l;
    const [x, y] = L.p[L.p.length >> 1]; let u, d;
    if (L.k === 'tower' && y < 990 && x > 345) [u, d] = near(0, x, y);
    else if (L.k === 'sign' || L.k === 'bar') { const xs = L.p.map(q => q[0]); u = L.k === 'bar' ? .05 : clamp((Math.min(...xs) - 95) / 900); d = 0; }
    else if (L.k === 'grass') { u = .32 + .5 * clamp((y - 1310) / 610) ** .7 + .1 * Math.abs(x - 540) / 540; d = 60 * r(); }
    else[u, d] = near(x > 560 && y < 1300 ? 1 : 2, x, y);
    L.t = D0 + u * (D1 - D0) + Math.min(.16, d * .0007) + .035 * r(); L.d = clamp(L.len / (L.k === 'sign' ? 1900 : L.k === 'bar' ? 1500 : 900), .05, L.k === 'sign' ? .34 : .5); L.g = L.k === 'sign' || L.k === 'bar' ? 'sign' : L.k === 'tower' ? 'tower' : L.k === 'lib' ? 'lib' : L.k === 'grass' ? 'ground' : x < 560 ? 'left' : 'right';
    const q = new Path2D(); L.p.forEach((o, i) => i ? q.lineTo(o[0], o[1]) : q.moveTo(o[0], o[1])); L.path = q;
  }
}
function partial(ctx, L, f) { const T = f * L.len; ctx.beginPath(); ctx.moveTo(L.p[0][0], L.p[0][1]); for (let i = 1; i < L.p.length; i++) { if (L.s[i] <= T) { ctx.lineTo(L.p[i][0], L.p[i][1]); continue; } const k = (T - L.s[i - 1]) / Math.max(1e-6, L.s[i] - L.s[i - 1]); ctx.lineTo(mix(L.p[i - 1][0], L.p[i][0], k), mix(L.p[i - 1][1], L.p[i][1], k)); break; } }
const DEPTH = { tower: .25, lib: .5, left: .7, right: .62, sign: 1, ground: 1.35 };
function campusView(t, film, g) {
  // before the film runs, a small dolly gives the drawing depth; it is exactly the film frame from the hit on
  const k = 1 - s5(t, b(E.draw0) - .1, HIT - .03), d = DEPTH[g], s = 1 + .16 * k * d, m = TRACK && film >= 0 ? TRACK[g === 'ground' ? 'sign' : g][Math.min(film, TRACK.sign.length - 1)] : [1, 0, 0, 1, 0, 0];
  return [s, k * (-40 * d) + 540 * (1 - s), k * (150 * d) + 1100 * (1 - s), m];
}
function campus(ctx, t, film) {
  if (t < b(E.draw0) - .1) return;
  const age = t - HIT, flare = dec(age, .16) * .55;
  ctx.save(); ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.globalCompositeOperation = 'lighter';
  for (const g of Object.keys(DEPTH)) { if(g==='sign'){ctx.save();ctx.globalCompositeOperation='source-over';treesOfLight(ctx,t,film);ctx.restore();}
    const [s, ox, oy, m] = campusView(t, film, g); ctx.save(); ctx.translate(ox, oy); ctx.scale(s, s); ctx.transform(...m);
    const jump = g === 'sign' && age > 0 ? -16 * hit(age, .07) : 0; if (jump) ctx.translate(0, jump);
    for (const L of GROUPS[g]) {
      const u = t - L.t; if (u <= 0) continue; const [col, w, al] = LSTY[L.k], f = u / L.d, fresh = dec(u - L.d * .6, .17) * (u < L.d * .6 ? 1 : 1);
      const hot = f < 1 ? 1 : fresh; ctx.strokeStyle = css(rgb(col, [236, 242, 255], .85 * hot), clamp(al * (.74 + .5 * hot + flare)));
      ctx.lineWidth = w * (1 + .7 * hot); if (f >= 1) ctx.stroke(L.path); else { partial(ctx, L, 1 - (1 - f) ** 1.7); ctx.stroke(); }
      if (hot > .12 && L.k !== 'grass' && L.k !== 'leaf') { ctx.strokeStyle = css(BLUE, .2 * hot); ctx.lineWidth = w * 6; if (f >= 1) ctx.stroke(L.path); else ctx.stroke(); }
    }
    ctx.restore();
  }
  // the empty place in the sign
  const kS = sm(t, b(E.draw0) + .36, b(E.draw0) + .68); if (kS > 0 && age < 0) { const [s, ox, oy] = campusView(t, -1, 'sign'); ctx.save(); ctx.translate(ox, oy); ctx.scale(s, s); let beat = 0; for (const p of E.pulse) beat += hit(t - b(p), .07); ctx.beginPath(); HEARTB.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)); ctx.closePath(); ctx.fillStyle = css(RED, (.05 + .16 * beat) * kS); ctx.fill(); ctx.setLineDash([13, 11]); ctx.lineDashOffset = -t * 70; ctx.strokeStyle = css(rgb([255, 96, 116], [255, 200, 208], beat * .7), clamp((.62 + .5 * beat) * kS)); ctx.lineWidth = 2.6 + 1.6 * beat; ctx.stroke(); ctx.restore(); }
  ctx.restore();
}
function trails(ctx, t, c) {
  if (t < b(E.send) + .05 || t > HIT + .5) return; ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.lineCap = 'butt';
  for (let i = 0; i < 4; i++) {
    const N = 44, span = .36; let prev = null;
    for (let j = 0; j <= N; j++) { const tt = t - span * j / N; if (tt < b(E.send) + .02) break; const w = painter(i, tt, c); if (!w) break; const f = 1 - j / N; if (prev) { ctx.strokeStyle = css(rgb(BLUE, ICE, f * f), .5 * f * f * w.a); ctx.lineWidth = 1 + 11 * f * f; ctx.beginPath(); ctx.moveTo(prev.x, prev.y); ctx.lineTo(w.x, w.y); ctx.stroke(); } prev = w; }
  }
  ctx.restore();
}

/* ---------- light effects on the interface plane ---------- */
function rrect(x, y, w, h, r, n = 260) {
  const L = 2 * (w - 2 * r) + 2 * (h - 2 * r) + TAU * r, seg = [[w - 2 * r, s => [x + r + s, y]], [Math.PI / 2 * r, s => [x + w - r + r * Math.sin(s / r), y + r - r * Math.cos(s / r)]], [h - 2 * r, s => [x + w, y + r + s]], [Math.PI / 2 * r, s => [x + w - r + r * Math.cos(s / r), y + h - r + r * Math.sin(s / r)]], [w - 2 * r, s => [x + w - r - s, y + h]], [Math.PI / 2 * r, s => [x + r - r * Math.sin(s / r), y + h - r + r * Math.cos(s / r)]], [h - 2 * r, s => [x, y + h - r - s]], [Math.PI / 2 * r, s => [x + r - r * Math.cos(s / r), y + r - r * Math.sin(s / r)]]], out = [];
  for (let i = 0; i < n; i++) { let s = L * i / n; for (const [l, f] of seg) { if (s <= l) { out.push(f(s)); break; } s -= l; } } return out;
}
let RIM, SPARKS = [];
function buildSparks() { const r = seeded(21); for (let i = 0; i < 150; i++) { const k = Math.floor(r() * RIM.length), [x, y] = RIM[k], dx = (x - 540) / 480, dy = (y - 1090) / 160, l = Math.hypot(dx, dy); SPARKS.push([x, y, dx / l * (160 + 1500 * r() ** 1.6), dy / l * (120 + 1150 * r() ** 1.6), 260 * r(), 1.8 + 5.4 * r() ** 2.6, .4 + .6 * r()]); } }
const line3 = (ctx, c, P, z = 6) => { ctx.beginPath(); P.forEach(([x, y], i) => { const p = proj(c, x, y, z); i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]); }); };
let TMP;
function softTrail(ctx, T, w, k) { // T: [x0, y0, x1, y1, strength 1..0, perspective], head first
  if (!TMP) { const e = document.createElement('canvas'); e.width = W / 2; e.height = H / 2; TMP = e.getContext('2d'); }
  TMP.setTransform(1, 0, 0, 1, 0, 0); TMP.clearRect(0, 0, W / 2, H / 2); TMP.setTransform(.5, 0, 0, .5, 0, 0); TMP.globalCompositeOperation = 'lighter'; TMP.lineCap = 'butt';
  for (const [x0, y0, x1, y1, g, s] of T) { TMP.strokeStyle = css(BLUE, g); TMP.lineWidth = 2.2 * w * (.25 + .75 * g) * s; TMP.beginPath(); TMP.moveTo(x0, y0); TMP.lineTo(x1, y1); TMP.stroke(); }
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; for (const [bl, al] of [[.9 * w, .75], [3 * w, .95]]) { ctx.filter = `blur(${(bl * SS).toFixed(1)}px)`; ctx.globalAlpha = al * k; ctx.drawImage(TMP.canvas, 0, 0, W, H); } ctx.restore();
}
function energy(ctx, t, c) {
  const t0 = b(E.click_max) + .02, t1 = b(E.max); ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.lineCap = 'butt'; ctx.lineJoin = 'round';
  if (t > t0 && t < t1 + .3) {
    const p = clamp((t - t0) / (t1 - t0)), n = RIM.length, on = sm(t, t0, t0 + .06) * (1 - sm(t, t1, t1 + .25));
    for (const o of [0, .5]) { const hd = (o + .62 + 1.75 * p * p + (t > t1 ? (t - t1) * 5 : 0)) * n, tr = Math.floor(n * (.12 + .3 * p));
      const rim = v => { v = ((v % n) + n) % n; const i = Math.floor(v), q = RIM[i], w = RIM[(i + 1) % n]; return proj(c, mix(q[0], w[0], v - i), mix(q[1], w[1], v - i), 6); }, T = [];
      for (let j = 0; j < tr; j++) { const A = rim(hd - j), B = rim(hd - j - 1); T.push([A[0], A[1], B[0], B[1], (1 - j / tr) ** 2, A[2]]); }
      softTrail(ctx, T, 15, on); for (const [x0, y0, x1, y1, f, s] of T) { ctx.strokeStyle = css(rgb(BLUE, [240, 245, 255], f), on * f); ctx.lineWidth = (1.6 + 7 * f) * s; ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke(); }
      const q = rim(hd); glowAt(ctx, q[0], q[1], 95 * q[2], SKY, .6 * on); ctx.fillStyle = css([240, 245, 255], on); ctx.beginPath(); ctx.arc(q[0], q[1], 4.3 * q[2], 0, TAU); ctx.fill(); }
  }
  const u = t - t1;
  if (u > 0 && u < 1.6) {
    const a = dec(u, .3); line3(ctx, c, [...RIM, RIM[0]]); for (const [w, bl, al, col] of [[64, 34, .55, BLUE], [22, 11, .6, SKY], [5, 0, .95, ICE]]) { ctx.filter = bl ? `blur(${(bl * c.s * SS).toFixed(1)}px)` : 'none'; ctx.strokeStyle = css(col, al * a); ctx.lineWidth = w * c.s; ctx.stroke(); } ctx.filter = 'none';
    for (const dl of [0, .07]) { const v = u - dl; if (v > 0 && v < .7) { const g = eo(v, 0, .7, 2.4), P = rrect(60 - 430 * g, 930 - 430 * g, 960 + 860 * g, 320 + 860 * g, 68 + 400 * g, 160); line3(ctx, c, [...P, P[0]]); ctx.filter = `blur(${(9 * (1 - g) * SS).toFixed(1)}px)`; ctx.strokeStyle = css(SKY, .55 * (1 - g) ** 1.4); ctx.lineWidth = (18 * (1 - g) + 2) * c.s; ctx.stroke(); ctx.filter = 'none'; ctx.strokeStyle = css(ICE, .4 * (1 - g) ** 1.6); ctx.lineWidth = (2.6 * (1 - g) + .8) * c.s; ctx.stroke(); } }
    for (const [x, y, vx, vy, vz, s, L] of SPARKS) { if (u > L) continue; const k = (1 - Math.exp(-5 * u)) / 5, k0 = (1 - Math.exp(-5 * Math.max(0, u - .007))) / 5, p = proj(c, x + vx * k, y + vy * k + 220 * u * u, vz * k), q = proj(c, x + vx * k0, y + vy * k0 + 220 * Math.max(0, u - .007) ** 2, vz * k0); ctx.lineCap = 'round'; ctx.strokeStyle = css(rgb(SKY, [255, 255, 255], .5), (1 - u / L) ** 1.3); ctx.lineWidth = s * p[2]; ctx.beginPath(); ctx.moveTo(q[0], q[1]); ctx.lineTo(p[0] + .01, p[1]); ctx.stroke(); }
  }
  ctx.restore();
}
function rings(ctx, t, c) {
  ctx.save(); ctx.globalCompositeOperation = 'lighter';
  for (const [ti, x, y, z, big] of CLICKS) { const u = t - ti; if (u <= 0 || u > .5) continue; const g = eo(u, 0, .5, 3), r = (14 + (big || 92) * g), P = Array.from({ length: 49 }, (_, i) => [x + r * Math.cos(i / 48 * TAU), y + r * Math.sin(i / 48 * TAU)]); line3(ctx, c, P, z); ctx.strokeStyle = css(ICE, .85 * (1 - g) ** 1.2); ctx.lineWidth = (8 * (1 - g) + 1) * c.s; ctx.stroke(); ctx.fillStyle = css(SKY, .1 * (1 - g)); ctx.fill(); }
  ctx.restore();
}
function comet(ctx, c, f, t, t0, t1, w, z = 130) {
  if (t < t0 || t > t1 + .22) return; ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.lineCap = 'butt'; const N = 60, at = v => { const [x, y] = f(clamp(v)); return proj(c, x, y, z); }, u = (t - t0) / (t1 - t0);
  const T = []; for (let j = 0; j < N; j++) { const g = 1 - j / N, u0 = u - .5 * j / N, u1 = u - .5 * (j + 1) / N; if (u0 <= 0) break; if (u1 >= 1) continue; const p = at(u0), q = at(Math.max(0, u1)); T.push([p[0], p[1], q[0], q[1], g, p[2]]); }
  softTrail(ctx, T, w, 1); for (const [x0, y0, x1, y1, g, s] of T) { ctx.strokeStyle = css(rgb(BLUE, [255, 255, 255], g ** 2), .9 * g); ctx.lineWidth = w * g * s; ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke(); }
  if (u < 1) { const p = at(u); glowAt(ctx, p[0], p[1], w * 5 * p[2], SKY, .5); ctx.fillStyle = css([255, 255, 255], .95); ctx.beginPath(); ctx.arc(p[0], p[1], w * .5 * p[2], 0, TAU); ctx.fill(); }
  ctx.restore();
}
function glowAt(ctx, x, y, r, col, a) { if (a <= .003) return; const g = ctx.createRadialGradient(x, y, 0, x, y, r); g.addColorStop(0, css(col, a)); g.addColorStop(.4, css(col, a * .36)); g.addColorStop(1, css(col, 0)); ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = g; ctx.fillRect(x - r, y - r, 2 * r, 2 * r); ctx.restore(); }

/* ---------- the heart ---------- */
function resample(P, n) { const s = [0]; for (let i = 1; i <= P.length; i++) { const a = P[i - 1], q = P[i % P.length]; s.push(s[i - 1] + Math.hypot(q[0] - a[0], q[1] - a[1])); } const L = s[P.length], o = []; let j = 0; for (let i = 0; i < n; i++) { const T = L * i / n; while (s[j + 1] < T) j++; const k = (T - s[j]) / (s[j + 1] - s[j]), a = P[j], q = P[(j + 1) % P.length]; o.push([mix(a[0], q[0], k), mix(a[1], q[1], k)]); } return o; }
function buildHearts(raw, curve) {
  const N = 220, area = P => P.reduce((s, p, i) => { const q = P[(i + 1) % P.length]; return s + p[0] * q[1] - q[0] * p[1]; }, 0) / 2, norm = P => area(P) > 0 ? P : [...P].reverse();
  const A = norm(Array.from({ length: 400 }, (_, i) => { const a = i / 400 * TAU; return [16 * Math.sin(a) ** 3 / 16.6, -(13 * Math.cos(a) - 5 * Math.cos(2 * a) - 2 * Math.cos(3 * a) - Math.cos(4 * a)) / 16.6 - .08]; }));
  // start both outlines at the bottom tip, then keep left and right halves aligned at the notch
  const tip = P => { let k = 0; P.forEach((p, i) => { if (p[1] > P[k][1]) k = i; }); return [...P.slice(k), ...P.slice(0, k)]; };
  const notch = P => { const xs = P.map(p => p[0]), m = (Math.min(...xs) + Math.max(...xs)) / 2, w = Math.max(...xs) - Math.min(...xs); let k = -1; P.forEach((p, i) => { if (Math.abs(p[0] - m) < w * .16 && i > P.length * .25 && i < P.length * .75 && (k < 0 || p[1] > P[k][1])) k = i; }); return k; };
  const halves = P => { P = tip(resample(norm(P), 900)); const k = notch(P), half = Q => { const s = [0]; for (let i = 1; i < Q.length; i++) s.push(s[i - 1] + Math.hypot(Q[i][0] - Q[i - 1][0], Q[i][1] - Q[i - 1][1])); return Array.from({ length: N / 2 }, (_, i) => { const T = s[s.length - 1] * i / (N / 2); let j = 0; while (s[j + 1] < T) j++; const f = (T - s[j]) / Math.max(1e-6, s[j + 1] - s[j]); return [mix(Q[j][0], Q[j + 1][0], f), mix(Q[j][1], Q[j + 1][1], f)]; }); }; return [...half(P.slice(0, k + 1)), ...half([...P.slice(k), P[0]])]; };
  HEARTA = halves(A); HEARTB = halves(raw); HEARTC = halves(curve);
}
const heartHome = () => ({ x: C.heartX, y: 473, s: 35 });
function heartState(t) {
  const h = heartHome(), t0 = b(E.heart), t1 = b(E.leap2), T = HIT; if (t < t0) return null;
  let beat = 0; for (const p of E.pulse) beat += hit(t - b(p) - .02, .06);
  const pop = spring(t - t0, 3.6, .42), pre = sm(t, t1 - .13, t1) * (1 - sm(t, t1, t1 + .07));
  if (t <= t1) return { x: h.x, y: h.y + 12 * pre, s: h.s * pop * (1 + .2 * beat), sx: 1 + .22 * pre, sy: 1 - .24 * pre, rot: 0, m: 0, beat };
  const u = clamp((t - t1) / (T - t1)), cx = 317, cy = 1217, x = mix(h.x, cx, u * (1.18 - .18 * u)), top = 352, up = .27;
  const y = u < up ? h.y - (h.y - top) * (1 - (1 - u / up) ** 2) : top + (cy - top) * Math.pow((u - up) / (1 - up), 2.15);
  const vy = u < up ? -.6 : clamp((u - up) * 1.5), st = 1 + .2 * Math.abs(vy) * (1 - pre);
  return { x, y, s: mix(h.s, 78, s5(u, .1, 1)), sx: 1 / st, sy: st, rot: -TAU * s5(u, .02, .82) + .16 * Math.sin(Math.PI * u), m: s5(u, .55, .98), beat: .4 };
}
function heartPath(ctx, q) {
  // morph from the glyph to the outline of the real sculpture
  ctx.beginPath(); const c = Math.cos(q.rot), s = Math.sin(q.rot);
  for (let i = 0; i < HEARTA.length; i++) { const a = HEARTA[i], B = HEARTB[i], X = a[0] * q.s, Y = a[1] * q.s, x = mix(X, (B[0] - 317) * q.s / 78, q.m) * q.sx, y = mix(Y, (B[1] - 1217) * q.s / 78, q.m) * q.sy, px = q.x + x * c - y * s, py = q.y + x * s + y * c; i ? ctx.lineTo(px, py) : ctx.moveTo(px, py); }
  ctx.closePath();
}
function heartDraw(ctx, t) {
  const q = heartState(t); if (!q || t > HIT + .05) return; ctx.save();
  if (t > b(E.leap2)) { ctx.globalCompositeOperation = 'lighter'; for (let j = 12; j > 0; j--) { const p = heartState(t - j * .011); if (!p || t - j * .011 < b(E.leap2)) continue; const f = 1 - j / 13; glowAt(ctx, p.x, p.y, p.s * 1.5, RED, .13 * f); } ctx.globalCompositeOperation = 'source-over'; }
  glowAt(ctx, q.x, q.y, q.s * 3.4, RED, .22 + .3 * q.beat); heartPath(ctx, q);
  const g = ctx.createLinearGradient(q.x - q.s * .4, q.y - q.s, q.x + q.s * .3, q.y + q.s); g.addColorStop(0, css([255, 84, 100])); g.addColorStop(.5, css(RED)); g.addColorStop(1, css([226, 22, 52])); ctx.fillStyle = g; ctx.fill(); ctx.restore();
}
/* the real campus opens from the heart in the sign */
const grow = t => { const u = t - HIT; return u <= 0 ? 0 : 1 + .2 * hit(u, .05) + Math.exp(Math.min(1.24, u) * 3.55) - 1 + 2.3 * Math.pow(u, 2.2); };
function aperture(ctx, t, n) {
  if (t < HIT || n < START - 6) return; const k = clamp(Math.floor((n - START) / 2), 0, FILM.length - 1), im = FILM[k]; if (!im) return;
  const m = TRACK ? TRACK.heart[Math.min(k, TRACK.heart.length - 1)] : [1, 0, 0, 1, 0, 0], g = grow(t), z = 1 + .055 * dec(t - HIT, .2) * (1 - sm(t, START / FPS + .45, START / FPS + .8)), cx = m[0] * 317 + m[2] * 1217 + m[4], cy = m[1] * 317 + m[3] * 1217 + m[5];
  const sk = sm(g, 1.02, 2.2), P = HEARTB.map(([x0, y0], i) => { const x = mix(x0, HEARTC[i][0], sk), y = mix(y0, HEARTC[i][1], sk), X = m[0] * x + m[2] * y + m[4], Y = m[1] * x + m[3] * y + m[5]; return [cx + (X - cx) * g * z, cy + (Y - cy) * g * z]; }), path = new Path2D(); P.forEach(([x, y], i) => i ? path.lineTo(x, y) : path.moveTo(x, y)); path.closePath();
  const a = 1 - sm(g, 5, 26); ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.lineJoin = 'round'; const gw = Math.min(2.1, .55 + g * .2); for (const [w, bl, al, col] of [[70, 34, .5, [255, 74, 108]], [26, 13, .6, [255, 130, 158]]]) { ctx.filter = `blur(${(bl * gw * SS).toFixed(1)}px)`; ctx.strokeStyle = css(col, al * a); ctx.lineWidth = w * gw; ctx.stroke(path); } ctx.filter = 'none'; ctx.restore();
  ctx.save(); ctx.clip(path); ctx.translate(cx, cy); ctx.scale(z, z); ctx.translate(-cx, -cy); ctx.imageSmoothingEnabled = z !== 1; ctx.imageSmoothingQuality = 'high'; ctx.drawImage(im, 0, 0, W, H); // at z = 1 every film pixel lands on exactly 2x2 canvas pixels
  // the glyph's flat red melts into the painted sculpture
  const fl = 1 - sm(t, HIT + .02, HIT + .2); if (fl > 0) { ctx.fillStyle = css(rgb(RED, [255, 220, 226], .5 * dec(t - HIT, .05)), fl); ctx.beginPath(); HEARTB.forEach(([x, y], i) => { const X = m[0] * x + m[2] * y + m[4], Y = m[1] * x + m[3] * y + m[5]; i ? ctx.lineTo(X, Y) : ctx.moveTo(X, Y); }); ctx.closePath(); ctx.fill(); }
  const wl = dec(t - HIT, .24); if (wl > .01) { ctx.setTransform(SS, 0, 0, SS, 0, 0); ctx.globalCompositeOperation = 'lighter'; ctx.lineJoin = 'round'; for (const [w, bl, al] of [[34, 17, .5], [10, 5, .45]]) { ctx.filter = `blur(${(bl * gw * SS).toFixed(1)}px)`; ctx.strokeStyle = css([255, 168, 186], al * wl); ctx.lineWidth = w * gw; ctx.stroke(path); } ctx.filter = 'none'; } ctx.restore();
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = css([255, 236, 240], .9 * a); ctx.lineWidth = 3.2; ctx.stroke(path); ctx.restore();
}

/* ---------- page elements ---------- */
const tf = (el, m, o) => { el.style.transform = m; if (o !== undefined) { o = clamp(o); el.style.opacity = o.toFixed(4); el.style.visibility = o < .003 ? 'hidden' : 'visible'; } };
const chev = `<svg class="c" width="15" height="27" viewBox="0 0 13 24"><path d="M2 2L11 12L2 22" fill="none" stroke="#a5a5ab" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
const tick = (id, y) => `<svg class="abs" id="${id}" style="right:34px;top:${y}px" width="34" height="25" viewBox="0 0 34 25"><path d="M3 13L12 22L31 3" fill="none" stroke="#e6e5ea" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
const tag = s => `<span class="tag" style="display:inline-block;width:98px;height:51px;line-height:49px;font-size:32px;vertical-align:-3px;${s || ''}">1214</span>`;
function buildDOM() {
  $('title').innerHTML = [...'探索未至之境'].map((ch, i) => `<span style="left:${74 * i}px">${ch}</span>`).join('');
  $('edges').innerHTML = Array.from({ length: 6 }, (_, i) => `<div class="abs edge" style="width:960px;height:320px;background:${css(rgb([49, 70, 92], [8, 20, 39], i / 5))}"></div>`).join('');
  const split = s => [...s].map(ch => `<i style="font-style:normal;display:inline-block">${ch}</i>`).join('');
  $('nmA').innerHTML = split('DeepSeek-V4-Pro'); $('nmB').innerHTML = split('DeepSeek-V4.1-Flash');
  $('pMain').innerHTML = `<div class="hl" style="height:92px"></div>` + [['模型', `<span class="v" data-a>DeepSeek-V4-Pro</span><span class="v" data-b>DeepSeek-V4.1-Flash ${tag()}</span>`], ['推理等级', `<span class="v" data-a2>High</span><span class="v" data-b2>Max</span>`], ['智能体团队协作', '<span class="v">关闭</span>']].map(([l, v], i) => `<div class="row" style="top:${ROW[i] - 832 - 46 - 2}px"><span class="l">${l}</span>${v}${chev}</div>`).join('');
  const L = [['DeepSeek-V4.1-Flash', 1], ['DeepSeek-V4-Pro', 0], ['DeepSeek-V4.1-Flash', 1], ['DeepSeek-V4-Pro', 0]];
  $('pList').innerHTML = `<div class="hl" style="height:92px"></div><div class="head" data-h style="top:26px;font-size:35px;color:#7c7c84">搜索模型...</div>` + [['DeepSeek 账号', 68], ['DeepSeek API', 199]].map(([s, y]) => `<div class="head" data-h style="top:${y * 1.9 - 27}px">${s}</div>`).join('') + L.map(([s, g], i) => `<div class="row" style="top:${LIST[i] - LTOP - 46 - 2}px"><span class="l">${s}${g ? ' ' + tag('margin-left:4px') : ''}</span>${i === 1 ? tick('ckList', 34) : ''}</div>`).join('');
  $('pLevel').innerHTML = `<div class="hl" style="height:92px"></div>` + ['Low', 'High', 'Max'].map((s, i) => `<div class="row" style="top:${ROW[i] - 832 - 46 - 2}px"><span class="l">${s}</span>${i ? tick('ck' + s, 34) : ''}</div>`).join('');
  $('pTeam').innerHTML = `<div class="hl" style="top:10px;height:92px"></div><div class="row" style="top:9px"><span class="l">开启智能体团队协作</span><div class="abs" id="track" style="right:30px;top:19px;width:97px;height:54px;border-radius:27px"><div class="abs" id="knob" style="top:6px;width:42px;height:42px;border-radius:50%"></div></div></div><div class="abs nw" id="teamtx" style="left:30px;top:114px;font-size:32.5px;line-height:48px;color:#c3c5c9">通过共享任务板协调多个智能体的分工与<br>进度，复杂任务表现更佳，token 开销也<br>相应更高。</div>`;
  const M = [['标准模式', '处理代码、文件和资料，适合大多数任务。Agent 会', '按需使用检索、编辑和终端等工具。'], ['聊天模式', '接近 DeepSeek 网页端的对话体验：按需联网搜索、', '阅读链接后作答。不读写文件，也不运行命令。'], ['PTC 模式', '包含标准模式的所有能力，更适合批量调用工具，并', '对结果进行筛选、整理、去重、统计或汇总的任务。'], ['极简模式', 'Agent 使用终端和图片读取工具，并支持上下文压', '缩，适合测试和对比其基础表现。'], ['创造模式', '用对话定制 DSH：让 Agent 编写插件，添加新功能', '或界面；也能组合工具和提示词，创建自己的模式。']];
  $('pMode').innerHTML = `<div class="hl" style="height:177px;border-radius:30px"></div>` + M.map(([a, d, e], i) => `<div class="item" style="top:${9 + 177 * i}px"><div class="t">${a}</div><div class="d">${d}<br>${e}</div>${i === 0 ? tick('ckMode', 84) : ''}</div>`).join('');
  let k = 0; $('typed').innerHTML = TL.prompt.map(l => `<div style="height:70px">${[...l].map(ch => `<i data-n="${k++}">${ch}</i>`).join('')}</div>`).join('');
  $('bubtx').innerHTML = TL.prompt.map(l => `<div style="height:62px">${[...l].map(ch => `<i>${ch}</i>`).join('')}</div>`).join('');
  $('ans').innerHTML = TL.reply.map(s => `<span>${s}</span>`).join('');
}
function measure() {
  // sizes with every transform off
  $('world').style.transform = 'none'; const w = e => e.getBoundingClientRect();
  C.lvA = $('lvA').offsetWidth; C.lvB = $('lvB').offsetWidth; C.nmA = $('nmA').offsetWidth; C.nmB = $('nmB').offsetWidth;
  $('nmA').style.right = 52 + C.lvA + 10 + 'px'; $('tagB').style.right = '0px';
  C.chars = [...$('typed').querySelectorAll('i')]; const o = w($('typed')); C.car = C.chars.map(e => { const r = w(e); return [r.right - o.left, r.top - o.top, r.left - o.left]; });
  const a = w($('ans')); C.heartX = a.left + $('ans').offsetWidth * 1 + 44; const last = $('ans').lastElementChild.getBoundingClientRect(); C.heartX = last.right + 48;
  C.bub = [$('bubtx').offsetWidth, $('bubtx').offsetHeight]; $('bubbg').style.width = C.bub[0] + 80 + 'px'; $('bubbg').style.height = C.bub[1] + 52 + 'px';
}
function popup(el, t, open, close, dir, o = {}) {
  const k = spring(t - open, 3.1, .66), g = eo(t, close, close + (o.out || .15), 2), on = t > open && g < 1; if (!on) { tf(el, 'none', 0); return 0; }
  const a = clamp((t - open) / .07) * (1 - g), z = mix(-30, 92, k), s = mix(.8, 1, k) * (1 - .07 * g);
  tf(el, `translate3d(${(o.dx || 0) * (1 - k) - (o.dxo || 0) * g}px,${dir * 46 * (1 - k)}px,${z}px) rotateX(${dir * -26 * (1 - k)}deg) scale(${s})`, a); return a;
}
const cascade = (rows, t, open, step = .024, dy = 34) => rows.forEach((r, i) => { const k = spring(t - open - .02 - i * step, 3.4, .72); tf(r, `translate3d(0,${dy * (1 - k)}px,0)`, clamp((t - open - .01 - i * step) / .07)); });
const hl = (el, y, a, col) => { tf(el, `translate3d(0,${y}px,0)`, a); el.style.background = col || '#324e6d'; };

function dom(t, c) {
  const world = $('world'), gone = t > b(E.send) + .62; world.style.display = gone ? 'none' : ''; if (gone) return;
  world.style.transform = `translate3d(${CX}px,${CY}px,0) rotateZ(${c.roll}deg) rotateX(${c.pitch}deg) rotateY(${c.yaw}deg) scale3d(${c.s},${c.s},${c.s}) translate3d(${-c.X}px,${-c.Y}px,0)`;
  const send = t - b(E.send), leave = sm(send, .02, .3), P = (x, y) => $(x), pops = [];
  /* title */
  const chars = $('title').children, bob = i => 7 * dec(t - b(E.max), .25) * Math.sin((t - b(E.max)) * 24 - i * .8);
  const topA = (1 - sm(t, b(E.click_create), b(E.click_create) + .25)) * (1 - leave);
  for (let i = 0; i < 6; i++) { const u = t - b(E.chars[i]), k = spring(u, 2.9, .46); tf(chars[i], `translate3d(0,${96 * (1 - k) + bob(i)}px,${-60 * (1 - k)}px) rotateX(${-75 * (1 - k)}deg) scale(${mix(.55, 1, k)})`, clamp(u / .07) * topA); }
  { const u = t - b(E.pill), k = spring(u, 3.6, .42); tf($('pill'), `translate3d(0,0,${26 * k}px) scale(${mix(.2, 1, k)}) rotate(${-14 * (1 - k)}deg)`, clamp(u / .05) * topA); }
  /* chips */
  for (const [id, x] of [['chip1', E.chips[0]], ['chip2', E.chips[1]]]) { const u = t - b(x), k = spring(u, 3.2, .5); tf($(id), `translate3d(${-30 * (1 - k)}px,${26 * (1 - k)}px,0) scale(${mix(.7, 1, k)})`, clamp(u / .06) * (id === 'chip1' ? topA : 1 - sm(send, -.03, .09))); }
  const mo = t > b(E.click_mode) - .22 && t < b(E.click_create) + .2 ? 1 : 0, cre = t - b(E.click_create), kc = spring(cre - .05, 3, .55);
  $('chip2bg').style.opacity = follow(t, [[0, 0], [b(E.click_mode) - .34, 1, 30], [b(E.click_create) + .34, 0, 14]]); $('chip2bg').style.background = css(rgb([39, 63, 89], [48, 99, 151], 1.1 * dec(cre - .03, .5) * (cre > 0 ? 1 : 0)));
  tf($('mode0'), `translate3d(0,${-34 * kc}px,0)`, 1 - clamp((cre - .04) / .08)); tf($('mode1'), `translate3d(0,${40 * (1 - kc)}px,0)`, clamp((cre - .06) / .08));
  $('ring').style.transform = `rotate(${360 * eo(cre, 0, .7, 3) + 40 * hit(t - b(E.click_mode), .07)}deg) scale(${1 + .4 * hit(cre, .1)})`; $('ring').style.stroke = css(rgb([239, 238, 241], [150, 178, 255], cre > 0 ? .35 + .65 * dec(cre, .6) : 0));
  $('chev2').style.transform = `scaleY(${1 - 2 * follow(t, [[0, 0], [b(E.click_mode), 1, 34], [b(E.click_create) + .02, 0, 34]])})`;
  /* composer opens from a line of light */
  const o0 = b(E.open), kw = eo(t, o0 - .2, o0 + .06, 4), kh = spring(t - o0, 2.7, .6), hgt = Math.max(5, mix(5, 320, kh)), wid = 960 * kw * (1 - .0 * leave), px = 480 - wid / 2, py = 160 - hgt / 2, press = -7 * hit(t - b(E.send), .06) + 0;
  const max = t - b(E.max), tint = max > 0 ? .8 * dec(max, .34) + .07 * (1 - leave) : .25 * sm(t, b(E.click_max), b(E.max)), hot = 1 - sm(t, o0 - .02, o0 + .3);
  const pc = rgb(rgb([26, 45, 70], [51, 86, 128], tint), [196, 212, 255], hot);
  const pl = $('plate').style; pl.left = px + 'px'; pl.top = py + 'px'; pl.width = wid + 'px'; pl.height = hgt + 'px'; pl.borderRadius = Math.min(68, hgt / 2) + 'px'; pl.background = css(pc);
  pl.boxShadow = `0 ${40 * kh}px ${90 * kh}px rgba(0,0,0,.42), 0 0 ${60 + 40 * tint}px ${css(BLUE, .8 * hot * kw + .5 * tint * (max > 0 ? dec(max, .8) + .15 : 1))}, inset 0 0 0 1.5px ${css(rgb([62, 61, 66], SKY, clamp(tint * 1.2)), .55)}`;
  [...$('edges').children].forEach((e, i) => { const s = e.style; s.left = px + 'px'; s.top = py + 'px'; s.width = wid + 'px'; s.height = hgt + 'px'; s.borderRadius = Math.min(68, hgt / 2) + 'px'; s.transform = `translate3d(0,0,${-3 - 3 * i}px)`; s.opacity = kh > .5 ? 1 - leave : 0; });
  tf($('composer'), `translate3d(0,${press + 70 * leave}px,0) scale(${1 - .05 * leave})`, clamp((t - o0 + .21) / .05) * (1 - leave));
  const ki = sm(t, o0 + .1, o0 + .3); $('inner').style.opacity = ki; $('inner').style.transform = `translate3d(0,${16 * (1 - ki)}px,0)`;
  /* model button */
  const lk = t - b(E.lock), kb = spring(lk, 3.2, .55), mx = t - b(E.click_max) - .04, km = spring(mx, 3.4, .5);
  const bgA = follow(t, [[0, 0], [b(E.click_model) - .17, 1, 34], [b(E.click_model) + .2, 0, 20], [b(E.lock), 1, 60], [b(E.lock) + .2, 0, 12], [b(E.click_max) + .05, 1, 40], [b(E.max) + .17, 0, 10]]), wB = lk > 0;
  const full = wB ? 52 + C.lvB + 22 + C.nmB + 12 + 80 + 14 : 52 + C.lvA + 10 + C.nmA + 18; const bg = $('btnbg'); bg.style.width = full + 'px'; bg.style.opacity = clamp(bgA); bg.style.background = css(rgb([43, 63, 87], [53, 97, 152], clamp(1.2 * (lk > 0 ? dec(lk, .22) : 0) + .8 * (mx > 0 ? dec(mx, .5) : 0))));
  [...$('nmA').children].forEach((e, i) => tf(e, `translate3d(0,${-44 * eo(lk, i * .004, .1 + i * .004, 2)}px,0)`, 1 - clamp((lk - i * .004) / .08)));
  const lvw = mix(C.lvA, C.lvB, clamp(km)); $('nmB').style.right = 52 + lvw + 10 + 'px'; [...$('nmB').children].forEach((e, i) => { const k = spring(lk - .01 - i * .008, 3.6, .55); tf(e, `translate3d(0,${46 * (1 - k)}px,0)`, clamp((lk - i * .008) / .05)); });
  $('tagB').style.right = 52 + lvw + 22 + C.nmB + 'px'; tf($('tagB'), `scale(${spring(lk - .06, 3.4, .38)})`, clamp((lk - .06) / .04));
  tf($('lvA'), `translate3d(0,${-40 * clamp(km)}px,0)`, 1 - clamp(mx / .07)); tf($('lvB'), `translate3d(0,${42 * (1 - km)}px,0) scale(${1 + .3 * dec(mx, .2) * (mx > 0 ? 1 : 0)})`, clamp(mx / .06)); $('lvB').style.color = css(rgb([133, 134, 139], [156, 184, 255], mx > 0 ? .35 + .65 * dec(mx, .9) : 0));
  const op = [[E.click_model, E.pick + .16], [E.main2, E.click_max + .1], [E.main3, E.team_close]]; let kv = 0; for (const [p, q] of op) kv += spring(t - b(p), 4, .8) - spring(t - b(q), 4, .8); $('chev').style.transform = `scaleY(${1 - 2 * kv})`;
  /* popovers */
  const HL = id => $(id).querySelector('.hl'), rows = id => [...$(id).querySelectorAll('.row,.item,[data-h]')];
  const main = $('pMain'), cur = [[E.click_model, E.click_row1 + .03, 0], [E.main2, E.click_row2 + .03, 1], [E.main3, E.click_row3 + .03, 2]].find(([p, q]) => t > b(p) && t < b(q) + .16);
  if (cur) { const [p, q, w] = cur; pops.push(popup(main, t, b(p), b(q), 1, { dxo: w ? 90 : 0 })); cascade(rows('pMain'), t, b(p)); const y0 = ROW[w] - 832 - 48, on = [b(E.click_model) + .19, b(E.row2) - .02, b(E.row3) - .02][w], ck = [b(E.click_row1), b(E.click_row2), b(E.click_row3)][w]; hl(HL('pMain'), y0, sm(t, on, on + .05), css(rgb([59, 58, 64], [70, 84, 140], hit(t - ck, .05)))); } else tf(main, 'none', 0);
  main.querySelector('[data-a]').style.opacity = wB ? 0 : 1; main.querySelector('[data-b]').style.opacity = wB ? 1 : 0; const isMax = mx > 0; main.querySelector('[data-a2]').style.opacity = isMax ? 0 : 1; main.querySelector('[data-b2]').style.opacity = isMax ? 1 : 0;
  { const el = $('pList'), p = b(E.click_row1) + .01, q = b(E.pick) + .1, r = rows('pList'), T = E.ticks.map(b); pops.push(popup(el, t, p, q, 1, { out: .13 })); cascade(r, t, p, .016, 44);
    const V = TL.hover, y = follow(t, [[0, LIST[V[0]] - LTOP - 48], ...T.slice(1).map((x, i) => [x - .02, LIST[V[i + 1]] - LTOP - 48, 62])]), pk = t - b(E.pick); hl(HL('pList'), y, sm(t, T[0] - .02, T[0] + .04), css(rgb([59, 58, 64], [77, 107, 254], pk > 0 ? .85 : 0)));
    [...el.querySelectorAll('.row')].forEach((e, i) => { const d = Math.exp(-(((LIST[i] - LTOP - 48 - y) / 62) ** 2)) * sm(t, T[0] - .02, T[0] + .04), s = e.style, u = V.reduce((a, v, j) => a + (v === i ? hit(t - T[j], .04) : 0), 0), j = r.indexOf(e), k = spring(t - p - .02 - j * .016, 3.4, .72); // the row slides in and answers the pointer in one move
      s.transform = `translate3d(${13 * d}px,${44 * (1 - k) - 3.5 * u}px,${18 * d}px) scale(${1 + .035 * d})`; if (pk > 0 && i) s.opacity = mix(1, .3, sm(pk, 0, .08)); if (i === 1) $('ckList').style.transform = `translateX(${-34 * d}px)`; }); /* the check mark stays inside the panel */ const tg = el.querySelector('.row .tag').style, kp = clamp(pk / .04); tg.background = css(rgb([45, 57, 87], [138, 160, 255], kp)); tg.color = css(rgb([133, 165, 240], [255, 255, 255], kp)); }
  { const p = b(E.click_row2) + .02, q = b(E.click_max) + .12, el = $('pLevel'); pops.push(popup(el, t, p, q, 1, { dx: 110, out: .13 })); cascade(rows('pLevel'), t, p); const y = follow(t, [[0, ROW[1] - 880], [b(E.maxhover) - .02, ROW[2] - 880, 62]]), pk = t - b(E.click_max); hl(HL('pLevel'), y, sm(t, b(E.high) - .03, b(E.high) + .03), css(rgb([59, 58, 64], [77, 107, 254], pk > 0 ? .9 : 0))); $('ckHigh').style.opacity = pk > 0 ? 0 : 1; $('ckMax').style.opacity = clamp(pk / .04); $('ckMax').style.transform = `scale(${spring(pk, 3.6, .4)})`; }
  { const p = b(E.click_row3) + .02, q = b(E.team_close), el = $('pTeam'), k = spring(t - b(E.toggle) - .015, 3.7, .5), on = clamp(k); pops.push(popup(el, t, p, q, 1, { dx: 110 })); cascade([...el.querySelectorAll('.row,#teamtx')], t, p); hl(HL('pTeam'), 0, sm(t, b(E.toggle) - .13, b(E.toggle) - .07)); const tr = $('track').style, kn = $('knob').style; tr.background = css(rgb([76, 75, 80], [248, 250, 251], on)); kn.background = css(rgb([170, 169, 174], [15, 16, 21], on)); kn.left = 7 + 43 * k + 'px'; kn.width = 42 + 16 * hit(t - b(E.toggle), .05) + 'px'; $('track').style.transform = `scale(${1 + .12 * hit(t - b(E.toggle) - .03, .06)})`; }
  { const p = b(E.click_mode) + .02, q = b(E.click_create) + .1, el = $('pMode'), M = E.mode_ticks.map(b), pk = t - b(E.click_create); pops.push(popup(el, t, p, q, -1, { out: .17 })); cascade(rows('pMode'), t, p, .03, -40); const y = follow(t, [[0, 9], ...M.slice(1).map((x, i) => [x - .02, 9 + 177 * (i + 1), 52])]); hl(HL('pMode'), y, sm(t, M[0] - .03, M[0] + .03), css(rgb([59, 58, 64], [77, 107, 254], pk > 0 ? .85 : 0)));
    [...el.querySelectorAll('.item')].forEach((e, i) => { const d = Math.exp(-(((9 + 177 * i - y) / 118) ** 2)) * sm(t, M[0] - .03, M[0] + .03); if (t > p + .35) { e.style.transform = `translate3d(${12 * d}px,0,${30 * d}px)`; e.style.opacity = pk > 0 && i < 4 ? mix(1, .25, sm(pk, 0, .08)) : 1; } e.querySelector('.d').style.color = css(rgb([139, 139, 146], pk > 0 ? [222, 230, 255] : [178, 178, 186], d)); }); $('ckMode').style.opacity = pk > 0 ? 0 : 1; }
  /* the plane behind an open popover steps back a little */
  const dim = DIM = Math.min(1, pops.reduce((a, v) => Math.max(a, v), 0)), f = dim > .01 ? `brightness(${1 - .34 * dim}) blur(${(1.5 * dim).toFixed(2)}px)` : 'none'; for (const id of ['title', 'pill', 'chip1']) $(id).style.filter = f; $('chip2').style.filter = mo ? 'none' : f; $('ph').style.filter = f; $('perm').style.filter = f;
  /* text entry */
  const n = typedCount(t), pressSend = hit(t - b(E.send) + .02, .06), has = n > 0; $('ph').style.opacity = has ? 0 : sm(t, o0 + .2, o0 + .36);
  C.chars.forEach((e, i) => { const u = t - C.tt[i], k = spring(u, 4.4, .5); if (u <= 0) { e.style.opacity = 0; return; } e.style.opacity = clamp(u / .035) * (send > .05 ? 0 : 1); e.style.transform = `translate3d(0,${-20 * (1 - k)}px,0) scale(${mix(1.55, 1, k)})`; e.style.color = css(rgb([255, 255, 255], [150, 178, 255], dec(u - .02, .13))); });
  const cx = follow(t, C.ck.x), cy = follow(t, C.ck.y), blink = has ? (t - C.lastKey > .32 ? (Math.floor((t - C.lastKey) / .27) % 2 ? 0 : 1) : 1) : (Math.floor((t - o0) / .42) % 2 ? .15 : 1); $('caret').style.left = 46 + cx + 'px'; $('caret').style.top = 39 + cy + 'px'; $('caret').style.opacity = blink * (send > 0 ? 0 : 1) * ki;
  const act = sm(t, C.tt[0], C.tt[0] + .16), sb = $('send').style; sb.background = css(rgb(rgb([65, 102, 144], [201, 40, 66], Math.max(act, .85 * (max > 0 ? dec(max, .6) : 0))), [255, 255, 255], .25 * pressSend)); sb.boxShadow = `0 0 ${46 * act}px ${css(BLUE, .55 * act)}`; sb.transform = `scale(${1 + .1 * hit(t - C.tt[0], .08) - .17 * hit(t - b(E.send), .05) + (act ? .035 * Math.sin((t - C.tt[0]) * 9) : 0)})`; $('arrow').firstElementChild.style.stroke = css(rgb([131, 127, 138], [255, 255, 255], act)); $('arrow').style.transform = `translateY(${-60 * ei(send, 0, .14, 2)}px)`; $('arrow').style.opacity = 1 - clamp(send / .13);
  /* pointer */
  const q = cursorAt(t), v = cursorAt(t - .02); let dn = 0; for (const [ti] of CLICKS) dn += hit(t - ti + .035, .05); const hide = sm(t, b(E.click_create) + .06, b(E.click_create) + .22) * (1 - sm(t, b(E.send) - .62, b(E.send) - .5)) + leave; tf($('cursor'), `translate3d(${q.x - 20}px,${q.y - 4}px,${mix(150, 108, clamp(dn))}px) rotate(${clamp((q.x - v.x) * .22, -13, 13)}deg) scale(${1 - .17 * clamp(dn)})`, sm(t, b(1.5), b(1.75)) * (1 - clamp(hide)));
}
function typedCount(t) { let n = 0; for (const [s, k] of E.typing) if (t >= b(E.type0 + s * E.slot)) n = k; return n; }
function chat(t, c) {
  const el = $('chat'), s0 = b(E.send) + .03; if (t < s0) { el.style.display = 'none'; return; } el.style.display = '';
  const k = 1 - Math.pow(1 - clamp((t - s0) / .52), 3.4), c0 = camera(b(E.send)), p = proj(c0, 106, 968, 0), sc = p[2] * 47 / 43, fx = 1080 - 62 - 40 - C.bub[0], fy = 156, x = mix(p[0], fx, k), y = mix(p[1], fy, k) + 6 * hit(t - s0 - .4, .08), s = mix(sc, 1, k), fade = 1 - sm(t, HIT + .34, HIT + .72);
  tf($('bubble'), `translate(${x}px,${y}px) scale(${s}) rotate(${-2.2 * Math.sin(Math.PI * k)}deg)`, fade); $('bubbg').style.opacity = sm(t, s0, s0 + .16);
  const r0 = b(E.reply[0]); tf($('who'), `translate(${-14 * (1 - eo(t, r0 - .06, r0 + .14))}px,0)`, sm(t, r0 - .06, r0 + .08) * fade);
  [...$('ans').children].forEach((e, i) => { const u = t - b(E.reply[i]), kk = spring(u, 3.6, .52); tf(e, `translate(0,${30 * (1 - kk)}px) scale(${mix(.7, 1, kk)})`, clamp(u / .05) * fade); e.style.color = css(rgb([248, 251, 255], [255, 211, 135], dec(u - .03, .16))); });
}

/* Snowlight. All ornaments are deterministic paths, composited at 2x. */
const honey=[255,184,83], vanilla=[255,231,180], nival=[210,238,255];
function dot(ctx,x,y,r,col){
 if(r<=0)return;
 ctx.beginPath();ctx.arc(x,y,r,0,TAU);ctx.fillStyle=col;ctx.fill();
}
function line(ctx,ax,ay,bx,by,w,col){
 ctx.lineWidth=w;ctx.strokeStyle=col;ctx.beginPath();ctx.moveTo(ax,ay);ctx.lineTo(bx,by);ctx.stroke();
}
function faceted(c,x,y,sz,alpha,ang=0,col=vanilla){
 if(alpha<.005||sz<.1)return;
 c.save();c.translate(x,y);c.rotate(ang);c.globalAlpha*=clamp(alpha);
 c.beginPath();
 for(let j=0;j<8;j++){
  const a=j*Math.PI/4,r=sz*(j%2?.18:j%4?.79:1);
  c.lineTo(Math.cos(a)*r,Math.sin(a)*r);
 }
 c.closePath();c.fillStyle=css(col);c.fill();c.restore();
}
function crystal(c,x,y,sz,al,rot=0,w=1.55,col=nival){
 c.save();c.translate(x,y);c.rotate(rot);c.lineCap='round';c.globalAlpha*=clamp(al);c.lineWidth=w;c.strokeStyle=css(col);c.beginPath();
 for(let i=0;i<6;i++){
  c.moveTo(0,0);c.lineTo(0,-sz);
  for(let j of [-1,1]){
    c.moveTo(0,-.55*sz);c.lineTo(j*.211*sz,-.745*sz);
    c.moveTo(0,-.22*sz);c.lineTo(j*.187*sz,-.112*sz);
  }
  c.rotate(Math.PI/3);
 }
 c.stroke();c.restore();
}
function star(cx,x,y,sz,angle,k,lit=true){
 if(k<.002)return;
 cx.save();cx.translate(x,y);cx.rotate(angle);cx.globalAlpha*=clamp(k);
 if(lit)glowAt(cx,0,0,sz*3.7,honey,.49);
 const j=cx.createLinearGradient(0,-sz,0,sz);j.addColorStop(0,'#fff7d0');j.addColorStop(.49,'#ffda79');j.addColorStop(.5,'#ea953c');j.addColorStop(1,'#ffcc6a');
 cx.strokeStyle='#fff2ac';cx.lineWidth=Math.max(.5,sz*.061);
 cx.beginPath();for(let n=0;n<10;n++){let a=n*Math.PI/5-Math.PI*.5,r=n%2?sz*.451:sz;cx.lineTo(r*Math.cos(a),r*Math.sin(a))}cx.closePath();cx.fillStyle=j;cx.fill();cx.stroke();
 cx.restore();
}
function velvet(ctx,q){
 const ph=q.ph||0, hero=q.main;
 const g=q.wag*(Math.sin(ph-.57)*.059+Math.sin(ph+.6)*.24);
 ctx.save();ctx.translate(-6.26+g*.5,-4.76+.87*g);ctx.rotate(-.243+.048*Math.sin(ph-.53)*q.wag);
 ctx.scale(1.04,1.04);
 const w=.37*Math.sin(ph-.66)*q.wag,d=.62*Math.cos(ph-.54)*q.wag;
 const hue=ctx.createLinearGradient(-4,-2.9,4,.8);
 hue.addColorStop(0,'#9f132e');hue.addColorStop(.19,'#ea2544');hue.addColorStop(.5,'#f54450');hue.addColorStop(.75,'#d51d36');hue.addColorStop(1,'#9f1829');
 ctx.beginPath();ctx.moveTo(-3.79,.1);ctx.bezierCurveTo(-3.09,-4.41,-.54,-6.32,2.02,-6.071);
 ctx.bezierCurveTo(4.21,-5.92,5.68+w,-4.5,6.2+w,-2.45+d);
 ctx.quadraticCurveTo(4.77,-2.71,3.56,-3.51);ctx.bezierCurveTo(3.08,-2.19,3.62,-1.29,3.8,.49);
 ctx.closePath();ctx.fillStyle=hue;ctx.fill();
 ctx.save();ctx.clip();
 ctx.beginPath();ctx.moveTo(3.52,-3.49);ctx.quadraticCurveTo(4,-4.62,4.23,-4.81);ctx.quadraticCurveTo(3.99,-3.64,5.4,-2.71);ctx.fillStyle='rgba(100,9,31,.28)';ctx.fill();
 for(let j=0;j<14;j++){
  const x=-3.43+j*.531;ctx.beginPath();ctx.moveTo(x,.15);ctx.quadraticCurveTo(x-.3,-3.91,1.8+x*.41,-6.08);
  ctx.strokeStyle='rgba(255,189,168,.124)';ctx.lineWidth=.071;ctx.stroke();
 }
 ctx.restore();
 if(hero&&q.size>129)crystal(ctx,-.8,-3.17,.904,.84,.241,.087,[255,238,195]);
 const plume=ctx.createLinearGradient(0,-1.33,0,1.36);plume.addColorStop(0,'#fffef6');plume.addColorStop(.45,'#fff9de');plume.addColorStop(1,'#c6def7');
 ctx.beginPath();ctx.moveTo(-4.14,-.57);ctx.bezierCurveTo(-4.2,-1.48,-.58,-1.7,2.53,-.96);
 ctx.bezierCurveTo(4.41,-.54,4.58,.76,3.87,1.39);ctx.bezierCurveTo(2.8,1.75,.14,.35,-3.29,1.12);ctx.quadraticCurveTo(-4.15,1.25,-4.14,-.57);
 ctx.fillStyle='rgba(24,34,70,.28)';ctx.save();ctx.translate(.05,.23);ctx.fill();ctx.restore();ctx.fillStyle=plume;ctx.fill();
 let rd=seeded(8248);
 if(hero&&q.size>109)for(let j=0;j<92;j++){
   let x=-3.91+rd()*7.87;
   dot(ctx,x,-1.27+.048*(x+1.05)**2+.23*(rd()-.5),.083+rd()*.133,'rgba(255,253,236,.74)');
 }
 const px=6.03+w,py=-2.18+d;
 const pom=ctx.createRadialGradient(px-.39,py-.69,.11,px,py,1.38);pom.addColorStop(0,'#fffeef');pom.addColorStop(.66,'#ffefd2');pom.addColorStop(1,'#bbcfe6');
 dot(ctx,px,py,1.27,pom);
 for(let j=0;j<27;j++){let a=j*TAU/27;dot(ctx,px+1.1*Math.cos(a),py+1.11*Math.sin(a),.13+rd()*.18,pom)}
 ctx.restore();
}
const flurry=(()=>{ const rnd=seeded(112931);return Array.from({length:590},(_,i)=>({u:rnd(),v:rnd(),z:Math.pow(rnd(),2.3),p:rnd()*TAU,spin:rnd()-.5,f:rnd(),s:rnd(),kind:i%23}));})();
function winterSky(g,t,cam,deep){
 const pre=1-sm(t,b(E.send),b(E.draw0)+.3);
 const peak=hit(t-b(E.max)+.041,.16);
 const bg=g.createLinearGradient(0,0,0,1920);
 bg.addColorStop(0,css(rgb([4,13,32],[3,11,24],deep)));bg.addColorStop(.52,css(rgb([14,35,67],[7,23,51],deep)));bg.addColorStop(1,css(rgb([3,12,30],[3,14,34],deep)));
 g.fillStyle=bg;g.fillRect(0,0,1080,1920);
 const v=Math.sin(.9*t);
 glowAt(g,280+70*v,980+132*v,970,[16,82,145],.13);
 glowAt(g,958,540-110*v,545,[67,129,145],.106+.11*peak);
 glowAt(g,116,1810,670,[40,103,178],.19);
 glowAt(g,120,7,536,[220,134,61],.13*pre);
 glowAt(g,1050,0,520,[237,144,61],.14*pre);
 for(let layer=0;layer<3;layer++){
  const rand=seeded(555+layer);
  const h=1430+208*layer;
  for(let j=0;j<37;j++){
   const x=rand()*1290-110 + (layer+1)*16*v, y=h+rand()*202+Math.sin(.005*x)*94, z=layer*1.66+1.19;
   const r=z*(.53+2.7*rand()),a=(.074+.1*rand())*pre*(.8+.2*Math.sin(1.7*t+j));
   const co=rand()<.59?[255,180,89]:[194,222,255];dot(g,x,y,r,css(co,a));glowAt(g,x,y,r*4,co,a*.56);
  }
 }
}
function falling(g,t,front){
 g.save();g.globalCompositeOperation='lighter';
 for(const s of flurry){
  const {u,v,z,p,spin,f,s:sz,kind}=s;
  if((z>.84)!==front)continue;
  const d=.14+.91*z, y=(v*2050+(46+162*d)*t+13*Math.sin(1.82*t+p))%2050-66;
  const x=(u*1270+1300+t*(13+d*44)+d*57*Math.cos(t*1.22+v*6.4)+23*Math.sin(p+1.37*t))%1270-98;
  const a=(.088+.47*sz)*(.78+.21*Math.cos(t*1.44+p))*(front?.54:1);
  const size=(.79+sz*1.44)*(.64+z*1.81);
  if(kind==0&&s.z>.15){
   crystal(g,x,y,7.8+8.1*d,a*.91,t*spin+p,.71+1.13*z);
  }else if(front&&f<.27){
    let r=size*(2.4+f*3);
    dot(g,x,y,r,css(nival,a*.31));glowAt(g,x,y,r*1.74,nival,a*.43);
  }else{
    dot(g,x,y,size,css(nival,a*.86));
    if(z>.32)glowAt(g,x,y,size*3.28,ICE,a*.44);
  }
 }
 g.restore();
}
/* Partly visible branches, hand-silvered glass and copper filament. */
function bauble(c,x,y,r,time,colour,lat){
 c.save();c.translate(x,y);c.rotate(.052*Math.sin(time*1.61+lat));
 c.lineCap='round';line(c,0,-r*.93,0,-r-10,4,'#9c6433');
 c.fillStyle='#efbb6c';c.fillRect(-r*.212,-r*1.11,r*.424,r*.18);
 const g=c.createRadialGradient(-.34*r,-.5*r,0,0,0,1.06*r);
 for(let j=0;j<colour.length;j++)g.addColorStop(j/(colour.length-1),colour[j]);
 dot(c,0,0,r,g);c.strokeStyle='rgba(255,219,156,.56)';c.lineWidth=1.24;c.stroke();
 c.save();c.scale(1,.99);c.strokeStyle='rgba(255,227,164,.39)';c.lineWidth=r*.035;c.beginPath();c.arc(0,0,r*.864,.19,2.37);c.stroke();
 c.strokeStyle='rgba(255,241,223,.73)';c.lineWidth=r*.10;c.beginPath();c.arc(0,0,r*.756,3.8,4.28);c.stroke();c.restore();
 crystal(c,2,3,r*.531,.68,-.17+Math.sin(time*.67+lat)*.18,r*.042,[255,229,184]);
 c.restore();
}
function festive(g,t,c){
 const exit=1-sm(t,b(E.send)-.015,b(E.reply[1])-.08);
 if(exit<.001)return;
 const pan=(proj(c,540,680,-245)[0]-540)*.096;
 const slide=sm(t,0,.68);
 g.save();g.globalAlpha=exit;g.translate(pan,-123*(1-slide)-408*(1-exit)-5*Math.cos(t*1.14));
 g.lineCap='round';
 const u=hit(t-b(E.max),.14),q=hit(t-b(E.toggle),.13),v=hit(t-b(E.click_create),.16);
 for(let side=0;side<2;side++){
  g.save();if(side){g.translate(1080,0);g.scale(-1,1)}
  const offset=side?25:0;
  let d=seeded(259+side);
  for(let k=0;k<7;k++){
   const count=24,x0=-66,y0=-77+k*16,x1=83+270*d(),y1=-68+234*d();
   const branch=new Path2D();branch.moveTo(x0,y0);
   for(let j=0;j<count;j++){
    const l=j/(count-1),xx=mix(x0,x1,l),yy=mix(y0,y1,l)-24*Math.sin(Math.PI*l)+l*3*Math.sin(t*.7+k);
    branch.lineTo(xx,yy);
    for(let ij of [-1,1]){
     const len=26+22*d()-14*l,theta=Math.atan2(y1-y0,x1-x0)+ij*(.82+d()*.61);
     const co=rgb([14,35,35],[61,105,94],d());
     line(g,xx,yy,xx+len*Math.cos(theta),yy+len*Math.sin(theta),1.5+2*d(),css(co,.83));
     if(d()>.78)line(g,xx,yy,xx+len*.98*Math.cos(theta),yy+len*.98*Math.sin(theta),1.8,css([183,210,205],.58))
    }
   }
   g.lineWidth=2.8;g.strokeStyle='rgba(43,67,56,.92)';g.stroke(branch);
  }
  const arc=x=>46+129*Math.sin(Math.PI*(x+170)/716)-.165*x+offset;
  g.beginPath();for(let x=-125;x<620;x+=7)g.lineTo(x,arc(x));g.strokeStyle='#855b33';g.lineWidth=1.82;g.stroke();
  const step=57;
  for(let i=-1;i<10;i++){
   let ax=i*step+15,ay=arc(ax);
   const bounce=.057*Math.sin(2.15*t+i*.24)+.116*u;
   g.save();g.translate(ax,ay);g.rotate(bounce);
   line(g,0,0,0,12,5,'#cf9655');
   const light=(.715+.15*Math.sin(i+2.6*t)+.24*u+.27*v+.18*q)*sm(t-i*.014,.0,.37);
   g.globalCompositeOperation='lighter';glowAt(g,0,18,43,honey,light*.46);glowAt(g,0,18,15,[255,180,83],light*.82);
   dot(g,0,18,4.95,css(vanilla,light));dot(g,0,18,2.78,css([255,254,226],light));
   if(i%3==side)faceted(g,0,18,16+11*v,.38*light,0);
   g.restore();
  }
  const crimson=['#ffa689','#e64548','#b5142a','#72162d','#340e23'];
  const copper=['#fff5d2','#f1c484','#d68e42','#7d461f','#492b26'];
  for(let j=0;j<3;j++){
   const xx=[104,264,392][j]+side*14,yy=arc(xx)+6,r=[30,19,16][j];
   const h=[117,70,92][j]+(side&&j!==1?-32:8);
   const swing=.068*Math.sin(2*t+j*.37+side*3.3)+.095*hit(t-b(E.land),.19)*Math.sin(t*9);
   g.save();g.translate(xx,yy);g.rotate(swing);line(g,0,0,0,h-r,1.6,'#be8b4d');
   if(j===1)star(g,0,h,r,.11*Math.sin(t*2.49),.94);
   else bauble(g,0,h,r,t,j?copper:crimson,j+side);
   g.restore();
  }
  g.restore();
 }
 g.restore();
}
function treesOfLight(c,t,film){
 const on = b(E.draw0)+.27;
 if(t<on)return;
 const [s,ox,oy,m]=campusView(t,film,'sign');
 c.save();c.translate(ox,oy);c.scale(s,s);c.transform(...m);
 const a=sm(t,on,on+.63);
 c.globalAlpha=a;
 for(let i=0;i<2;i++){
  const x=i?946:158,top=i?992:822,h=i?330:500,w=i?86:153;
  const k=clamp((t-on-.13*i)/1.048);
  if(k<=0)continue;
  c.save();c.translate(x,top);
  const pen=seeded(i+7392);const pulse=hit(t-b(E.pulse[2]),.14);
  for(let j=0;j<=11;j++){
    const u=(11-j)/12,level=sm(k,1-u-.21,1-u+.025);
    if(level<.006)continue;
    const y=h*(u*.937+.04),sz=w*(u*.85+.121);
    c.globalAlpha=a*level;
    c.beginPath();c.moveTo(0,y-h*.139);
    for(let z=-1;z<=1.001;z+=.045){
      let yb=y+h*.052*(1-z*z)+h*.071*(1-Math.pow(Math.abs(z),.4))+(pen()-.52)*9;
      c.lineTo(z*sz,yb);
    }
    c.lineTo(0,y-h*.138);c.fillStyle='rgba(5,26,40,.82)';c.fill();
    c.strokeStyle='rgba(119,186,193,.39)';c.lineWidth=1.72;c.stroke();
    for(let q=0;q<15;q++){
     let ang=q*Math.PI*.147,dy=pen()*h*.067;
     const p=Math.sin(ang)*sz,yy=y+h*.05*(1-(p/sz)**2)+dy;
     dot(c,p,yy,1+pen()*1.29,'rgba(214,236,255,.54)');
    }
  }
  c.globalAlpha=a;
  const trace=steps=>{
   const u=1-steps,sz=w*(.063+.885*u),ang=u*(i?5.6:7.7)*TAU;
   return [Math.cos(ang)*sz,h*(.04+.898*u)+Math.sin(ang)*16,Math.sin(ang)];
  };
  const len=i?103:158;
  let P=trace(0);c.globalCompositeOperation='lighter';
  for(let n=1;n<len;n++){
   const a0=trace(n/len),l=sm(k,n/len-.046,n/len);
   if(l<.001)break;
   const [u,v,j]=a0;const f=.46+.54*sm(j,-.64,.19);
   line(c,P[0],P[1],u,v,1.26,css(honey,.45*f*l));P=a0;
   const brightness=f*l*(.8+.19*Math.cos(n*.786+t*2.76)+.18*pulse);
   const col=n%10===7?[255,85,70]:honey;
   glowAt(c,u,v,20,col,brightness*.61);
   dot(c,u,v,3.02,css(vanilla,brightness));
  }
  const st=sm(k,.851,.991);
  star(c,0,0,(i?17:27)*(1+pulse*.27),.043*Math.sin(t*6),st);
  faceted(c,0,1,46*st,st*(.49+.5*pulse),Math.PI*.5);
  c.restore();
 }
 c.save();
 c.globalCompositeOperation='source-over';
 for(const L of GROUPS.sign){
  if(L.k!=='sign')continue;
  c.fillStyle=css([6,18,37],.92*sm(t,L.t-.055,L.t+.061));c.fill(L.path);
 }
 c.beginPath();C.signHeart.forEach(([x,y])=>c.lineTo(x,y));c.closePath();
 c.fillStyle=css([8,18,37],.94*sm(t,b(E.reply[1]),b(E.reply[3])));c.fill();
 c.restore();
 const h=b(E.reply[1]);
 if(t>h){
  c.save();c.globalCompositeOperation='lighter';const c0=sm(t,h,h+.79);
  for(let j=0;j<36;j++){
   const x=479+10.05*j,y=631+(x<639?.282*(639-x):.064*(x-639)),l=sm(c0,j/36-.095,j/36);
   dot(c,x,y,2.4,css(vanilla,.74*l));glowAt(c,x,y,12,honey,.58*l);
  }
  faceted(c,690,500,16+10*hit(t-b(E.heart),.12),c0,0);c.restore();
 }
 c.restore();
}

/* ---------- one frame ---------- */
function render(t, n) {
  if (n === undefined) n = Math.floor(t * FPS + 1e-6); const c = camera(t), film = Math.floor((n - START) / 2); dom(t, c); chat(t, c);
  const g = back; g.setTransform(SS, 0, 0, SS, 0, 0); g.globalCompositeOperation = 'source-over'; g.globalAlpha = 1;
  const deep = sm(t, b(E.send), b(E.draw0) + .4), hz = proj(c, 540, SEA, -4200)[1];
  winterSky(g,t,c,deep);falling(g,t,false);festive(g,t,c);
  const first = 1 - sm(t, b(.6), b(1.9)), max = t - b(E.max), mGlow = max > 0 ? dec(max, .7) : .4 * ei(t, b(E.click_max), b(E.max), 2);
  // light on the horizon, brightest when the whale breaks the surface
  { const y = clamp(hz, 200, 1700), a = (.13 + .2 * first + .26 * mGlow) * (1 - deep) + .12 * deep, G = g.createRadialGradient(540, 0, 0, 540, 0, 900); G.addColorStop(0, css([62, 88, 210], a)); G.addColorStop(.5, css([50, 70, 170], a * .3)); G.addColorStop(1, css([40, 56, 140], 0)); g.save(); g.translate(0, deep > .5 ? 1150 : y); g.scale(1, .5); g.fillStyle = G; g.fillRect(-400, -1000, 1900, 2000); g.restore(); }
  const cr = t - b(E.click_create) - .04, wire = cr > 0 && t < b(E.draw0) + .2 ? { x: 560, z: -100, r: cr * 2600, a: .95 * (.3 + .7 * dec(cr - .15, .8)) * (1 - sm(t, b(E.send), b(E.draw0) + .1)) } : null;
  sea(g, t, c, (.78 + .22 * first) * (1 - sm(t, b(E.send) + .1, b(E.draw0) + .28)), wire);
  campus(g, t, film);
  for (let i = 0; i < 4; i++) { const w = painter(i, t, c); if (w && t < b(E.send) + .04) whale(g, w); }
  trails(g, t, c); if (t >= b(E.send) + .04) for (let i = 0; i < 4; i++) { const w = painter(i, t, c); if (w) whale(g, w); }
  const hw = hero(t, c), dock = t > b(E.land) + .16 && t < b(E.send) + .1;
  if (dock) { hw.a *= 1 - sm(t, b(E.click_create), b(E.click_create) + .25); hw.col = hw.col.map(v => v * (1 - .34 * DIM)); if (DIM > .02) g.filter = `blur(${(1.5 * DIM * c.s * SS).toFixed(2)}px)`; whale(g, hw); g.filter = 'none'; }
  drops(g, t, c, true);
  const f = front; f.setTransform(1, 0, 0, 1, 0, 0); f.globalAlpha = 1; f.globalCompositeOperation = 'source-over'; f.clearRect(0, 0, W * SS, H * SS); f.setTransform(SS, 0, 0, SS, 0, 0);
  if (!dock) { if (t > b(E.land) + .2) hw.a *= sm(t, b(E.send) + .1, b(E.send) + .16); whale(f, hw); } drops(f, t, c, false);
  falling(f,t,true);energy(f, t, c); rings(f, t, c);
  comet(f, c, u => { const k = u, x = mix(470, 640, k) + 290 * Math.sin(Math.PI * k), y = mix(LIST[0], 1188, k * k * (1.6 - .6 * k)); return [x, y]; }, t, b(E.pick) + .035, b(E.lock) + .005, 15);
  { const u = t - b(E.lock); if (u > 0 && u < .6) { const p = proj(c, 650, 1188, 0); glowAt(f, p[0], p[1], 380 * c.s, BLUE, .5 * dec(u, .13)); } }
  { const u = t - b(E.toggle); if (u > 0 && u < .6) { const p = proj(c, 812, 903, 92); glowAt(f, p[0], p[1], 300 * c.s, SKY, .42 * dec(u, .12)); } }
  { const u = t - b(E.click_create); if (u > 0 && u < .8) { const p = proj(c, 540, 868, 0); glowAt(f, p[0], p[1], 520 * c.s, BLUE, .5 * dec(u - .05, .2)); } }
  // Max grows out of its row and washes over the lens
  { const u = t - b(E.click_max); if (u > .02 && u < .62) { const k = eo(u, .02, .62, 2.6), p = proj(c, mix(330, 540, k), mix(ROW[2], 1000, k), 120), s = mix(40, 420, k) * c.s; f.save(); f.globalCompositeOperation = 'lighter'; f.font = `600 ${s}px "Segoe UI"`; f.textAlign = 'center'; f.textBaseline = 'middle'; const a = .8 * (1 - k) ** 1.05; f.filter = `blur(${(1 + 22 * k * k) * SS}px)`; f.fillStyle = css(rgb(SKY, BLUE, k), a * .8); f.fillText('Max', p[0], p[1]); f.restore(); } }
  // send: the arrow leaves upwards
  comet(f, camera(b(E.send)), u => [959 - 70 * u * u, 1189 - 1050 * u * u], t, b(E.send) + .02, b(E.send) + .3, 13, 40);
  heartDraw(f, t);
  if (t > HIT) { const u = t - HIT, p = [317, 1217]; f.save(); f.globalCompositeOperation = 'lighter'; for (const dl of [0, .06, .13]) { const v = u - dl; if (v > 0 && v < .75) { const k = eo(v, 0, .75, 2.2); f.beginPath(); f.ellipse(p[0], 1300, 1250 * k, 190 * k, 0, 0, TAU); f.strokeStyle = css([255, 150, 170], .5 * (1 - k) ** 1.5); f.lineWidth = 9 * (1 - k) + 1; f.stroke(); } } f.restore(); }
  aperture(f, t, n);
}
/* screen positions used to decide how many samples a frame needs */
function points(t) {
  const c = camera(t), o = []; if (t < b(E.send) + .5) { for (const [x, y] of [[60, 930], [1020, 930], [60, 1250], [1020, 1250], [309, 730], [760, 730]]) o.push(proj(c, x, y, 0)); if (t > b(1.4) && (t < b(E.click_create) + .2 || t > b(E.send) - .6)) { const q = cursorAt(t); o.push(proj(c, q.x, q.y, 130)); } }
  const h = hero(t, c); o.push([h.x, h.y], [h.x + h.size / 2, h.y + h.size * h.rot / 2]); for (let i = 0; i < 4; i++) { const w = painter(i, t, c); if (w && w.a > .05) o.push([w.x, w.y]); else o.push(null); }
  const q = heartState(Math.min(t, HIT)); o.push(q ? [q.x, q.y] : null); if (t > HIT) { const g = grow(t) * 76; o.push([317 + g, 1217]); } else o.push(null);
  if (t > b(E.send) + .03 && t < b(E.send) + .7) { const s0 = b(E.send) + .03, k = 1 - Math.pow(1 - clamp((t - s0) / .52), 3.4); o.push([mix(150, 380, k), mix(950, 156, k)]); } else o.push(null);
  return o;
}
function motion(t, d) { const a = points(t - d), q = points(t + d); let m = 0; a.forEach((p, i) => { const r = q[i]; if (p && r && p[0] > -300 && p[0] < W + 300 && p[1] > -300 && p[1] < H + 300) m = Math.max(m, Math.hypot(p[0] - r[0], p[1] - r[1])); }); for (const [ti, w, w2] of FAST) if (t > ti - .01 && t < ti + w) m = Math.max(m, w2); return m; }
let FAST = [];
async function init(data) {
  TL = data.timeline; E = TL.b; FPS = TL.fps; START = TL.start; b = x => TL.t0 + x * TL.beat; HIT = b(E.hit);
  back = $('back').getContext('2d'); front = $('front').getContext('2d'); WH = flatten(data.whale); LINES = data.lines.lines; C.signHeart = data.lines.heart; TRACK = data.track || null; buildHearts(data.lines.heart, data.lines.curve);
  IMPACTS.push([b(E.lock), 5], [b(E.max), 17], [b(E.toggle), 4], [b(E.click_create) + .02, 9], [b(E.send), 6]);
  CLICKS = [[b(E.click_model), 742, 1190, 20], [b(E.click_row1), 520, ROW[0], 110], [b(E.pick), PX[4], LIST[0], 125, 170], [b(E.click_row2), 575, ROW[1], 110], [b(E.click_max), 590, ROW[2], 110, 190], [b(E.click_row3), 560, ROW[2], 110], [b(E.toggle), 812, 903, 110, 150], [b(E.click_mode), 545, 868, 20], [b(E.click_create), 616, MODE[4], 110, 260], [b(E.send), 959, 1189, 20, 190]];
  const R = (x, X, z, a, o = {}) => RIPPLES.push({ t: b(x), x: X, z, a, c: o.c || 1500, w: o.w || 150, life: o.life || 1.5 });
  R(E.leap - .1, 600, 40, 190, { c: 1250, w: 240, life: 2.4 }); R(E.leap + .25, 600, 40, 80, { c: 1100, w: 170, life: 2 }); for (const [, i] of CLICKS.entries()) RIPPLES.push({ t: i[0], x: i[1], z: 60, a: 44, c: 1500, w: 130, life: 1.3 }); R(E.max, 540, 0, 170, { c: 2500, w: 330, life: 2 }); R(E.max + .16, 540, 0, 90, { c: 2300, w: 240, life: 2 });
  E.typing.forEach(([s], i) => RIPPLES.push({ t: b(E.type0 + s * E.slot), x: 160 + 46 * (i % 12), z: 120 - 60 * (i % 3), a: 40, c: 900, w: 90, life: 1.1 })); HOPS = E.typing.map(([s]) => b(E.type0 + s * E.slot));
  buildCamera(); buildCursor(); buildDOM(); await document.fonts.ready; for (const f of ['400 40px "Segoe UI"', '600 40px "Segoe UI"', '400 40px "Microsoft YaHei UI"']) await document.fonts.load(f, '探索DeepSeek'); measure();
  C.tt = []; E.typing.reduce((a, [s, k]) => { for (let i = a; i < k; i++) C.tt[i] = b(E.type0 + s * E.slot) + (i - a) * .014; return k; }, 0); C.lastKey = C.tt[C.tt.length - 1];
  C.ck = { x: [[0, 0], ...C.tt.map((x, i) => [x, C.car[i][0] + 5, 70])], y: [[0, 0], ...C.tt.map((x, i) => [x, C.car[i][1] > 50 ? 70 : 0, 60])] };
  RIM = rrect(60, 930, 960, 320, 68); buildDrops(); buildSparks(); buildLines(); GROUPS = {}; for (const g of Object.keys(DEPTH)) GROUPS[g] = LINES.filter(L => L.g === g);
  FAST = [[b(E.leap), .75, 22], [b(E.pick), .3, 34], [b(E.click_max) + .02, b(E.max) - b(E.click_max) + .1, 60], [b(E.max), .35, 30], [b(E.click_create), .3, 18], [b(E.send), .5, 34], [b(E.leap2), .45, 22], [HIT, .5, 22]];
  if (data.film) { FILM = await Promise.all(data.film.map(async u => { const i = new Image(); i.src = u; await i.decode(); return i; })); }
  return { hit: HIT, start: START / FPS, end: START / FPS + 1.25, heartX: C.heartX, chars: C.car.length };
}
Object.assign(window, { init, render, motion });
})();
