/* 〈格莉奇 4KB〉MV v3 動畫版合成頁。底子是 v2 的 mv.js（renderAt(t) 逐格可重現、骨架景別對拍、逼嗶故障、口白大字）。
   v3 新增：
   - H3 動畫片段（kind=h3）：兩個 <video> 輪流逐格 seek，畫進 #film 畫布；片段還沒選定的鏡用首幀插圖推鏡代替
   - 卡拉 OK 字幕：每句先出底字，再跟人聲逐字填色（lines[].k），段落配色、位置避開臉、三種進場、重點詞放大跳動
   - 強度：強拍相機抖動與放大、速度線、最後副歌光束與光環、景深（骨架背景模糊）、段落調色（橋段降飽和、最後副歌暖金）
   - 容量條 HUD：主歌快滿閃紅，副歌被粉色「支持」填滿，橋段熄滅後重新亮回，最後副歌溢出
   - 光敏安全：全畫面閃光由 flashGate 控制，每秒最多 3 次
   資料由 mv/build_v3.py 寫進 build/data3.js，設計見 mv/anime-plan.md。 */
const $ = id => document.getElementById(id);
const FPS = 30;
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const ease = u => u * u * (3 - 2 * u);
const rnd = n => { const r = Math.sin(n * 127.1 + 311.7) * 43758.5453; return r - Math.floor(r); };
const XF = { fade: 0.4, pixel: 0.5, glitch: 0.2, cut: 0 };
const imgs = {};
function load(src) { if (!src) return null; if (!imgs[src]) { const im = new Image(); im.src = src; imgs[src] = im; } return imgs[src]; }
function preload() {
  const ps = [];
  for (const s of MV.shots) if (s.img) ps.push(load(s.img).decode().catch(() => {}));
  for (const k in MV.themes) if (MV.themes[k].bg) ps.push(load(MV.themes[k].bg).decode().catch(() => {}));
  return Promise.all(ps);
}
const shotAt = t => { let i = 0; while (i + 1 < MV.shots.length && MV.shots[i + 1].t0 <= t) i++; return i; };
function beatIdx(t) {
  const B = MV.beats; let lo = 0, hi = B.length - 1;
  while (lo < hi) { const m = (lo + hi + 1) >> 1; if (B[m] <= t) lo = m; else hi = m - 1; }
  return B[lo] <= t ? lo : -1;
}
function pulse(t) { const i = beatIdx(t); if (i < 0) return [0, -1, 0]; const k = t - MV.beats[i]; return [Math.exp(-k / 0.15) * (0.4 + 0.6 * (MV.strength[i] || 0)), i, k]; }
const hot = s => s.sec === 'chorus' || s.sec === 'final';

/* ── H3 片段：兩個 video 輪流，逐格 seek ──
   片段先 fetch 成 blob URL 再給 video：python http.server 不支援 Range，Chrome 對這種來源設 currentTime 會跳回 0，
   結果每個 H3 鏡都停在第 0 格（v2～v4 預覽都中過）。seek 後對不上目標就直接丟錯，讓 render 失敗，不默默出靜態圖。 */
const vids = [$('vA'), $('vB')];
async function clipFrame(slot, src, ct) {
  const v = vids[slot];
  if (v.dataset.src !== src) {
    if (v.dataset.url) URL.revokeObjectURL(v.dataset.url);
    const r = await fetch(src);
    if (!r.ok) throw new Error(`片段讀不到：${src}（${r.status}）`);
    const url = URL.createObjectURL(await r.blob());
    v.dataset.src = src; v.dataset.url = url;
    await new Promise((ok, bad) => { v.onloadeddata = ok; v.onerror = () => bad(new Error(`片段解不開：${src}`)); v.src = url; });
  }
  const tt = clamp(ct, 0, (v.duration || 99) - 0.05);
  if (Math.abs(v.currentTime - tt) > 0.001) { await new Promise(r => { v.onseeked = r; v.currentTime = tt; }); }
  if (Math.abs(v.currentTime - tt) > 0.05) throw new Error(`片段 seek 失敗：${src} 要 ${tt.toFixed(3)} 秒，實際 ${v.currentTime.toFixed(3)}`);
  return v;
}
const film = $('film').getContext('2d');
const maskCv = document.createElement('canvas'); maskCv.width = 64; maskCv.height = 36;
function pixelMask(u, seed, inv) {
  const g = maskCv.getContext('2d'); g.clearRect(0, 0, 64, 36); g.fillStyle = '#fff';
  for (let y = 0; y < 36; y++) for (let x = 0; x < 64; x++) if ((rnd(x * 71 + y * 13 + seed) < u) !== !!inv) g.fillRect(x, y, 1, 1);
  return maskCv;
}
const tmp = document.createElement('canvas'); tmp.width = 1920; tmp.height = 1080; const tg = tmp.getContext('2d');
// 畫一個 H3 鏡到 ctx：有片段畫片段（cover 到 1920×1080），沒有就畫首幀插圖慢推
async function drawShot(ctx, s, t, slot) {
  ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = 'high';
  const p = clamp((t - s.t0) / Math.max(0.5, s.t1 - s.t0), 0, 1);
  if (s.clip) {
    const v = await clipFrame(slot, s.clip, (t - s.t0) * (s.speed || 1) + 0.05 + (s.off || 0));
    const sc = Math.max(1920 / v.videoWidth, 1080 / v.videoHeight) * 1.01;
    ctx.drawImage(v, (1920 - v.videoWidth * sc) / 2, (1080 - v.videoHeight * sc) / 2, v.videoWidth * sc, v.videoHeight * sc);
  } else {
    const im = load(s.img || MV.themes.room.bg);
    const sc = 1.04 + 0.08 * p;
    if (im && im.complete) ctx.drawImage(im, (1920 - 1920 * sc) / 2, (1080 - 1080 * sc) / 2, 1920 * sc, 1080 * sc);
  }
}

/* ── 骨架 ── */
function camAt(t) { let c = MV.cams[0]; for (const k of MV.cams) if (k.t <= t + 1e-6) c = k; return c; }
function rigSeg(t) { for (const k in MV.rigseg) { const [a, b] = MV.rigseg[k]; if (t >= a - 0.5 && t < b + 0.5) return k; } return null; }
function rig(t, rs, gl) {
  const seg = rigSeg(clamp(t, rs.t0, rs.t1 - 0.01)); if (!seg) return;
  const R = MV.rig[seg], f = clamp(Math.round(t * FPS), R.f0, R.f1 - 1);
  const src = `build/rig/${seg}/${String(f).padStart(4, '0')}.png`;
  if ($('rigimg').getAttribute('src') !== src) $('rigimg').setAttribute('src', src);
  const th = MV.themes[rs.theme] || MV.themes.room;
  if (th.bg && $('rigbg').dataset.bg !== th.bg) { $('rigbg').style.backgroundImage = `url("${th.bg}")`; $('rigbg').dataset.bg = th.bg; }
  $('rigglow').style.background = `radial-gradient(closest-side,rgba(${th.glow},.5),rgba(167,119,255,.18) 60%,rgba(0,0,0,0))`;
  const cam = camAt(t), [s0, fx0, fy0] = MV.frames[cam.f], dt = t - cam.t;
  const [pu] = pulse(t);
  const s = s0 * (1 + (rs.sec === 'final' ? 0.035 : hot(rs) ? 0.022 : 0.01) * pu);
  const fx = fx0 + cam.dir * 16 * dt + (gl ? (rnd(f) - 0.5) * 40 * gl : 0), fy = fy0;
  const im = $('rigimg');
  im.style.height = `${1080 * s}px`; im.style.left = `${fx - 600 * s}px`; im.style.top = `${fy - 330 * s}px`;
  $('rigglow').style.left = `${fx + 40 * s - 550}px`;
  // 景深：近景時背景更模糊
  $('rigbg').style.filter = `blur(${(4 + 5 * clamp(s - 1, 0, 1.3)).toFixed(1)}px) brightness(.74) saturate(1.12)`;
  $('rigbg').style.transform = `translate(${-(fx - 1100) * 0.06 + cam.dir * dt * 6}px,${-(fy - 380) * 0.04}px) scale(${1.08 + (s - 1) * 0.04})`;
  const beams = $('beams');
  if (rs.sec === 'final' || rs.theme === 'street') {
    const k = rs.sec === 'final' ? 1 : 0.55;
    beams.style.opacity = k * (0.35 + 0.65 * pu);
    [...beams.children].forEach((b, j) => {
      b.style.transform = `translateX(-50%) rotate(${(j - 1.5) * 22 + Math.sin(t * 0.9 + j * 1.7) * 18}deg)`;
      b.style.background = `linear-gradient(0deg,rgba(255,255,255,0),${['rgba(255,111,216,.6)', 'rgba(111,232,255,.6)', 'rgba(111,255,200,.55)', 'rgba(255,190,110,.55)'][j]} 45%,rgba(255,255,255,0))`;
    });
  } else beams.style.opacity = 0;
}

/* ── 光敏安全：全畫面閃光每秒最多 3 次 ── */
const flashLog = [];
function flashGate(t, want) {
  if (want <= 0.02) return 0;
  const start = t - (t % 0.001);
  const recent = flashLog.filter(x => x > t - 1 && x <= t);
  const mine = flashLog.find(x => Math.abs(x - t) < 0.3 && x <= t);
  if (mine !== undefined) return want;
  if (recent.length >= 3) return 0;
  flashLog.push(start); return want;
}

/* ── 畫面總控 ── */
async function frame(t) {
  const i = shotAt(t), s = MV.shots[i], prev = MV.shots[i - 1];
  const x = XF[s.tx] ?? 0.4, u = prev && x > 0 ? clamp((t - s.t0) / x, 0, 1) : 1;
  film.clearRect(0, 0, 1920, 1080);
  let rigOp = 0, rs = null;
  if (s.kind === 'h3') {
    await drawShot(film, s, t, i % 2);
    if (prev && u < 1 && prev.kind === 'h3' && s.tx !== 'glitch') {
      tg.clearRect(0, 0, 1920, 1080); await drawShot(tg, prev, t, (i - 1) % 2);
      if (s.tx === 'pixel') {
        tg.globalCompositeOperation = 'destination-in'; tg.imageSmoothingEnabled = false;
        tg.drawImage(pixelMask(ease(u), i * 977, true), 0, 0, 1920, 1080); tg.globalCompositeOperation = 'source-over';
        film.drawImage(tmp, 0, 0);
      } else { film.globalAlpha = 1 - ease(u); film.drawImage(tmp, 0, 0); film.globalAlpha = 1; }
    }
    if (prev && prev.kind === 'rig' && u < 1 && s.tx !== 'glitch') { rigOp = 1 - ease(u); rs = prev; }
  } else {
    rs = s; rigOp = 1;
    if (prev && prev.kind === 'h3' && u < 1 && s.tx !== 'glitch' && s.tx !== 'cut') { await drawShot(film, prev, t, (i - 1) % 2); rigOp = ease(u); }
  }
  const rigEl = $('rig'); rigEl.style.opacity = rigOp;
  rigEl.style.webkitMaskImage = rigEl.style.maskImage = '';
  if (s.kind === 'h3' && s.tx === 'pixel' && prev && prev.kind === 'rig' && u < 1) {
    rigEl.style.webkitMaskImage = rigEl.style.maskImage = `url(${pixelMask(ease(u), i * 977, true).toDataURL()})`;
    rigEl.style.webkitMaskSize = rigEl.style.maskSize = '100% 100%'; rigEl.style.opacity = 1;
  }
  // 故障：逼嗶爆閃、glitch 轉場前 0.2 秒
  let gl = 0;
  for (const b of MV.bursts) { const k = t - b; if (k >= -0.02 && k < 0.28) gl = Math.max(gl, k < 0.05 ? 1 : 1 - (k - 0.05) / 0.23); }
  if (t < 1.0) gl = Math.max(gl, t < 0.15 ? 0 : 0.8 * (1 - (t - 0.15) / 0.85));
  if (s.tx === 'glitch' && prev && t - s.t0 < 0.2) gl = Math.max(gl, 0.85 * (1 - (t - s.t0) / 0.2));
  if (rs && rigOp > 0) rig(t, rs, gl);
  glitchFx(t, gl, s.kind === 'rig');
  camera(t, s);
  grade(t);
  return s;
}

/* ── 相機：拍上放大、強拍抖動 ── */
function camera(t, s) {
  const [pu, bi, k] = pulse(t), strong = bi >= 0 && (MV.strength[bi] || 0) > 0.72;
  let z = 1, dx = 0, dy = 0;
  if (hot(s)) {
    z += (s.sec === 'final' ? 0.03 : 0.018) * pu;
    if (strong && k < 0.16) { const a = (s.sec === 'final' ? 14 : 8) * (1 - k / 0.16); dx = (rnd(bi * 3) - 0.5) * 2 * a; dy = (rnd(bi * 7) - 0.5) * 2 * a; }
  } else if (s.sec !== 'bridge') z += 0.006 * pu;
  $('cam').style.transform = `translate(${dx.toFixed(1)}px,${dy.toFixed(1)}px) scale(${z.toFixed(4)})`;
}

/* ── 段落調色：橋段降飽和只剩暖光，之後一層層回來；最後副歌暖金全開 ── */
function grade(t) {
  let sat = 1, br = 1, con = 1, warm = 0;
  if (t >= 134.77 && t < 153) {
    const down = clamp((t - 134.77) / 1.6, 0, 1), up = clamp((t - 142.07) / 7.7, 0, 1);
    sat = 1 - 0.68 * down * (1 - up); br = 1 - 0.18 * down * (1 - up);
  }
  if (t >= 153 && t < 186.31) { sat = 1.16; con = 1.05; warm = 0.08; }
  if (t >= 186.31) { const k = clamp((t - 186.31) / 4, 0, 1); sat = 1.16 - 0.16 * k; br = 1 - 0.1 * k; }
  $('stage').style.filter = (gl => gl)($('stage').dataset.glx === '1' ? 'url(#glx) ' : '') + `saturate(${sat.toFixed(3)}) brightness(${br.toFixed(3)}) contrast(${con}) sepia(${warm})`;
}

/* ── 故障特效 ── */
function glitchFx(t, g, onRig) {
  const st = $('stage'), f = Math.floor(t * FPS);
  if (g > 0.02) {
    $('glxD').setAttribute('scale', String(Math.round(70 * g)));
    $('glxN').setAttribute('seed', String(f % 50));
    $('glxR').setAttribute('dx', String(Math.round(-10 * g)));
    $('glxB').setAttribute('dx', String(Math.round(10 * g)));
    st.dataset.glx = '1';
  } else st.dataset.glx = '0';
  const sl = $('slice');
  sl.style.opacity = g > 0.02 ? Math.min(1, g * 1.4) : 0;
  [...sl.children].forEach((b, j) => {
    const q = rnd(f * (j + 3) + j); b.style.display = j < 2 + Math.round(g * 5) ? '' : 'none';
    b.style.top = `${q * 94}%`; b.style.height = `${1 + q * 7 * g}%`;
    b.style.background = j % 2 ? 'rgba(255,111,216,.45)' : 'rgba(111,232,255,.45)';
    b.style.transform = `translateX(${(q - .5) * 160 * g}px)`;
  });
  // 像素化閃：爆閃最強那一下，經過閃光閘門
  const mz = $('mosaic'), want = g > 0.9 ? 0.65 : 0;
  const op = flashGate(t, want);
  if (op > 0) {
    const cell = 22 + Math.round(26 * g), w = Math.ceil(1920 / cell), h = Math.ceil(1080 / cell);
    mz.width = w; mz.height = h; const c = mz.getContext('2d'); c.imageSmoothingEnabled = true;
    c.drawImage($('film'), 0, 0, w, h);
    if (onRig) { const bg = imgs[$('rigbg').dataset.bg]; if (bg) c.drawImage(bg, 0, 0, w, h); const im = $('rigimg');
      if (im.complete && im.naturalWidth) c.drawImage(im, parseFloat(im.style.left) / cell, parseFloat(im.style.top) / cell, im.naturalWidth * parseFloat(im.style.height) / 1080 / cell, parseFloat(im.style.height) / cell); }
    mz.style.opacity = op;
  } else mz.style.opacity = 0;
  // 最後副歌開場的白光炸開（153.0）
  const k = t - 153.0, fl = k >= 0 && k < 0.35 ? flashGate(153.0, 0.55 * (1 - k / 0.35)) : 0;
  $('flash').style.opacity = fl;
}

/* ── 字幕 ── */
const PAL = {   // 填色（兩色漸層）、光暈色
  intro: ['#6fe8ff', '#b9f6ff', '111,232,255'], verse: ['#6fffc8', '#6fe8ff', '111,255,200'], pre: ['#c9a7ff', '#a777ff', '167,119,255'],
  chorus: ['#ff6fd8', '#6fe8ff', '255,111,216'], inter: ['#6fe8ff', '#c9a7ff', '111,232,255'], bridge: ['#ffc27a', '#ff9d7a', '255,180,110'],
  final: ['#ffd27a', '#ff6fd8', '255,200,120'], outro: ['#ffc4dd', '#ffffff', '255,170,210'],
};
const KEYS = ['4KB', '四KB', '記憶體', '暫存檔', '逼——嗶', 'Bug', 'Feature'];
let lyrKey = '';
function zoneOf(t, s) {
  if (s.zone !== 'auto' && s.zone !== 'big' && s.zone !== 'none') return s.zone;
  if (s.kind === 'rig') return MV.frames[camAt(t).f][1] > 960 ? 'left' : 'right';
  return 'bottom';
}
function buildLine(l, zone) {
  const L = $('lyr'); L.innerHTML = '';
  const row = document.createElement('div'); row.className = 'ln';
  const keyIdx = new Set();
  for (const k of KEYS) { let p = l.text.indexOf(k); while (p >= 0) { for (let j = 0; j < k.length; j++) keyIdx.add(p + j); p = l.text.indexOf(k, p + 1); } }
  const pal = PAL[l.sec] || PAL.verse;
  [...l.text].forEach((ch, j) => {
    const c = document.createElement('span'); c.className = 'c' + (keyIdx.has(j) ? ' key' : ''); c.dataset.j = j;
    const b = document.createElement('i'); b.className = 'b'; b.textContent = ch === ' ' ? ' ' : ch;
    const f = document.createElement('i'); f.className = 'f'; f.textContent = b.textContent;
    const col = l.sec === 'chorus' || l.sec === 'final' ? (j < l.text.length / 2 ? pal[0] : pal[1]) : pal[j % 2];
    f.style.color = keyIdx.has(j) ? (l.sec === 'chorus' ? '#fff27a' : pal[1]) : col;
    f.style.textShadow = `0 0 18px rgba(${pal[2]},.95)`;
    b.style.textShadow = `0 0 14px rgba(18,10,36,.9)`;
    c.append(b, f); row.appendChild(c);
  });
  if (zone === 'bottom') Object.assign(row.style, { left: '0', right: '0', bottom: '84px', textAlign: 'center' });
  else if (zone === 'top') Object.assign(row.style, { left: '0', right: '0', top: '70px', textAlign: 'center' });
  else if (zone === 'left') Object.assign(row.style, { left: '110px', top: '760px' });
  else Object.assign(row.style, { right: '110px', top: '760px', textAlign: 'right' });
  if (l.text.length > 13) row.style.fontSize = '54px';
  L.appendChild(row);
}
function lyric(t, s) {
  const L = MV.lines;
  let k = -1; while (k + 1 < L.length && L[k + 1].t <= t) k++;
  const cur = k >= 0 && t < L[k].end ? L[k] : null;
  const lyr = $('lyr'), K = $('kin');
  if (!cur || t < 1.6 || t > MV.endT) { lyr.style.opacity = 0; K.style.opacity = 0; return; }
  if (cur.big) { lyr.style.opacity = 0; kinetic(t, s, cur, k); return; }
  K.style.opacity = 0; kinKey = '';
  const zone = zoneOf(t, s), key = k + zone;
  if (lyrKey !== key) { lyrKey = key; buildLine(cur, zone); }
  const fin = clamp((t - cur.t + 0.12) / 0.25, 0, 1), fout = clamp((cur.end - t) / 0.22, 0, 1);
  lyr.style.opacity = fout;
  const row = lyr.firstChild;
  // 進場：主歌滑入、導歌像素拼出、副歌故障閃入
  const ent = cur.sec === 'pre' ? 'pixel' : (cur.sec === 'chorus' || cur.sec === 'final') ? 'glitch' : 'slide';
  row.style.transform = ent === 'slide' ? `translateX(${(1 - ease(fin)) * -40}px)` : `translateY(${(1 - fout) * -12}px)`;
  for (const c of row.children) {
    const j = +c.dataset.j, t0 = cur.k[j], t1 = cur.k[j + 1] ?? Math.min(cur.end, t0 + 0.35);
    const p = clamp((t - t0) / Math.max(0.06, t1 - t0), 0, 1);
    c.lastChild.style.clipPath = `inset(-20% ${((1 - p) * 100).toFixed(1)}% -20% -5%)`;
    let o = fin, tf = '';
    if (ent === 'pixel') { const d = clamp((t - cur.t + 0.1 - rnd(j) * 0.2) / 0.22, 0, 1); o = d; tf = `translate(${((1 - d) * (rnd(j * 3) - 0.5) * 60).toFixed(1)}px,${((1 - d) * (rnd(j * 5) - 0.5) * 40).toFixed(1)}px)`; c.style.filter = d < 1 ? `blur(${(1 - d) * 4}px)` : ''; }
    if (ent === 'glitch' && fin < 1) { tf = `translateX(${((rnd(j + Math.floor(t * 30)) - 0.5) * 24 * (1 - fin)).toFixed(1)}px)`; c.style.textShadow = `-4px 0 rgba(255,60,180,${0.8 * (1 - fin)}),4px 0 rgba(60,230,255,${0.8 * (1 - fin)})`; }
    else c.style.textShadow = '';
    if (c.classList.contains('key')) { const hit = t - t0; if (hit >= 0 && hit < 0.3) tf += ` translateY(${(-14 * Math.sin(hit / 0.3 * Math.PI)).toFixed(1)}px) scale(${(1 + 0.18 * Math.sin(hit / 0.3 * Math.PI)).toFixed(3)})`; }
    c.style.opacity = o; c.style.transform = tf;
  }
}
// 口白與 Bug/Feature：大字逐字跳出（沿用 v2，改同一套字型與配色）
let kinKey = '';
function kinetic(t, s, cur, k) {
  const K = $('kin'), pal = PAL[cur.sec] || PAL.chorus;
  const cam = s.kind === 'rig' ? camAt(t) : null, faceX = cam ? MV.frames[cam.f][1] : 1300;
  const left = faceX > 960, bug = cur.text.includes('Bug');
  const key = k + (left ? 'L' : 'R');
  if (kinKey !== key) {
    kinKey = key; K.innerHTML = '';
    const rows = bug ? cur.text.split('，').map((r, i, a) => r + (i < a.length - 1 ? '，' : '')) : (cam ? wrap(cur.text, 8) : chunk(cur.text, 5));   // H3 鏡人多在畫面中央：一行最多 5 字，留在左側不壓到臉
    let n = 0;
    rows.forEach((r, ri) => {
      const row = document.createElement('div'); row.className = 'row';
      const size = bug ? 132 : 96;
      row.style.fontSize = `${size}px`; row.style.top = `${(bug ? 280 : 300) + ri * size * 1.2}px`;
      row.style[left ? 'left' : 'right'] = '90px';
      for (const ch of r) { const sp = document.createElement('span'); sp.textContent = ch === ' ' ? ' ' : ch; sp.dataset.i = n++; row.appendChild(sp); }
      K.appendChild(row);
    });
  }
  K.style.opacity = clamp((cur.end - t) / 0.25, 0, 1);
  const chars = [...cur.text];
  for (const sp of K.querySelectorAll('span')) {
    const i = +sp.dataset.i, t0 = cur.k[Math.min(i, cur.k.length - 1)], a = clamp((t - t0 + 0.05) / 0.14, 0, 1);
    const pop = a < 1 ? 1.7 - 0.7 * ease(a) : 1 + 0.06 * Math.exp(-(t - t0 - 0.14) / 0.2);
    let dx = 0;
    if (bug && i >= cur.text.indexOf('Bug') && i < cur.text.indexOf('Bug') + 3 && t < cur.k[cur.text.indexOf('Feature')]) dx = 18;   // Bug 錯一格，Feature 唱到時對齊
    sp.style.opacity = a;
    sp.style.transform = `translate(${dx}px,${(1 - a) * -30}px) scale(${pop}) rotate(${(rnd(i + k * 31) - 0.5) * 10}deg)`;
    sp.style.color = [pal[0], pal[1], '#ffffff', '#6fffc8'][(i + k) % 4];
    sp.style.textShadow = `0 0 24px rgba(${pal[2]},.95),0 7px 0 rgba(18,10,36,.85)`;
  }
}
function chunk(text, n) {
  const out = []; let s = text;
  while (s.length > n) { let c = n; const p = s.slice(0, n + 1).search(/[，、…][^，、…]*$/); if (p >= 2) c = p + 1; out.push(s.slice(0, c)); s = s.slice(c).replace(/^…+/, ''); }
  if (s) out.push(s); return out;
}
function wrap(text, n) {
  if (text.length <= n + 2) return [text];
  const m = text.search(/[，、…]/);
  if (m > 2 && m < text.length - 3) return [text.slice(0, m + 1), text.slice(m + 1).replace(/^…+/, '')];
  const h = Math.ceil(text.length / 2); return [text.slice(0, h), text.slice(h)];
}

/* ── 粒子、速度線、光環、光束（畫在 #fx） ── */
const fx = $('fx').getContext('2d');
const COLORS = ['#ff6fd8', '#6fffc8', '#6fe8ff', '#a777ff', '#ffffff'];
function particles(t, s) {
  fx.clearRect(0, 0, 1920, 1080);
  const dens = { intro: 20, verse: 22, pre: 18, chorus: 50, inter: 30, bridge: 8, final: 95, outro: 26 }[s.sec] || 24;
  for (let n = 0; n < dens; n++) {
    const life = 7 + rnd(n) * 6, born = rnd(n + 99) * life, age = ((t + born) % life), cyc = Math.floor((t + born) / life);
    const x = rnd(n * 7 + cyc) * 1920 + Math.sin(age * 1.3 + n) * 18, y = 1100 - age / life * 1200;
    const sz = 4 + Math.floor(rnd(n * 3 + cyc) * 4) * 3, near = n % 7 === 0;
    fx.globalAlpha = (near ? 0.35 : 0.55) * Math.min(1, age / 0.8) * Math.min(1, (life - age) / 1.5) * (0.6 + 0.4 * Math.sin(t * 5 + n));
    fx.fillStyle = s.sec === 'bridge' && t < 142 ? '#6fe8ff' : COLORS[(n + cyc) % COLORS.length];
    fx.shadowColor = fx.fillStyle; fx.shadowBlur = near ? 26 : 12;
    const zz = near ? 3 : 1;   // 近景粒子大又糊（景深）
    fx.fillRect(Math.round(x / 4) * 4, Math.round(y / 4) * 4, sz * zz, sz * zz);
  }
  fx.globalAlpha = 1; fx.shadowBlur = 0;
  const [pu, bi, k] = pulse(t);
  // 速度線：副歌的強拍，從中心放射
  if (hot(s) && bi >= 0 && (MV.strength[bi] || 0) > 0.72 && k < 0.22) {
    const a = (1 - k / 0.22) * (s.sec === 'final' ? 0.55 : 0.35);
    fx.save(); fx.translate(960, 500); fx.strokeStyle = '#ffffff';
    for (let n = 0; n < 46; n++) {
      const ang = rnd(bi * 13 + n) * Math.PI * 2, r0 = 380 + rnd(n + bi) * 260, len = 300 + rnd(n * 5 + bi) * 500;
      fx.globalAlpha = a * (0.4 + 0.6 * rnd(n * 9)); fx.lineWidth = 2 + rnd(n * 2) * 5;
      fx.beginPath(); fx.moveTo(Math.cos(ang) * r0, Math.sin(ang) * r0); fx.lineTo(Math.cos(ang) * (r0 + len), Math.sin(ang) * (r0 + len)); fx.stroke();
    }
    fx.restore(); fx.globalAlpha = 1;
  }
  // 最後副歌：強拍從中心炸出像素
  if (s.sec === 'final' && bi >= 0 && pu > 0.05) {
    for (let n = 0; n < 30; n++) {
      const ang = rnd(bi * 37 + n) * Math.PI * 2, sp = 500 + rnd(bi + n * 3) * 700;
      fx.globalAlpha = Math.max(0, 0.9 - k * 1.6); fx.fillStyle = COLORS[n % COLORS.length]; fx.shadowColor = fx.fillStyle; fx.shadowBlur = 14;
      fx.fillRect(1000 + Math.cos(ang) * sp * k, 520 + Math.sin(ang) * sp * k, 10, 10);
    }
    fx.globalAlpha = 1; fx.shadowBlur = 0;
  }
  // 大場面（J06）：前景光環，只畫前半圈，跟著 H3 的繞鏡一起轉
  if (s.id === 'J06') {
    const p = (t - s.t0) / (s.t1 - s.t0);
    for (let n = 0; n < 90; n++) {
      const ang = n / 90 * Math.PI * 2 + p * 2.4;
      const sy = Math.sin(ang); if (sy < 0) continue;
      const x = 960 + Math.cos(ang) * 900, y = 690 + sy * 150;
      fx.globalAlpha = 0.5 + 0.5 * sy; fx.fillStyle = COLORS[n % 4]; fx.shadowColor = fx.fillStyle; fx.shadowBlur = 22;
      const sz = 10 + sy * 14; fx.fillRect(x - sz / 2, y - sz / 2, sz, sz);
    }
    fx.globalAlpha = 1; fx.shadowBlur = 0;
  }
}

/* ── 容量條 HUD：16 格，不放字 ── */
const hud = $('hud').getContext('2d');
function capacity(t, s) {
  hud.clearRect(0, 0, 1920, 1080);
  if (t < 3.6 || t > 186.3 || (s.kind === 'rig' && s.zone === 'big') || s.zone === 'none') return;
  const N = 16, x0 = 1520, y0 = 56, w = 20, gap = 4;
  let used = 15, pink = 0, off = 0;
  if (t >= 28 && t < 60.5) pink = Math.round(clamp((t - 28) / 16, 0, 1) * 15);
  else if (t >= 60.5 && t < 103.6) { used = 15; pink = t < 73.4 ? 15 : Math.max(6, 15 - Math.round((t - 73.4) / 3)); }
  else if (t >= 103.6 && t < 134.77) pink = Math.round(6 + clamp((t - 103.6) / 16, 0, 1) * 10);
  else if (t >= 134.77 && t < 153) { off = t < 140.21 ? N : Math.round(N - clamp((t - 140.21) / 9.6, 0, 1) * N); pink = N; }
  else if (t >= 153) pink = N;
  const blink = pink === 0 && Math.floor(t * 3) % 2 === 0;
  hud.globalAlpha = 0.92;
  hud.fillStyle = 'rgba(18,10,36,.55)'; hud.fillRect(x0 - 10, y0 - 10, N * (w + gap) + 16, w + 20);
  for (let n = 0; n < N; n++) {
    const on = n < N - off;
    let col = 'rgba(255,255,255,.12)';
    if (on && n < used) col = n < pink ? (t >= 153 ? COLORS[n % 3] : '#ff6fd8') : 'rgba(200,190,230,.55)';
    if (on && n === used - 1 && pink < used && blink) col = '#ff4060';
    if (!on) col = 'rgba(255,255,255,.05)';
    hud.fillStyle = col; hud.shadowColor = col; hud.shadowBlur = on && n < pink ? 12 : 0;
    const bump = t >= 153 ? Math.sin(t * 8 + n) * 3 : 0;
    hud.fillRect(x0 + n * (w + gap), y0 + bump, w, w);
  }
  hud.shadowBlur = 0; hud.globalAlpha = 1;
}

/* ── 片頭與片尾字卡 ── */
function cards(t) {
  const ti = $('title'), te = MV.titleEnd;
  ti.style.opacity = Math.min(clamp((t - 1.0) / 0.2, 0, 1), clamp((te - t) / 0.4, 0, 1));
  const name = '格莉奇 4KB', pool = '01#%&@<>/\\=+*ERROR4KB', fixed = Math.floor((t - 1.05) / 0.09);
  let txt = '';
  for (let i = 0; i < name.length; i++) txt += i < fixed || name[i] === ' ' ? name[i] : pool[Math.floor(rnd(i * 13 + Math.floor(t * 20)) * pool.length)];
  $('tt').textContent = txt;
  $('chip').style.opacity = Math.min(clamp((t - te) / 0.5, 0, 1), clamp((9 - t) / 0.6, 0, 1));
  $('end').style.opacity = clamp((t - MV.endT) / 0.8, 0, 1);
  $('black').style.opacity = Math.max(clamp((t - (MV.dur - 0.8)) / 0.8, 0, 1), t < 0.12 ? 1 - t / 0.12 : 0);
}

window.renderAt = async t => {
  const s = await frame(t); lyric(t, s); particles(t, s); capacity(t, s); cards(t);
  if ($('rig').style.opacity > 0) await $('rigimg').decode().catch(() => {});
};
window.ready = Promise.all([document.fonts.load('64px Huninn'), document.fonts.ready, preload()]);
