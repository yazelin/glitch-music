// 副歌骨架演唱逐格渲染，輸出透明 PNG 序列到 mv/build/rig/<段>/NNNN.png（檔名是全曲的第幾格）。
//   node mv/tools/rig_render.cjs <段> [只渲到第幾秒]
// 自己推 rAF 時鐘，AnalyserNode 改成回傳預先算好的值，
// 不同的是嘴型吃 mv/build/env.json（人聲分離後的人聲軌，見 vocal_env.py），表情照 mv/rig_cues.json。
// v1～v4 用；v5 沒有骨架鏡。要另外 clone yazelin/glitch-2d（環境變數 GLITCH_2D，預設 ~/glitch-2d），
// 在那裡起 http://localhost:8790/（cd $GLITCH_2D && python3 -m http.server 8790）。
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const MV = path.resolve(__dirname, '..');
const G2D = process.env.GLITCH_2D || `${process.env.HOME}/glitch-2d`;
const [seg, until] = process.argv.slice(2);
const { env, fps: FPS } = JSON.parse(fs.readFileSync(`${MV}/build/env.json`));
const S = JSON.parse(fs.readFileSync(`${MV}/rig_cues.json`))[seg];
const CLIP = { x: 40, y: 0, width: 1040, height: 1080 };   // 半身取景時角色在這個框裡（手垂下 bbox 212..1053，揮手放下時手會甩到 x≈150）
const f0 = Math.round(S.from * FPS), f1 = Math.round((until ? Number(until) : S.to) * FPS);
const skip = (S.skip || []).map(([a, b]) => [Math.round(a * FPS), Math.round(b * FPS)]);   // 插圖蓋住的區間：照樣推時間，不截圖
const cues = S.cues.map(c => ({ ...c, f: Math.round(c.t * FPS) }));
// v3 笑著唱：S.sing=true 時每格依情緒（S.moods：[{t, mood}]，對齊句首）設表情底，並跟拍點頭、身體左右搖、天線跟著晃。
// 骨架的嘴：張嘴圖層的寬度吃 mouthWide（正＝嘴角往兩邊拉開，看起來在笑），閉嘴時 smile 彎嘴角；眼睛用 eyeOpen 收窄、brow 上揚。
const MOODS = {
  bright:  { mouthWide: .95, eyeOpen: .74, brow: .45, smile: 1 },    // 副歌：燦爛笑
  playful: { mouthWide: .75, eyeOpen: .82, brow: .3, smile: .8 },    // 主歌：俏皮笑
  anxious: { mouthWide: .1, eyeOpen: .95, brow: .75, smile: .1 },    // 導歌：一點慌張
  gentle:  { mouthWide: .55, eyeOpen: .7, brow: -.15, smile: .7 },   // 橋段：溫柔、有點害羞
  hurt:    { mouthWide: -.4, eyeOpen: .8, brow: -.6, smile: -.3 },   // 「我最怕你離去」短暫委屈
};
const BEATS = S.sing ? JSON.parse(fs.readFileSync(`${MV}/build/beats.json`)).beats : [];
const moodAt = t => { let m = 'bright'; for (const k of S.moods || []) if (k.t <= t + 1e-6) m = k.mood; return m; };
function singPose(f) {
  const t = f / FPS; let i = 0; while (i + 1 < BEATS.length && BEATS[i + 1] <= t) i++;
  const b0 = BEATS[i] ?? 0, b1 = BEATS[i + 1] ?? b0 + .465, ph = Math.min(1, Math.max(0, (t - b0) / (b1 - b0)));
  const nod = Math.exp(-ph * 5);                          // 每拍點一下頭，拍上最低、之後彈回
  const sway = Math.sin(Math.PI * (i + ph));              // 兩拍一個來回，身體左右搖
  const m = moodAt(t), held = (S.smileEyes || []).some(([a, b]) => t >= a && t < b);
  return { __slots: { mouth: m === 'anxious' || m === 'hurt' ? 'o' : 'default', eyes: held ? 'smile' : 'default' },
    ...MOODS[m], headY: .28 * nod - .05, headZ: .42 * sway, headX: .18 * sway, gazeX: 0, gazeY: 0 };
}

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROME || undefined,
    args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required'] });
  const page = await browser.newPage({ viewport: { width: 1080, height: 1080 } });
  const errs = []; page.on('pageerror', e => errs.push(e.message));
  await page.addInitScript(env => {
    let cbs = [], t = 0;
    window.requestAnimationFrame = cb => (cbs.push(cb), cbs.length);
    window.cancelAnimationFrame = () => {};
    window.__frame = 0; window.__env = env;
    window.__step = ms => { t += ms; const c = cbs; cbs = []; c.forEach(f => f(t)); };
    HTMLMediaElement.prototype.play = function () { return Promise.resolve(); };
    AnalyserNode.prototype.getFloatTimeDomainData = function (a) { a.fill(window.__env[window.__frame] || 0); };
  }, env);
  if (S.mvrig) {   // v3：換 MV 專用 rig（笑口、腮紅），並把 setSlots 開出來；只在這個瀏覽器裡攔截，~/glitch-2d 不改
    await page.route('**/character/glitch/rig.json*', r => r.fulfill({ path: `${MV}/rig/glitch-mv.rig.json`, contentType: 'application/json' }));
    await page.route('**/mv-rig/blush.webp', r => r.fulfill({ path: `${MV}/rig/blush.webp`, contentType: 'image/webp' }));
    await page.route('**/studio.js*', async r => {
      const res = await r.fetch(); let body = await res.text();
      body = body.replace('setExpression, setIdle,', 'setSlots: v => motion.setSlots(v), setExpression, setIdle,');
      r.fulfill({ response: res, body });
    });
  }
  await page.goto('http://localhost:8790/?overlay=1&view=bust', { waitUntil: 'networkidle' });
  await page.evaluate(() => window.Glitch2D.ready);
  await page.addStyleTag({ content: 'html,body{background:transparent !important} body *{visibility:hidden !important} #stage,#stage *{visibility:visible !important}' });
  await page.evaluate(() => { window.Glitch2D.setIdle(true); window.Glitch2D.setFollow(false); window.Glitch2D.setExpression('neutral'); });
  for (let i = 0; i < 60; i++) await page.evaluate(() => window.__step(1000 / 30));   // 暖機 2 秒讓彈簧穩定
  // audio 元素要拿到真的音檔，無效網址會觸發 error 讓骨架停止說話；play 已改成不出聲，嘴型只看 __env
  fs.mkdirSync(`${G2D}/_promo`, { recursive: true });
  fs.copyFileSync(`${MV}/../audio/glitch-4kb.mp3`, `${G2D}/_promo/mv-song.mp3`);
  const dir = `${MV}/build/rig/${seg}`; fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true });
  await page.evaluate(() => { window.Glitch2D.playAudio('/_promo/mv-song.mp3'); });
  let shots = 0; const t0 = Date.now();
  for (let f = f0; f < f1; f++) {
    const now = cues.filter(c => c.f === f);
    const sp = S.sing ? singPose(f) : null;
    await page.evaluate(([f, now, sp]) => {
      window.__frame = f;
      const G = window.Glitch2D;
      if (sp) { const { __slots, ...p } = sp; G.setParameters(p); if (G.setSlots) G.setSlots(__slots); }
      for (const c of now) {
        if (c.expr) G.setExpression(c.expr);
        if (c.params) G.setParameters(c.params);
        if (c.blink) G.blink();
        if (c.wave) G.gesture();
      }
      window.__step(1000 / 30);
    }, [f, now, sp]);
    if (skip.some(([a, b]) => f >= a && f < b)) continue;
    await page.screenshot({ path: `${dir}/${String(f).padStart(4, '0')}.png`, omitBackground: true, clip: CLIP });
    shots++;
    if (shots % 300 === 0) console.log(seg, f, `${((Date.now() - t0) / shots).toFixed(0)}ms/格`);
  }
  await browser.close();
  fs.writeFileSync(`${dir}.json`, JSON.stringify({ seg, from: S.from, to: S.to, frames: shots, clip: CLIP, errors: errs }, null, 1));
  console.log(seg, 'frames', shots, 'errors', errs);
})();
