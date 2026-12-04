// Team Office — isometric canvas renderer (part 1: world + drawing)
const cv = document.getElementById('cv');
const ctx = cv.getContext('2d');
const TW = 56, TH = 28, COLS = 22, ROWS = 16;
let scale = 1, ox = 0, oy = 0;

const ZONES = {
  jira:      { x: 0,  y: 0,  w: 7, h: 6, color: '#1f6feb', label: '🔍 Jira Hunter' },
  data:      { x: 8,  y: 0,  w: 7, h: 6, color: '#2ea043', label: '📊 Data Analyst' },
  meeting:   { x: 16, y: 0,  w: 6, h: 6, color: '#d29922', label: '🤝 Meeting Room' },
  visual:    { x: 0,  y: 9,  w: 7, h: 7, color: '#a371f7', label: '🎨 Visual Designer' },
  messenger: { x: 8,  y: 9,  w: 7, h: 7, color: '#f0883e', label: '💬 Messenger' },
  lounge:    { x: 16, y: 9,  w: 6, h: 4, color: '#39c5cf', label: '☕ Lounge' },
  dapur:     { x: 16, y: 13, w: 6, h: 3, color: '#db6d28', label: '🍳 Dapur' },
  dash:      { x: 16, y: 6,  w: 6, h: 3, color: '#8b949e', label: '📈 Dashboard' },
};
// posisi kursi tiap tim (avatar duduk di sini saat working/idle)
const DESK = {
  jira:      [3.5, 3.4],
  data:      [11.5, 3.4],
  visual:    [3.5, 12.6],
  messenger: [11.5, 12.6],
};
const MEET = [[17.6, 2.2], [20.4, 2.2], [17.6, 4.2], [20.4, 4.2]];
const LOUNGE = [[17.3, 10.8], [18.4, 10.8], [19.5, 10.8], [20.6, 10.8]];
const DOOR = [23.5, 7.5];

// ---- palet ----
const PAL = {
  floor:  '#151b22', tileA: '#1d242c', tileB: '#192027',
  corridor: '#262d36', carpet: '#2a3340',
  wall: '#2f363f', wallTop: '#454e59', wallIn: '#232931',
  deskTop: '#7a6450', deskSide: '#55432f',
  chair: '#232931', chairDark: '#151a20',
  wood: '#8b642f', woodDark: '#5d401e',
  sofa: '#1b7c83', sofaDark: '#115157', cushion: '#39c5cf',
  steel: '#c9d1d9', steelDark: '#8b949e',
  counter: '#d6cfc4', counterDark: '#a8a194',
  dark: '#0d1117', mug: '#e6edf3',
  skin: '#f0c8a0',
};

function iso(x, y) {
  return [ox + (x - y) * TW / 2 * scale, oy + (x + y) * TH / 2 * scale];
}

function resize() {
  const r = cv.getBoundingClientRect(), d = devicePixelRatio || 1;
  cv.width = r.width * d; cv.height = r.height * d;
  ctx.setTransform(d, 0, 0, d, 0, 0);
  const worldW = (COLS + ROWS) * TW / 2, worldH = (COLS + ROWS) * TH / 2;
  scale = Math.min((r.width - 50) / worldW, (r.height - 110) / worldH);
  ox = r.width / 2 - (COLS - ROWS) * TW / 4 * scale;
  oy = 68 + (r.height - 80 - worldH * scale) / 2;
}
addEventListener('resize', resize);

function poly(pts, fill, stroke, lw = 1) {
  ctx.beginPath(); ctx.moveTo(...pts[0]);
  for (const p of pts.slice(1)) ctx.lineTo(...p);
  ctx.closePath();
  if (fill) { ctx.fillStyle = fill; ctx.fill(); }
  if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = lw; ctx.stroke(); }
}

function rect(x, y, w, h, fill, stroke) {
  poly([iso(x, y), iso(x + w, y), iso(x + w, y + h), iso(x, y + h)], fill, stroke);
}

// iso block (meja, sofa, kabinet); z = tinggi px
function block(x, y, w, h, z, top, side) {
  z *= scale;
  const a = iso(x, y + h), b = iso(x + w, y + h), c = iso(x + w, y);
  poly([a, b, [b[0], b[1] - z], [a[0], a[1] - z]], side);
  poly([b, c, [c[0], c[1] - z], [b[0], b[1] - z]], shade(side, -22));
  poly([iso(x, y), c, b, a].map(p => [p[0], p[1] - z]), top);
}

function shade(hex, amt) {
  const n = parseInt(hex.slice(1), 16);
  const f = v => Math.max(0, Math.min(255, v + amt));
  return '#' + [f(n >> 16), f((n >> 8) & 255), f(n & 255)].map(v => v.toString(16).padStart(2, '0')).join('');
}

// ---------------- lantai ----------------
function drawFloor(state) {
  rect(-1.5, -1.5, COLS + 3, ROWS + 3, PAL.floor);
  rect(0, 0, COLS, ROWS, PAL.tileA);
  for (let y = 0; y < ROWS; y++)
    for (let x = 0; x < COLS; x++)
      if ((x + y) & 1) rect(x, y, 1, 1, PAL.tileB);
  // koridor horizontal + vertikal
  rect(0, 6, 16, 3, PAL.corridor);
  rect(15, 6, 1, 10, PAL.corridor);
  // karpet lounge
  rect(16.4, 10.3, 5.2, 2.2, PAL.carpet);

  for (const [k, z] of Object.entries(ZONES)) {
    const team = state.teams.find(t => t.zone === k);
    const glow = team && team.status === 'working' ? '4d' : '1f';
    rect(z.x + .05, z.y + .05, z.w - .1, z.h - .1, z.color + glow);
    if (k === 'dash') continue;
    const [lx, ly] = iso(z.x + z.w - .25, z.y + .55);
    ctx.fillStyle = z.color;
    ctx.font = `700 ${Math.max(10, 13 * scale)}px system-ui`;
    ctx.textAlign = 'right';
    ctx.fillText(z.label, lx, ly);
    ctx.textAlign = 'left';
  }
}

// ---------------- dinding ----------------
function wallSeg(x1, y1, x2, y2, h) {
  const a = iso(x1, y1), b = iso(x2, y2), H = h * scale;
  poly([a, b, [b[0], b[1] - H], [a[0], a[1] - H]], PAL.wall);
  poly([[a[0], a[1] - H], [b[0], b[1] - H],
        [b[0], b[1] - H - 4 * scale], [a[0], a[1] - H - 4 * scale]], PAL.wallTop);
}
function windowOn(x1, y1, x2, y2, h) {
  const a = iso(x1, y1), b = iso(x2, y2), H = h * scale;
  poly([[a[0], a[1] - H * .3], [b[0], b[1] - H * .3],
        [b[0], b[1] - H * .82], [a[0], a[1] - H * .82]], '#58a6ff33', '#58a6ff', 1.6);
}
function drawWalls() {
  // perimeter belakang
  wallSeg(0, 0, COLS, 0, 46);
  wallSeg(0, 0, 0, ROWS, 46);
  windowOn(1.2, 0, 5.8, 0, 46);
  windowOn(9, 0, 14, 0, 46);
  windowOn(16.8, 0, 21.4, 0, 46);
  windowOn(0, 1.4, 0, 5.2, 46);
  windowOn(0, 9.8, 0, 14.2, 46);
  // sekat antar ruangan (pendek, biar isi ruangan tetap kelihatan)
  wallSeg(7, 0, 7, 6, 26);
  wallSeg(15, 0, 15, 6, 26);
  wallSeg(0, 6, 7, 6, 18);
  wallSeg(8, 6, 15, 6, 18);
  wallSeg(16, 6, 22, 6, 18);
  wallSeg(0, 9, 7, 9, 18);
  wallSeg(8, 9, 15, 9, 18);
  wallSeg(16, 9, 22, 9, 18);
  wallSeg(7, 9, 7, 16, 26);
  wallSeg(15, 9, 15, 16, 26);
  wallSeg(16, 13, 22, 13, 18);
}

// ---------------- dekorasi ----------------
function plant(x, y) {
  block(x, y, .45, .45, 9, '#9c5a1f', '#6b3c12');
  const [cx, cy] = iso(x + .22, y + .22), s = scale;
  for (const [dx, dy, r, c] of [
    [0, -16, 8, '#2ea043'], [-7, -13, 7, '#1a7f37'],
    [7, -13, 7, '#238636'], [0, -23, 6.5, '#3fb950'],
  ]) { ctx.fillStyle = c; ctx.beginPath(); ctx.arc(cx + dx * s, cy + dy * s, r * s, 0, 7); ctx.fill(); }
}

function deskSetup(k, t) {
  const [x, y] = DESK[k], c = ZONES[k].color, s = scale;
  // meja (di belakang kursi)
  block(x - 1.35, y - 2.0, 2.7, .95, 22, PAL.deskTop, PAL.deskSide);
  // kursi kantor
  block(x - .32, y - .32, .64, .64, 11, PAL.chair, PAL.chairDark);
  block(x - .32, y + .2, .64, .14, 28, PAL.chair, PAL.chairDark);  // sandaran
  // monitor
  const [mx, my] = iso(x, y - 1.5);
  const on = t?.status === 'working';
  ctx.fillStyle = PAL.chair;
  ctx.fillRect(mx - 3 * s, my - 16 * s, 6 * s, 12 * s);            // kaki
  ctx.fillStyle = PAL.dark;
  ctx.fillRect(mx - 23 * s, my - 46 * s, 46 * s, 30 * s);          // bezel
  ctx.fillStyle = on ? c : '#11161d';
  ctx.fillRect(mx - 21 * s, my - 44 * s, 42 * s, 26 * s);          // layar
  if (on) {                                                         // baris kode
    ctx.fillStyle = '#ffffff99';
    for (let i = 0; i < 4; i++)
      ctx.fillRect(mx - 18 * s, my - 40 * s + i * 5.5 * s, (12 + (i * 9) % 20) * s, 2 * s);
  }
  ctx.strokeStyle = PAL.steelDark; ctx.lineWidth = 1;
  ctx.strokeRect(mx - 23 * s, my - 46 * s, 46 * s, 30 * s);
  // keyboard + mug di meja
  const [kx, ky] = iso(x, y - 1.05);
  ctx.fillStyle = '#1c2128'; ctx.fillRect(kx - 17 * s, ky - 12 * s, 34 * s, 7 * s);
  ctx.fillStyle = PAL.mug;
  ctx.beginPath(); ctx.arc(kx + 24 * s, ky - 16 * s, 4 * s, 0, 7); ctx.fill();
}

function meetingRoom() {
  const s = scale;
  // meja oval
  const [cx, cy] = iso(19, 3.2);
  ctx.fillStyle = '#00000044';
  ctx.beginPath(); ctx.ellipse(cx, cy + 4 * s, 72 * s, 22 * s, 0, 0, 7); ctx.fill();
  ctx.fillStyle = PAL.woodDark;
  ctx.beginPath(); ctx.ellipse(cx, cy - 4 * s, 72 * s, 22 * s, 0, 0, 7); ctx.fill();
  ctx.fillStyle = PAL.wood;
  ctx.beginPath(); ctx.ellipse(cx, cy - 8 * s, 72 * s, 22 * s, 0, 0, 7); ctx.fill();
  // kursi keliling
  for (const [mx, my] of MEET) block(mx - .28, my - .28, .56, .56, 11, PAL.chair, PAL.chairDark);
  // whiteboard di dinding belakang
  const a = iso(17.3, .12), b = iso(20.9, .12), H = 30 * s;
  poly([a, b, [b[0], b[1] - H], [a[0], a[1] - H]], '#eef3f8', '#1a1f26', 2);
  ctx.fillStyle = '#1f6feb'; ctx.font = `700 ${Math.max(8, 10 * s)}px system-ui`;
  ctx.fillText('📋 SPRINT', a[0] + 9 * s, a[1] - H + 14 * s);
  ctx.fillStyle = '#2ea043'; ctx.font = `${Math.max(7, 9 * s)}px system-ui`;
  ctx.fillText('• review', a[0] + 9 * s, a[1] - H + 26 * s);
  plant(21.3, 5.2);
}

function loungeRoom() {
  // sofa L
  block(16.6, 9.35, 4.9, .75, 15, PAL.sofa, PAL.sofaDark);
  block(16.6, 9.35, 4.9, .16, 30, PAL.cushion, shade(PAL.cushion, -35));  // sandaran
  block(16.6, 10.2, .75, 2.1, 15, PAL.sofa, PAL.sofaDark);
  for (let i = 0; i < 3; i++)
    block(17.2 + i * 1.3, 9.55, .5, .3, 18, PAL.cushion, shade(PAL.cushion, -40));
  // meja kopi + cangkir
  block(18.3, 11.1, 1.7, 1.0, 11, PAL.wood, PAL.woodDark);
  const [tx, ty] = iso(19.15, 11.6), s = scale;
  for (const [dx, c] of [[-11, PAL.cushion], [9, PAL.mug]]) {
    ctx.fillStyle = c; ctx.beginPath(); ctx.arc(tx + dx * s, ty - 15 * s, 4.5 * s, 0, 7); ctx.fill();
  }
  plant(21.3, 9.3);
  plant(16.3, 12.3);
}

function dapurRoom() {
  const s = scale;
  // counter panjang
  block(16.4, 13.25, 5.4, .75, 17, PAL.counter, PAL.counterDark);
  // wastafel
  const [sx, sy] = iso(17.4, 13.5);
  ctx.fillStyle = '#6e7681'; ctx.fillRect(sx - 11 * s, sy - 22 * s, 22 * s, 10 * s);
  ctx.strokeStyle = PAL.steelDark; ctx.lineWidth = 2 * s;
  ctx.beginPath(); ctx.moveTo(sx, sy - 22 * s); ctx.lineTo(sx, sy - 32 * s);
  ctx.lineTo(sx - 5 * s, sy - 32 * s); ctx.stroke();
  // mesin kopi
  block(19.0, 13.25, .8, .75, 21, '#30363d', '#1a1f26');
  const [c1, c2] = iso(19.4, 13.6);
  ctx.fillStyle = '#58a6ff'; ctx.fillRect(c1 - 5 * s, c2 - 30 * s, 10 * s, 4 * s);
  // microwave
  block(20.0, 13.25, .8, .75, 18, '#30363d', '#1a1f26');
  const [m1, m2] = iso(20.4, 13.6);
  ctx.fillStyle = '#58a6ff66'; ctx.fillRect(m1 - 6 * s, m2 - 27 * s, 12 * s, 6 * s);
  // kulkas tinggi
  block(21.0, 13.25, .8, .75, 46, PAL.steel, PAL.steelDark);
  const [f1, f2] = iso(21.4, 13.6);
  ctx.fillStyle = PAL.steelDark;
  ctx.fillRect(f1 - 3 * s, f2 - 38 * s, 2.5 * s, 9 * s);
  ctx.fillRect(f1 - 3 * s, f2 - 24 * s, 2.5 * s, 7 * s);
  // meja makan kecil + 2 kursi
  block(17.9, 14.4, 1.5, .85, 11, PAL.wood, PAL.woodDark);
  block(17.5, 14.5, .4, .4, 9, PAL.chair, PAL.chairDark);
  block(19.5, 14.5, .4, .4, 9, PAL.chair, PAL.chairDark);
  // kopi mengepul
  const [dx, dy] = iso(18.65, 14.8);
  ctx.fillStyle = PAL.mug;
  ctx.beginPath(); ctx.arc(dx, dy - 16 * s, 4.5 * s, 0, 7); ctx.fill();
  ctx.strokeStyle = '#ffffff44'; ctx.lineWidth = 1.3 * s;
  const t = performance.now() / 400;
  ctx.beginPath(); ctx.moveTo(dx, dy - 21 * s);
  ctx.quadraticCurveTo(dx + Math.sin(t) * 4 * s, dy - 29 * s, dx, dy - 37 * s);
  ctx.stroke();
}

function dashScreen(state) {
  const s = scale;
  const a = iso(16.3, 6.35), b = iso(21.7, 6.35), H = 62 * s;
  poly([a, b, [b[0], b[1] - H], [a[0], a[1] - H]], PAL.dark, PAL.steelDark, 2);
  ctx.font = `700 ${Math.max(9, 11 * s)}px Menlo, monospace`;
  ctx.fillStyle = PAL.steelDark;
  ctx.fillText('📈 LIVE DASHBOARD', a[0] + 10 * s, a[1] - H + 17 * s);
  ctx.font = `${Math.max(8, 10 * s)}px Menlo, monospace`;
  ctx.fillStyle = '#58a6ff';
  const T = state.teams;
  ctx.fillText(`work ${T.filter(x => x.status === 'working').length} · ` +
               `wait ${T.filter(x => x.status === 'waiting').length} · ` +
               `done ${T.filter(x => x.status === 'done').length}`,
               a[0] + 10 * s, a[1] - H + 34 * s);
  ctx.fillStyle = '#3fb950';
  ctx.fillText(`total task: ${state.total_tasks}`, a[0] + 10 * s, a[1] - H + 50 * s);
}

// ---------------- kumpulan item (z-sorted di agents.js) ----------------
function drawFurniture(t) {
  const items = [];
  for (const k of Object.keys(DESK)) {
    const [x, y] = DESK[k];
    const team = state.teams.find(q => q.zone === k);
    items.push({ d: x + y - 1.2, f: () => deskSetup(k, team) });
    const z = ZONES[k];
    items.push({ d: (z.x + z.w - .7) + (z.y + z.h - .7), f: () => plant(z.x + z.w - .8, z.y + z.h - .8) });
  }
  items.push({ d: 0.5, f: () => dashScreen(state) });
  items.push({ d: 6,   f: () => meetingRoom() });
  items.push({ d: 29,  f: () => loungeRoom() });
  items.push({ d: 31,  f: () => dapurRoom() });
  return items;
}
