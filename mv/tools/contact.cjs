// 總覽圖：每一鏡在鏡頭中段截一格（骨架鏡多截口白、副歌、間奏），拼成 mv/contact-sheet.webp。
//   node mv/tools/contact.cjs [輸出]     要先起 http://localhost:8792/（repo 根目錄）
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs'), os = require('os'), { execFileSync } = require('child_process');
const ROOT = path.resolve(__dirname, '../..'), OUT = process.argv[2] || path.join(ROOT, 'mv/contact-sheet.webp');
(async () => {
  const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  await p.goto(`${process.env.BASE || 'http://localhost:8792'}/mv/${process.env.PAGE || 'mv.html'}`, { waitUntil: 'networkidle' });
  await p.evaluate(() => window.ready);
  const shots = await p.evaluate(() => MV.shots);
  const times = [[1.0, '片頭']];
  for (const s of shots) {
    if (s.kind === 'rig') for (const u of [0.15, 0.5, 0.85]) times.push([s.t0 + (s.t1 - s.t0) * u, s.id]);
    else times.push([s.t0 + Math.min(1.2, (s.t1 - s.t0) / 2), s.id]);
  }
  times.push([await p.evaluate(() => MV.dur) - 2, '片尾']);
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'contact-'));
  for (const [i, [t, id]] of times.entries()) {
    await p.evaluate(t => window.renderAt(t), t);
    await p.screenshot({ path: `${tmp}/${String(i).padStart(3, '0')}_${id}_${t.toFixed(1)}.jpg`, type: 'jpeg', quality: 85 });
  }
  await b.close();
  execFileSync(process.env.PYTHON || 'python3', ['-c', `
import os,sys
from PIL import Image, ImageDraw, ImageFont
d=sys.argv[1]; fs=sorted(os.listdir(d)); C=6; W,H=480,270
G=Image.new('RGB',(C*W,((len(fs)+C-1)//C)*(H+28)),(18,10,36)); dr=ImageDraw.Draw(G)
f=ImageFont.truetype(os.environ.get('FONT','/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'),18)
for i,n in enumerate(fs):
    x,y=(i%C)*W,(i//C)*(H+28); G.paste(Image.open(os.path.join(d,n)).resize((W,H)),(x,y))
    p=n[:-4].split('_'); sid,t='_'.join(p[1:-1]),p[-1]; m,s=divmod(float(t),60); dr.text((x+6,y+H+3),f'{sid}  {int(m)}:{s:04.1f}',fill=(230,220,255),font=f)
G.save(sys.argv[2],quality=80,method=6); print(sys.argv[2],len(fs),'格',G.size)
`, tmp, OUT], { stdio: 'inherit' });
  fs.rmSync(tmp, { recursive: true, force: true });
})();
