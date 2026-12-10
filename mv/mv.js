/* 〈格莉奇 4KB〉MV 合成頁 v2。以 ~/larch-ember/site/mv.js 為底：一鏡一張、推鏡方向照分鏡表、歌詞一次一句、粒子特效。
   跟《餘燼》不同的地方：
   - 時間不是 audio.currentTime，而是 renderAt(t)：mv/tools/render.cjs 每格呼叫一次再截圖，每格都可重現
   - 骨架演唱鏡（kind=rig）：每句換景別（MV.cams，切點吸到拍子），左右慢移、拍上微微放大；三段副歌各一個背景（MV.themes）
   - 「逼——嗶」故障爆閃（MV.bursts）：RGB 分離＋畫面撕裂（SVG 濾鏡）＋像素化閃一下
   - 口白與「這不是 Bug，是 Feature！」用大字逐字跳出（lines[].kin 是每個字出現的時間）
   - 插圖鏡的進場轉場輪流用：fade 淡入、pixel 像素溶解、glitch 故障切；前景另有一層較快的光斑做視差
   - 最後副歌（theme=sky）加光束與拍上的粒子爆發
   資料由 mv/build.py 寫進 build/data.js。 */
const $ = id => document.getElementById(id);
const FPS = 30;
const MOVES = {
  in: [[1.03, 0, 0], [1.14, 0, 0]], out: [[1.14, 0, 0], [1.03, 0, 0]],
  left: [[1.1, 2.4, 0], [1.1, -2.4, 0]], right: [[1.1, -2.4, 0], [1.1, 2.4, 0]],
};
const XF = { fade: 0.35, pixel: 0.5, glitch: 0.22 };
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const ease = u => u * u * (3 - 2 * u);
const rnd = n => { const r = Math.sin(n * 127.1 + 311.7) * 43758.5453; return r - Math.floor(r); };
const imgs = {};
function load(src) { if (!imgs[src]) { const im = new Image(); im.src = src; imgs[src] = im; } return imgs[src]; }
function preload() {
  const ps = [];
  for (const s of MV.shots) if (s.img) ps.push(load(s.img).decode());
  for (const k in MV.themes) ps.push(load(MV.themes[k].bg).decode());
  return Promise.all(ps);
}
const shotAt = t => { let i = 0; while (i + 1 < MV.shots.length && MV.shots[i + 1].t0 <= t) i++; return i; };
// 最近一拍的脈衝（0～1，拍後 0.15 秒衰減）
function pulse(t) {
  const B = MV.beats; let lo = 0, hi = B.length - 1;
  while (lo < hi) { const m = (lo + hi + 1) >> 1; if (B[m] <= t) lo = m; else hi = m - 1; }
  if (B[lo] > t) return [0, -1];
  return [Math.exp(-(t - B[lo]) / 0.15) * (0.4 + 0.6 * (MV.strength[lo] || 0)), lo];
}
// 故障爆閃強度（0～1，每次 0.28 秒）
function burst(t) {
  let v = 0;
  for (const b of MV.bursts) { const k = t - b; if (k >= -0.02 && k < 0.28) v = Math.max(v, k < 0.05 ? 1 : 1 - (k - 0.05) / 0.23); }
  // 片頭的故障揭示
  if (t < 1.0) v = Math.max(v, t < 0.15 ? 0 : 1 - (t - 0.15) / 0.85);
  return v;
}

/* ── 插圖 ── */
function artTransform(el, shot, t) {
  const [a, b] = MOVES[shot.move] || MOVES.in, x = XF[shot.tx] || 0.35;
  const p = clamp((t - shot.t0 + x) / (shot.t1 - shot.t0 + x * 2), 0, 1);
  const sc = a[0] + (b[0] - a[0]) * p, tx = a[1] + (b[1] - a[1]) * p;
  el.style.transform = `translateX(${tx}%) scale(${sc})`;
  if (el.dataset.img !== shot.img) { el.style.backgroundImage = `url("${shot.img}")`; el.dataset.img = shot.img; }
  return p;
}
const maskCv = document.createElement('canvas'); maskCv.width = 64; maskCv.height = 36;
function pixelMask(u, seed, inv) {   // 像素溶解：64×36 格，u 越大亮的格子越多（每格門檻是固定亂數）
  const g = maskCv.getContext('2d'); g.clearRect(0, 0, 64, 36); g.fillStyle = '#fff';
  for (let y = 0; y < 36; y++) for (let x = 0; x < 64; x++) if ((rnd(x * 71 + y * 13 + seed) < u) !== !!inv) g.fillRect(x, y, 1, 1);
  return maskCv.toDataURL();
}

/* ── 骨架 ── */
function camAt(t) { let c = MV.cams[0]; for (const k of MV.cams) if (k.t <= t) c = k; return c; }
function rig(t, rs, glitch) {
  const f = Math.round(t * FPS), seg = MV.rig[rs.seg];
  const src = `build/rig/${rs.seg}/${String(clamp(f, seg.f0, seg.f1 - 1)).padStart(4, '0')}.png`;
  if ($('rigimg').getAttribute('src') !== src) $('rigimg').setAttribute('src', src);
  const th = MV.themes[rs.theme] || MV.themes.room;
  if ($('rigbg').dataset.bg !== th.bg) { $('rigbg').style.backgroundImage = `url("${th.bg}")`; $('rigbg').dataset.bg = th.bg; }
  $('rigglow').style.background = `radial-gradient(closest-side,rgba(${th.glow},.5),rgba(167,119,255,.18) 60%,rgba(0,0,0,0))`;
  const cam = camAt(t), [s0, fx0, fy0] = MV.frames[cam.f], dt = t - cam.t;
  const [pu] = pulse(t), climax = rs.theme === 'sky';
  // 片頭：從更近往後拉一點
  const intro = rs.seg === 'c0' ? 1 + 0.12 * (1 - ease(clamp(t / 3.4, 0, 1))) : 1;
  const s = s0 * intro * (1 + (climax ? 0.035 : 0.022) * pu);
  const fx = fx0 + cam.dir * 16 * dt + (glitch ? (rnd(f) - 0.5) * 40 * glitch : 0), fy = fy0;
  const im = $('rigimg');
  im.style.height = `${1080 * s}px`;
  im.style.left = `${fx - 600 * s}px`; im.style.top = `${fy - 330 * s}px`;
  $('rigglow').style.left = `${fx + 40 * s - 550}px`;
  // 背景跟著鏡頭反向移一點（視差）
  $('rigbg').style.transform = `translate(${-(fx - 1100) * 0.06 + cam.dir * dt * 6}px,${-(fy - 380) * 0.04}px) scale(${1.08 + (s - 1) * 0.04})`;
  // 光束：最後副歌才有，跟拍子亮
  const beams = $('beams');
  if (climax) {
    beams.style.opacity = 0.35 + 0.65 * pu;
    [...beams.children].forEach((b, j) => {
      b.style.transform = `translateX(-50%) rotate(${(j - 1.5) * 22 + Math.sin(t * 0.9 + j * 1.7) * 14}deg)`;
      b.style.background = `linear-gradient(0deg,rgba(255,255,255,0),${['rgba(255,111,216,.6)', 'rgba(111,232,255,.6)', 'rgba(111,255,200,.55)', 'rgba(255,190,110,.55)'][j]} 45%,rgba(255,255,255,0))`;
    });
  } else beams.style.opacity = 0;
}

/* ── 畫面總控 ── */
function film(t) {
  const i = shotAt(t), s = MV.shots[i], prev = MV.shots[i - 1];
  const x = XF[s.tx] || 0.35, u = prev ? clamp((t - s.t0) / x, 0, 1) : 1;
  const A = $('fA'), B = $('fB');
  A.style.webkitMaskImage = A.style.maskImage = '';
  // 底下那層：前一鏡（插圖）
  if (prev && prev.kind === 'art' && u < 1) { artTransform(B, prev, t); B.style.opacity = 1; } else B.style.opacity = 0;
  let rigOp = 0;
  if (s.kind === 'art') {
    artTransform(A, s, t);
    if (!prev || u >= 1) A.style.opacity = 1;
    else if (s.tx === 'pixel') { A.style.opacity = 1; A.style.webkitMaskImage = A.style.maskImage = `url(${pixelMask(ease(u), i * 977)})`; A.classList.add('fA-mask'); }
    else if (s.tx === 'glitch') A.style.opacity = 1;
    else A.style.opacity = prev.kind === 'rig' ? 1 : ease(u);
    if (prev && prev.kind === 'rig' && u < 1) { rigOp = s.tx === 'glitch' ? 0 : 1 - ease(u); if (s.tx === 'pixel') rigOp = 1; }
  } else { A.style.opacity = 0; rigOp = prev ? (prev.kind === 'rig' ? 1 : ease(u)) : 1; }
  // 骨架層在插圖上面；插圖用像素溶解進場時，骨架層要被同一張遮罩挖空
  const rigEl = $('rig'); rigEl.style.opacity = rigOp;
  rigEl.style.webkitMaskImage = rigEl.style.maskImage = '';
  if (s.kind === 'art' && s.tx === 'pixel' && prev && prev.kind === 'rig' && u < 1) {
    rigEl.style.webkitMaskImage = rigEl.style.maskImage = `url(${pixelMask(ease(u), i * 977, true)})`; rigEl.style.webkitMaskSize = rigEl.style.maskSize = '100% 100%';
  }
  const rs = s.kind === 'rig' ? s : prev && prev.kind === 'rig' && rigOp > 0 ? prev : null;
  // 故障：逼嗶爆閃，加上 glitch 轉場的前 0.22 秒
  let gl = burst(t);
  if (s.tx === 'glitch' && prev && t - s.t0 < 0.22) gl = Math.max(gl, 1 - (t - s.t0) / 0.22);
  if (s.kind === 'rig' && prev && prev.kind === 'art' && t - s.t0 < 0.18) gl = Math.max(gl, 0.6 * (1 - (t - s.t0) / 0.18));
  if (rs) rig(t, rs, gl);
  glitchFx(t, gl, rs && s.kind === 'rig');
  return s;
}

/* ── 故障特效：RGB 分離、撕裂、像素化 ── */
function glitchFx(t, g, onRig) {
  const st = $('stage'), f = Math.floor(t * FPS);
  if (g > 0.02) {
    $('glxD').setAttribute('scale', String(Math.round(70 * g)));
    $('glxN').setAttribute('seed', String(f % 50));
    $('glxR').setAttribute('dx', String(Math.round(-10 * g)));
    $('glxB').setAttribute('dx', String(Math.round(10 * g)));
    st.style.filter = 'url(#glx)';
    st.style.transform = `translateX(${(rnd(f * 3) - 0.5) * 30 * g}px)`;
  } else { st.style.filter = ''; st.style.transform = ''; }
  // 撕裂條：強度越大條越多越寬
  const sl = $('slice');
  sl.style.opacity = g > 0.02 ? Math.min(1, g * 1.4) : 0;
  [...sl.children].forEach((b, j) => {
    const q = rnd(f * (j + 3) + j); b.style.display = j < 2 + Math.round(g * 5) ? '' : 'none';
    b.style.top = `${q * 94}%`; b.style.height = `${1 + q * 7 * g}%`;
    b.style.background = j % 2 ? 'rgba(255,111,216,.45)' : 'rgba(111,232,255,.45)';
    b.style.transform = `translateX(${(q - .5) * 160 * g}px)`;
  });
  // 像素化：爆閃最強的前 0.1 秒，把骨架鏡畫成大格子
  const mz = $('mosaic');
  if (onRig && g > 0.9) {
    const cell = 18 + Math.round(30 * g), w = Math.ceil(1920 / cell), h = Math.ceil(1080 / cell);
    mz.width = w; mz.height = h; const c = mz.getContext('2d');
    c.imageSmoothingEnabled = true;
    const bg = imgs[$('rigbg').dataset.bg]; if (bg) c.drawImage(bg, 0, 0, w, h);
    const im = $('rigimg');
    if (im.complete && im.naturalWidth) c.drawImage(im, parseFloat(im.style.left) / cell, parseFloat(im.style.top) / cell, im.naturalWidth * parseFloat(im.style.height) / 1080 / cell, parseFloat(im.style.height) / cell);
    mz.style.opacity = 0.7;
  } else mz.style.opacity = 0;
}

/* ── 歌詞：一般句子一次一句；口白與 Bug/Feature 用大字逐字跳出 ── */
const KCOL = ['#ff6fd8', '#6fe8ff', '#6fffc8', '#ffffff', '#c9a7ff'];
let kinKey = '';
function lyric(t, s) {
  const L = MV.lines;
  let k = -1; while (k + 1 < L.length && L[k + 1].t <= t) k++;
  const cur = k >= 0 && t < L[k].end ? L[k] : null;
  const A = $('lA'), B = $('lB'), K = $('kin');
  A.style.opacity = 0; B.style.opacity = 0;
  if (!cur || t < 1.6) { K.style.opacity = 0; return; }
  const fin = clamp((t - cur.t) / 0.25, 0, 1), fout = clamp((cur.end - t) / 0.25, 0, 1);
  if (cur.kin) {
    // 字放在臉的另一邊
    const cam = s.kind === 'rig' ? camAt(t) : null, faceX = cam ? MV.frames[cam.f][1] : 1300;
    const left = faceX > 960, big = cur.text.includes('Bug');
    const key = k + (left ? 'L' : 'R');
    if (kinKey !== key) {
      kinKey = key; K.innerHTML = '';
      const rows = big ? cur.text.split('，').map((r, i, a) => r + (i < a.length - 1 ? '，' : '')) : wrap(cur.text, 8);
      let n = 0;
      rows.forEach((r, ri) => {
        const row = document.createElement('div'); row.className = 'row';
        const size = big ? 128 : 92;
        row.style.fontSize = `${size}px`; row.style.top = `${(big ? 300 : 330) + ri * size * 1.18}px`;
        row.style[left ? 'left' : 'right'] = '90px';
        for (const ch of r) { const sp = document.createElement('span'); sp.textContent = ch === ' ' ? ' ' : ch; sp.dataset.i = n++; row.appendChild(sp); }
        K.appendChild(row);
      });
    }
    K.style.opacity = fout;
    for (const sp of K.querySelectorAll('span')) {
      const i = +sp.dataset.i, t0 = cur.kin[Math.min(i, cur.kin.length - 1)], a = clamp((t - t0) / 0.14, 0, 1);
      const pop = a < 1 ? 1.7 - 0.7 * ease(a) : 1 + 0.06 * Math.exp(-(t - t0 - 0.14) / 0.2);
      sp.style.opacity = a;
      sp.style.transform = `translateY(${(1 - a) * -30}px) scale(${pop}) rotate(${(rnd(i + k * 31) - 0.5) * 10}deg)`;
      sp.style.color = KCOL[(i + k) % KCOL.length];
    }
    return;
  }
  K.style.opacity = 0; kinKey = '';
  const el = k % 2 ? A : B;
  if (el.textContent !== cur.text) { el.textContent = cur.text; el.classList.toggle('small', cur.text.length > 22); }
  const op = Math.min(fin, fout); el.style.opacity = op; el.style.transform = `translateY(${(1 - op) * 10}px)`;
}
function wrap(text, n) {   // 長句在標點或中間斷成兩行
  if (text.length <= n + 2) return [text];
  const m = text.search(/[，、…]/);
  if (m > 2 && m < text.length - 3) return [text.slice(0, m + 1), text.slice(m + 1).replace(/^…+/, '')];
  const h = Math.ceil(text.length / 2); return [text.slice(0, h), text.slice(h)];
}

/* ── 粒子：遠層小像素往上飄；近層大光斑橫移（視差）；最後副歌拍上爆發 ── */
const fx = $('fx'), g = fx.getContext('2d'); fx.width = 1920; fx.height = 1080;
const COLORS = ['#ff6fd8', '#6fffc8', '#6fe8ff', '#a777ff', '#ffffff'];
function particles(t, s) {
  g.clearRect(0, 0, 1920, 1080);
  const climax = s.theme === 'sky', N = s.kind === 'rig' ? (climax ? 80 : 46) : 30;
  for (let n = 0; n < N; n++) {
    const life = 7 + rnd(n) * 6, born = rnd(n + 99) * life, age = ((t + born) % life), cyc = Math.floor((t + born) / life);
    const x = rnd(n * 7 + cyc) * 1920 + Math.sin(age * 1.3 + n) * 18, y = 1100 - age / life * 1200;
    const sz = 4 + Math.floor(rnd(n * 3 + cyc) * 4) * 3;
    g.globalAlpha = 0.55 * Math.min(1, age / 0.8) * Math.min(1, (life - age) / 1.5) * (0.6 + 0.4 * Math.sin(t * 5 + n));
    g.fillStyle = COLORS[(n + cyc) % COLORS.length]; g.shadowColor = g.fillStyle; g.shadowBlur = 12;
    g.fillRect(Math.round(x / 4) * 4, Math.round(y / 4) * 4, sz, sz);
  }
  // 近層：插圖鏡才有，往推鏡反方向移得比畫面快，做出前後層次
  if (s.kind === 'art') {
    const dir = s.move === 'left' ? 1 : s.move === 'right' ? -1 : (rnd(s.t0) > .5 ? 1 : -1);
    const p = t - s.t0;
    for (let n = 0; n < 9; n++) {
      const x = ((rnd(n * 5 + s.t0) * 2300 + dir * p * (90 + n * 18)) % 2300 + 2300) % 2300 - 190;
      const y = rnd(n * 11 + s.t0) * 1080, r = 30 + rnd(n * 17) * 70;
      const gr = g.createRadialGradient(x, y, 0, x, y, r);
      const c = ['255,111,216', '111,232,255', '111,255,200'][n % 3];
      gr.addColorStop(0, `rgba(${c},.28)`); gr.addColorStop(1, `rgba(${c},0)`);
      g.globalAlpha = 1; g.shadowBlur = 0; g.fillStyle = gr; g.fillRect(x - r, y - r, r * 2, r * 2);
    }
  }
  // 最後副歌：強拍從她身邊炸出像素
  if (climax && s.kind === 'rig') {
    const [pu, bi] = pulse(t);
    if (bi >= 0 && pu > 0.05) {
      const bt = MV.beats[bi], k = t - bt;
      for (let n = 0; n < 26; n++) {
        const ang = rnd(bi * 37 + n) * Math.PI * 2, sp = 500 + rnd(bi + n * 3) * 700;
        const x = 1150 + Math.cos(ang) * sp * k, y = 520 + Math.sin(ang) * sp * k;
        g.globalAlpha = Math.max(0, 0.9 - k * 1.6); g.fillStyle = COLORS[n % COLORS.length]; g.shadowColor = g.fillStyle; g.shadowBlur = 14;
        g.fillRect(x, y, 10, 10);
      }
    }
  }
  g.globalAlpha = 1; g.shadowBlur = 0;
}

/* ── 片頭與片尾字卡 ── */
function cards(t) {
  const ti = $('title'), te = MV.titleEnd;
  ti.style.opacity = Math.min(clamp((t - 0.25) / 0.2, 0, 1), clamp((te - t) / 0.4, 0, 1));
  const name = MV.title, pool = '01#%&@<>/\\=+*ERROR4KB', fixed = Math.floor((t - 0.3) / 0.1);
  let txt = '';
  for (let i = 0; i < name.length; i++) txt += i < fixed || name[i] === ' ' ? name[i] : pool[Math.floor(rnd(i * 13 + Math.floor(t * 20)) * pool.length)];
  $('tt').textContent = txt;
  $('chip').style.opacity = Math.min(clamp((t - te) / 0.5, 0, 1), clamp((9 - t) / 0.6, 0, 1));
  $('end').style.opacity = clamp((t - MV.endT) / 0.8, 0, 1);
  $('black').style.opacity = Math.max(clamp((t - (MV.dur - 0.8)) / 0.8, 0, 1), t < 0.15 ? 1 : 0);
}

window.renderAt = async t => {
  const s = film(t); lyric(t, s); particles(t, s); cards(t);
  if ($('rig').style.opacity > 0) await $('rigimg').decode().catch(() => {});
};
window.ready = Promise.all([document.fonts.ready, preload()]);
