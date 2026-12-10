/* 〈格莉奇 4KB〉MV 合成頁。以 ~/larch-ember/site/mv.js 為底：一鏡一張、交叉淡化、推鏡方向照分鏡表、
   歌詞一次一句、粒子特效。差別：
   - 時間不是 audio.currentTime，而是 renderAt(t)：mv/tools/render.cjs 每格呼叫一次再截圖，所以每格都可重現
   - 多了骨架演唱鏡（kind=rig）：疊背景板與 mv/build/rig/<段>/<格>.png
   - 粒子改成霓虹像素方塊，位置由時間算出來（同一格永遠一樣）
   MV 資料（鏡頭、歌詞、字卡時間）由 mv/build.py 寫進 build/data.js。 */
const $ = id => document.getElementById(id);
const FPS = 30, XF = 0.35;   // 交叉淡化秒數；歌兩秒一句，比《餘燼》的 1.6 秒短很多
const MOVES = {
  in: [[1.03, 0, 0], [1.14, 0, 0]], out: [[1.14, 0, 0], [1.03, 0, 0]],
  left: [[1.1, 2.4, 0], [1.1, -2.4, 0]], right: [[1.1, -2.4, 0], [1.1, 2.4, 0]],
};
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const ease = u => u * u * (3 - 2 * u);
const imgs = {};
function preload() {
  const ps = [];
  for (const s of MV.shots) if (s.img && !imgs[s.img]) { const im = new Image(); im.src = s.img; imgs[s.img] = im; ps.push(im.decode()); }
  const bg = new Image(); bg.src = MV.rigbg; ps.push(bg.decode());
  $('rigbg').style.backgroundImage = `url("${MV.rigbg}")`;
  return Promise.all(ps);
}
const shotAt = t => { let i = 0; while (i + 1 < MV.shots.length && MV.shots[i + 1].t0 <= t) i++; return i; };

/* ── 畫面 ── */
function film(t) {
  const i = shotAt(t), s = MV.shots[i], prev = MV.shots[i - 1];
  const u = prev ? clamp((t - s.t0) / XF, 0, 1) : 1;
  const layers = [[$('fA'), s, 1], [$('fB'), prev, 1 - ease(u)]];
  // 前一鏡在下、這一鏡淡入在上；骨架鏡另外一層
  const rigOn = s.kind === 'rig' ? ease(u) : prev && prev.kind === 'rig' ? 1 - ease(u) : 0;
  $('rig').style.opacity = rigOn;
  const setArt = (el, shot, op) => {
    if (!shot || shot.kind !== 'art') { el.style.opacity = 0; return; }
    if (el.dataset.img !== shot.img) { el.style.backgroundImage = `url("${shot.img}")`; el.dataset.img = shot.img; }
    const [a, b] = MOVES[shot.move] || MOVES.in, p = clamp((t - shot.t0 + XF) / (shot.t1 - shot.t0 + XF * 2), 0, 1);
    const sc = a[0] + (b[0] - a[0]) * p, tx = a[1] + (b[1] - a[1]) * p;
    el.style.transform = `translateX(${tx}%) scale(${sc})`;
    el.style.opacity = op;
  };
  setArt($('fA'), s, s.kind === 'art' ? (prev && prev.kind === 'rig' ? 1 : ease(u)) : 0);
  setArt($('fB'), prev, prev && prev.kind === 'art' ? 1 : 0);
  $('fA').style.zIndex = 2; $('fB').style.zIndex = 1;
  // 骨架
  const rs = s.kind === 'rig' ? s : prev && prev.kind === 'rig' ? prev : null;
  if (rs) {
    const f = Math.round(t * FPS), seg = MV.rig[rs.seg];
    const g = clamp(f, seg.f0, seg.f1 - 1);
    const src = `build/rig/${rs.seg}/${String(g).padStart(4, '0')}.png`;
    if ($('rigimg').getAttribute('src') !== src) $('rigimg').setAttribute('src', src);
    const dt = t - rs.t0;   // 背景板慢慢橫移，骨架隨拍子微微上下
    $('rigbg').style.transform = `translateX(${(-1.5 + dt * 0.08) % 3}%) scale(1.06)`;
    const pr = clamp(dt / (rs.t1 - rs.t0), 0, 1);   // 骨架鏡慢慢推近，對著頭部
    $('rig').style.transform = `scale(${1 + 0.16 * pr})`;
  }
  // 換鏡故障切片：換鏡後 0.2 秒
  const k = t - s.t0, sl = $('slice');
  if (prev && k >= 0 && k < 0.2) {
    sl.style.opacity = 1 - k / 0.2;
    [...sl.children].forEach((b, j) => {
      const r = Math.sin((Math.floor(t * FPS) + 1) * (j + 3) * 12.9898) * 43758.5453; const q = r - Math.floor(r);
      b.style.top = `${q * 92}%`; b.style.height = `${2 + q * 6}%`;
      b.style.background = j % 2 ? 'rgba(255,111,216,.35)' : 'rgba(111,232,255,.35)';
      b.style.transform = `translateX(${(q - .5) * 80}px)`;
    });
  } else sl.style.opacity = 0;
  return s;
}

/* ── 歌詞：一次一句，兩層交替淡入淡出（0.25 秒） ── */
function lyric(t, s) {
  const L = MV.lines;
  let k = -1; while (k + 1 < L.length && L[k + 1].t <= t) k++;
  const cur = k >= 0 && t < L[k].end ? L[k] : null;
  const A = $('lA'), B = $('lB');
  const show = (el, line, op) => { if (el.textContent !== line.text) { el.textContent = line.text; el.classList.toggle('small', line.text.length > 22); } el.style.opacity = op; el.style.transform = `translateY(${(1 - op) * 10}px)`; };
  A.style.opacity = 0; B.style.opacity = 0;
  if (cur && !(t < MV.titleEnd)) {
    const fin = clamp((t - cur.t) / 0.25, 0, 1), fout = clamp((cur.end - t) / 0.25, 0, 1);
    show(k % 2 ? A : B, cur, Math.min(fin, fout));
  }
}

/* ── 粒子：霓虹像素方塊往上飄；第 n 顆的軌跡只跟 n 和時間有關 ── */
const fx = $('fx'), g = fx.getContext('2d'); fx.width = 1920; fx.height = 1080;
const COLORS = ['#ff6fd8', '#6fffc8', '#6fe8ff', '#a777ff', '#ffffff'];
const rnd = n => { const r = Math.sin(n * 127.1 + 311.7) * 43758.5453; return r - Math.floor(r); };
function particles(t, s) {
  g.clearRect(0, 0, 1920, 1080);
  const N = s.kind === 'rig' ? 46 : 30;
  for (let n = 0; n < N; n++) {
    const life = 7 + rnd(n) * 6, born = rnd(n + 99) * life, age = ((t + born) % life), cyc = Math.floor((t + born) / life);
    const x = rnd(n * 7 + cyc) * 1920 + Math.sin(age * 1.3 + n) * 18, y = 1100 - age / life * 1200;
    const sz = 4 + Math.floor(rnd(n * 3 + cyc) * 4) * 3;
    g.globalAlpha = 0.55 * Math.min(1, age / 0.8) * Math.min(1, (life - age) / 1.5) * (0.6 + 0.4 * Math.sin(t * 5 + n));
    g.fillStyle = COLORS[(n + cyc) % COLORS.length];
    g.shadowColor = g.fillStyle; g.shadowBlur = 12;
    g.fillRect(Math.round(x / 4) * 4, Math.round(y / 4) * 4, sz, sz);
  }
  g.globalAlpha = 1; g.shadowBlur = 0;
}

/* ── 片頭、片尾字卡 ── */
function cards(t) {
  const ti = $('title'), te = MV.titleEnd;
  ti.style.opacity = clamp((te - t) / 0.4, 0, 1);   // 一開頭就在，唱第一句前收掉
  $('chip').style.opacity = Math.min(clamp((t - te) / 0.5, 0, 1), clamp((9 - t) / 0.6, 0, 1));
  // 曲名逐字由亂碼揭示（Motion Library 的 scramble 做法），0.3 秒起每 0.09 秒定一個字
  const name = MV.title, pool = '01#%&@<>/\\=+*ERROR4KB', fixed = Math.floor((t - 0.15) / 0.12);
  let txt = '';
  for (let i = 0; i < name.length; i++) txt += i < fixed || name[i] === ' ' ? name[i] : pool[Math.floor(rnd(i * 13 + Math.floor(t * 20)) * pool.length)];
  $('tt').textContent = txt;
  const e = $('end'), ein = clamp((t - MV.endT) / 0.8, 0, 1);
  e.style.opacity = ein;
  $('black').style.opacity = clamp((t - (MV.dur - 0.8)) / 0.8, 0, 1);
}

window.renderAt = async t => {
  const s = film(t); lyric(t, s); particles(t, s); cards(t);
  const im = $('rigimg'); if ($('rig').style.opacity > 0 && !im.complete) await im.decode().catch(() => {});
  else if ($('rig').style.opacity > 0) await im.decode().catch(() => {});
};
window.ready = Promise.all([document.fonts.ready, preload()]);
