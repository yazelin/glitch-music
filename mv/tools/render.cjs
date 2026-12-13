// MV 成片：逐格開 mv.html 的 renderAt(t) 截圖，直接用管線送進 ffmpeg（影格不落地，磁碟吃不消 5850 張 1080p）。
//   node mv/tools/render.cjs [起秒 迄秒]   不給秒數＝整首
// PAGE=v3.html 出動畫版（v3～v5）。要先在 repo 根目錄起 http://localhost:8792/（python3 -m http.server 8792）。playwright 在 mv/ 底下 npm install。
// 音訊直接用原曲（環境變數 AUDIO，預設 storyboard.json 的 audio 欄）轉 AAC 192k，不做任何濾波（不移調、不壓縮、不正規化；原曲量過 -13.5 LUFS、峰值 -2.6 dBTP）。
const { chromium } = require('playwright');
const path = require('path'), { spawn } = require('child_process');
const ROOT = path.resolve(__dirname, '../..'), FPS = 30;
const [a, b] = process.argv.slice(2).map(Number);
const AUDIO = process.env.AUDIO || path.resolve(ROOT, 'mv', require(path.join(ROOT, 'mv/storyboard.json')).audio);
const OUT = process.env.OUT || path.join(ROOT, 'mv', a || b ? `build/preview-${a}-${b}.mp4` : 'glitch-4kb-mv-16x9.mp4');

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROME || undefined });
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  const errs = []; page.on('pageerror', e => errs.push(e.message));
  await page.goto(`${process.env.BASE || 'http://localhost:8792'}/mv/${process.env.PAGE || 'mv.html'}`, { waitUntil: 'networkidle' });
  await page.evaluate(() => window.ready);
  const dur = await page.evaluate(() => MV.dur);
  const t0 = a || 0, t1 = b || dur, n = Math.round((t1 - t0) * FPS);
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
    '-ss', String(t0), '-t', String(t1 - t0), '-i', AUDIO,
    '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', String(FPS),
    '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest', '-movflags', '+faststart', OUT], { stdio: ['pipe', 'inherit', 'inherit'] });
  const write = buf => new Promise(r => ff.stdin.write(buf) ? r() : ff.stdin.once('drain', r));
  const start = Date.now();
  for (let f = 0; f < n; f++) {
    try { await page.evaluate(t => window.renderAt(t), t0 + f / FPS); }
    catch (e) { console.error(`第 ${(t0 + f / FPS).toFixed(2)} 秒算圖失敗：`, e.message); ff.kill('SIGKILL'); await browser.close(); process.exit(1); }
    await write(await page.screenshot({ type: 'jpeg', quality: 94 }));
    if (f % 600 === 0) console.log(`${(t0 + f / FPS).toFixed(1)}s  ${((Date.now() - start) / (f + 1)).toFixed(0)}ms/格`);
  }
  ff.stdin.end();
  const code = await new Promise(r => ff.on('close', r));
  await browser.close();
  if (errs.length) { console.error('page errors:', errs); process.exit(1); }
  if (code !== 0) { console.error('ffmpeg 結束碼', code); process.exit(1); }
  console.log('wrote', OUT);
})();
