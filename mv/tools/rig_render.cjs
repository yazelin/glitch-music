// 副歌骨架演唱逐格渲染，輸出透明 PNG 序列到 mv/build/rig/<段>/NNNN.png（檔名是全曲的第幾格）。
//   node mv/tools/rig_render.cjs <段> [只渲到第幾秒]
// 照 ~/glitch-promo/rig/render.cjs 的做法：自己推 rAF 時鐘，AnalyserNode 改成回傳預先算好的值，
// 不同的是嘴型吃 mv/build/env.json（人聲分離後的人聲軌，見 vocal_env.py），表情照 mv/rig_cues.json。
// 骨架頁要先在 http://localhost:8790/ 起好（cd ~/glitch-2d && python3 -m http.server 8790）。
const { chromium } = require(process.env.HOME + '/glitch-2d/node_modules/playwright');
const fs = require('fs'), path = require('path');
const MV = path.resolve(__dirname, '..');
const [seg, until] = process.argv.slice(2);
const { env, fps: FPS } = JSON.parse(fs.readFileSync(`${MV}/build/env.json`));
const S = JSON.parse(fs.readFileSync(`${MV}/rig_cues.json`))[seg];
const CLIP = { x: 40, y: 0, width: 1040, height: 1080 };   // 半身取景時角色在這個框裡（手垂下 bbox 212..1053，揮手放下時手會甩到 x≈150）
const f0 = Math.round(S.from * FPS), f1 = Math.round((until ? Number(until) : S.to) * FPS);
const skip = (S.skip || []).map(([a, b]) => [Math.round(a * FPS), Math.round(b * FPS)]);   // 插圖蓋住的區間：照樣推時間，不截圖
const cues = S.cues.map(c => ({ ...c, f: Math.round(c.t * FPS) }));

(async () => {
  const browser = await chromium.launch({ executablePath: '/usr/bin/google-chrome',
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
  await page.goto('http://localhost:8790/?overlay=1&view=bust', { waitUntil: 'networkidle' });
  await page.evaluate(() => window.Glitch2D.ready);
  await page.addStyleTag({ content: 'html,body{background:transparent !important} body *{visibility:hidden !important} #stage,#stage *{visibility:visible !important}' });
  await page.evaluate(() => { window.Glitch2D.setIdle(true); window.Glitch2D.setFollow(false); window.Glitch2D.setExpression('neutral'); });
  for (let i = 0; i < 60; i++) await page.evaluate(() => window.__step(1000 / 30));   // 暖機 2 秒讓彈簧穩定
  // audio 元素要拿到真的音檔，無效網址會觸發 error 讓骨架停止說話；play 已改成不出聲，嘴型只看 __env
  fs.mkdirSync(`${process.env.HOME}/glitch-2d/_promo`, { recursive: true });
  fs.copyFileSync(`${MV}/../audio/glitch-4kb.mp3`, `${process.env.HOME}/glitch-2d/_promo/mv-song.mp3`);
  const dir = `${MV}/build/rig/${seg}`; fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true });
  await page.evaluate(() => { window.Glitch2D.playAudio('/_promo/mv-song.mp3'); });
  let shots = 0; const t0 = Date.now();
  for (let f = f0; f < f1; f++) {
    const now = cues.filter(c => c.f === f);
    await page.evaluate(([f, now]) => {
      window.__frame = f;
      const G = window.Glitch2D;
      for (const c of now) {
        if (c.expr) G.setExpression(c.expr);
        if (c.params) G.setParameters(c.params);
        if (c.blink) G.blink();
        if (c.wave) G.gesture();
      }
      window.__step(1000 / 30);
    }, [f, now]);
    if (skip.some(([a, b]) => f >= a && f < b)) continue;
    await page.screenshot({ path: `${dir}/${String(f).padStart(4, '0')}.png`, omitBackground: true, clip: CLIP });
    shots++;
    if (shots % 300 === 0) console.log(seg, f, `${((Date.now() - t0) / shots).toFixed(0)}ms/格`);
  }
  await browser.close();
  fs.writeFileSync(`${dir}.json`, JSON.stringify({ seg, from: S.from, to: S.to, frames: shots, clip: CLIP, errors: errs }, null, 1));
  console.log(seg, 'frames', shots, 'errors', errs);
})();
