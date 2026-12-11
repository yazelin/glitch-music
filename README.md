# 格莉奇音樂 · Glitch Music

「AI 腦 · 容量不足」角色格莉奇（Glitch）的專屬音樂播放器 PWA。
從[格莉奇OS](https://github.com/yazelin/ai-brain-site)拆出來的獨立站：
可以安裝成 App、離線播放、鎖屏控制，Android 螢幕關閉後繼續唱。

- 開始聽：<https://yazelin.github.io/glitch-music/>
- 格莉奇OS：<https://yazelin.github.io/ai-brain-site/>（站內「音樂」App 以 iframe 內嵌本站）

## 功能

| 功能 | 說明 |
| --- | --- |
| 內建曲庫 | `tracks.json` 資料驅動；加歌＝丟 mp3＋封面＋改 JSON，不用改程式 |
| 本機曲庫 | 「加入歌曲」或拖放：mp3／m4a／**mp4（取音軌）**／flac／ogg／wav，存進瀏覽器 IndexedDB（不上傳雲端）。mp3 讀 ID3（v2.2／v2.3／v2.4、unsynchronisation、檔尾 ID3v1、Big5 標成 latin1 的老檔）、mp4/m4a/m4v 讀 ilst atoms（含 moov>meta 變體），標題／演出者／專輯／封面都會帶出；解析器升級時啟動會自動補掃舊歌的標籤，不用重新匯入。歌曲 id＝內容 SHA-256：同一個檔重複匯入會自動略過（歌單頁匯入時仍會幫忙掛進該歌單），舊資料首次載入自動遷移合併。內建曲可從歌單移除，但會留在曲庫（它來自 tracks.json，刪了下次也會回來） |
| 播放模式 | 循環全部／單曲循環／隨機，加上一首／下一首（含鎖屏控制），設定會記住。自動接歌永遠跳過電台（電台＝轉台，不是歌單的一員） |
| 電台分頁 | 電台完全獨立於曲庫／歌單／佇列：自己的「電台」分頁，選一台就一直聽（不輪播、上一首下一首停用），轉台＝回電台頁點別台，點任何歌即退出電台模式。內建預設台（**警廣×4、國立教育廣播電臺**、飛碟電台、SomaFM×2、Radio Paradise、LISTEN.moe，皆為官方公開串流；HLS 台＝原生優先，3.5 秒起不來自動改走自架 hls.js——各家伺服器怪癖不一，例如教育電台的 wowza 原生解不動、hls.js 可以）只是預設值——可刪、可用「＋ 加電台」加自己的串流網址、刪光了按「復原預設」一鍵找回(自加的台不受影響)。播放顯示 LIVE；跨站音訊走第二顆 audio 元素、不接頻譜 graph（沒 CORS 的來源才不會被靜音），頻譜以模擬動畫呈現 |
| 多本歌單 | 「歌單」分頁：新增／改名／刪除歌單、從曲庫勾選加歌、**歌單頁就地匯入新歌（同時進曲庫並掛進該歌單）**、播放整本；「全部歌曲」是曲庫總表。佇列來源與內容都會記住 |
| 手勢操作 | 清單列按住 ☰ 拖曳排序、往左滑露出移除鈕再點才刪（防誤觸）；手機與滑鼠都通用 |
| 迷你播放列 | 非播放器分頁時顯示目前曲目與播放鍵，點了回播放器 |
| 續播記憶 | 重開 app 自動選回上次的歌單、歌曲與**播放位置**（近曲尾自動歸零從頭）；電台模式不記位置 |
| 主題配色 | 右上角一鍵循環四款：暗／淺 × glitch（藍綠紫）／補色（粉橘萊姆）。整站顏色走 design token，頻譜 canvas 的色相與混色模式跟著主題換（淺色底不能用加法發光），選擇會記住 |
| 頻譜視覺 | 桌面接 Web Audio 真頻譜；**行動裝置(iOS 與 Android)一律不接 graph**——鎖屏/螢幕關閉時系統會掛起 AudioContext、聲音跟著斷,背景播放優先於視覺,頻譜用時間函數模擬動畫 |
| 動態歌詞 | LRC 時間軸逐行高亮、自動捲動、點行跳播。自己的 mp3 讀內嵌 ID3 歌詞與同名 `.lrc`；沒有時間軸就退回靜態顯示。〈格莉奇 4KB〉的時間軸由 `scripts/align_lrc.py` 以 whisper 逐字時間戳對齊官方歌詞產生 |
| 分享曲留下來 | 分享進來的歌多兩顆按鈕：「存進曲庫」把音檔抓下來存進 IndexedDB（連封面與歌詞一起），之後跟自己匯入的歌一樣永久保存、離線可播、進得了歌單；「下載」把 mp3 存成檔案。分享連結會活得比音檔久（來源到期就清），存起來才是真的留住 |
| 分享連結 | 網址帶 `?id=<code>` 進來時，向短網址服務（`shorturl.yazelinj303.workers.dev`）換回那首歌的曲名、音檔網址與歌詞，插進曲庫最前面直接播、並自動打開歌詞面板。音檔本身不進資料庫，`src` 是它原本的網址——跨站 URL 由播放器判定走第二顆 audio 元素、不接頻譜 graph，所以來源不必開 CORS。自動播放被瀏覽器擋掉時安靜退回待播狀態，不跳錯誤 |
| 鎖屏控制 | Media Session：播放／暫停、±10 秒、進度、（多首時）上一首／下一首 |
| PWA | 可安裝；SW 快取音檔並對 Range 請求合成 206，離線可播 |
| 離線徽章 | 「已可離線」由 SW 逐項 `cache.match` 實查後才顯示，不自我宣告 |

## 背景播放的平台現實

- Android Chrome／已安裝 PWA：`<audio>` 在螢幕關閉後繼續播放，鎖屏有控制列。**前提是聲音不經 Web Audio graph**——螢幕關閉時 AudioContext 會被掛起，所以行動裝置一律走純 `<audio>`。回前景若發現被系統暫停會自動續播。
- iOS Safari 分頁：播放中鎖屏會續播。
- iOS 加入主畫面（standalone）：歷史上有鎖屏暫停災情，需真機驗證；本站已避開
  最大地雷（背景掛起的 AudioContext 讓聲音跟著斷），iOS 一律不把音訊接進 Web Audio。

## MV（〈格莉奇 4KB〉16:9）

成片不進 git（`mv/glitch-4kb-mv-16x9.mp4`，1920×1080、30fps、H.264＋AAC）。進 git 的是分鏡、腳本與縮小的插圖 WebP，照下面重出：

| 檔案 | 用途 |
| --- | --- |
| `mv/storyboard.json` | 分鏡表：每鏡的秒數、歌詞、畫面內容、推鏡方向、產圖提示詞；`kind=rig` 是骨架演唱鏡 |
| `mv/style-lock.txt` | 每張插圖固定接在提示詞前面的畫風與角色規格（含臉頰標記、背帶的畫面方位） |
| `mv/lyrics.lrc` | MV 專用字幕時間軸。用 whisper 逐字時間戳重對過，副歌二、最後副歌、主歌二比站上 `tracks.json` 的 LRC 準 |
| `mv/rig_cues.json` | 片頭（c0）與副歌骨架的表情、歪頭、眨眼、揮手時間點 |
| `mv/tools/beats.py` | librosa 算拍點與人聲起音 → `mv/build/beats.json`；骨架鏡換景別、拍上縮放、「逼——嗶」故障、大字逐字跳出都對這份 |
| `mv/art/*.webp` | 選定插圖（1920×1080）。原圖在 `mv/art/raw/`，不進 git |

```bash
# 1. 人聲分離（嘴型只吃人聲；原曲是混音）
python3 -m venv --system-site-packages /tmp/dmx && /tmp/dmx/bin/pip install demucs
/tmp/dmx/bin/python -m demucs --two-stems=vocals -n htdemucs -o /tmp/sep audio/glitch-4kb.mp3
python3 mv/tools/vocal_env.py /tmp/sep/htdemucs/glitch-4kb/vocals.wav    # → mv/build/env.json，間奏低於門檻嘴巴閉上

# 2. 插圖（一律走 .11 codex-image，帶三視圖＋骨架正面兩張參考圖；重產加 --take b，從提示詞重產）
python3 mv/tools/gen11.py s01 s02 … --parallel 3                          # → mv/art/raw/<id>.png
#    選用哪一版寫在 storyboard 該鏡的 take 欄

# 3. 骨架逐格渲染（要先在 ~/glitch-2d 起 python3 -m http.server 8790）
/tmp/dmx/bin/pip install librosa && /tmp/dmx/bin/python mv/tools/beats.py audio/glitch-4kb.mp3 /tmp/sep/htdemucs/glitch-4kb/vocals.wav
for s in c0 c1 c2 c3; do node mv/tools/rig_render.cjs $s; done          # → mv/build/rig/<段>/，約 2.4 GB

# 4. 合成（要先在 repo 根目錄起 python3 -m http.server 8792）
python3 mv/build.py                                                        # → mv/build/data.js、mv/art/*.webp
node mv/tools/render.cjs                                                   # → mv/glitch-4kb-mv-16x9.mp4，約 30 分鐘
node mv/tools/render.cjs 28 40                                             # 只出一段預覽
```

音訊直接用原曲轉 AAC，不做濾波（原曲 -13.5 LUFS、峰值 -2.6 dBTP）。總覽圖 `mv/contact-sheet.webp`，上傳用的標題、說明、標籤在 `mv/youtube.md`，縮圖 `mv/thumbnail.jpg` 由 `mv/tools/thumbnail.py` 合成。

### v3 動畫版

日本動畫風的版本：H3（MiniMax 影片）讓插圖動起來，加上招牌舞 M1–M9、卡拉 OK 逐字字幕、段落調色與母題。v5 起沒有骨架鏡：原本的骨架唱歌鏡全部換成 H3 唱歌分段（把人聲軌送進 H3 對嘴）。成片 `mv/glitch-4kb-mv-v5.mp4`、前 30 秒預覽 `mv/mv-v5-preview-0-30.mp4`（1920×1080、30fps，不進 git）。規劃與驗收規則在 `mv/anime-plan.md`。

| 檔案 | 用途 |
| --- | --- |
| `mv/tools/timeline_v3.py` | 逐鏡時間軸與舞步描述 → `mv/timeline_v3.json`；`CUT` 逐鏡指定取段起點與倍速，`SING_ALT` 是取代骨架鏡的唱歌分段（`build_v3.py` 在某骨架鏡的分段全選好時整鏡換掉） |
| `mv/tools/h3_specs.py` | 把 H3 鏡轉成 Colab 批次 spec；`SEEDS=21,22,23` 指定種子，一次多跑幾個再挑 |
| `mv/tools/run_h3_mv.sh` | 在 Colab 上依序試 G4、H100、A100、L4，開到哪台就整批在那台跑，結束一定關機 |
| `mv/tools/used_windows.py` | 只抽成片實際用到的時段（`FPS=4`），給逐格稽核 |
| `mv/tools/h3_audit_prompt.txt` | codex 逐格稽核清單：每隻手逐根數到五指、臉頰標記、ERROR 胸牌、天線、背帶等 |
| `mv/tools/sing_audit.py` | 唱歌鏡對嘴稽核素材：每秒 6 格、檔名標「唱／停」，附歌詞時間 |
| `mv/tools/cut_table.py` | 列每鏡用到片段的哪一段（起點、倍速、占比） |
| `mv/tools/take_clip.sh` | 選定種子 → `mv/clips/<鍵>.mp4`（全關鍵格，合成頁逐格取） |
| `mv/build_v3.py`、`mv/v3.html`、`mv/v3.js` | 合成頁；`OFF` 指定個別鏡頭從片段第幾秒開始取，避開出錯的格 |

```bash
SEEDS=21,22,23,24,25 python3 mv/tools/h3_specs.py <批次名> <鏡 id> …     # → mv/h3/<批次名>.txt
SESSION=h3mvX bash mv/tools/run_h3_mv.sh mv/h3/<批次名>.txt               # Colab 同時最多兩台
FPS=4 python3 mv/tools/used_windows.py <抽格資料夾> <鍵> …                  # 交 codex 稽核
bash mv/tools/take_clip.sh <鍵> <種子>
python3 mv/build_v3.py && PAGE=v3.html OUT=mv/glitch-4kb-mv-v5.mp4 node mv/tools/render.cjs   # 約 30 分鐘
```

## 開發

純 HTML/CSS/JS，無框架、無建置步驟。

```bash
git clone https://github.com/yazelin/glitch-music.git
cd glitch-music
python3 -m http.server 8000
```

單元測試（LRC 與 ID3 解析器）：

```bash
node --test tests/test_lrc.mjs tests/test_id3.mjs tests/test_mp4meta.mjs
```

改了 `index.html`、`manifest.webmanifest`、`tracks.json`、圖或音檔之後：

```bash
python3 scripts/update_sw_hashes.py
```

它依內容 hash 更新 `sw.js` 的兩層快取名（shell／asset），不用手動 bump 版號。

被別的網站用 sandbox iframe 嵌入（例如 Larch 小遊戲卡）時，本頁 origin 會是 `null`，自家音檔對它來說變成跨網域；`#music-audio` 因此標了 `crossorigin="anonymous"`，否則接進 AudioContext 的聲音會被判成污染來源：進度照走、喇叭無聲、頻譜全平。GitHub Pages 對音檔本來就回 `Access-Control-Allow-Origin: *`，換別的主機要確認這個標頭還在。

### 加一首歌

1. mp3 放進 `audio/`、封面放進 `images/`。
2. `tracks.json` 加一筆 `{id,title,artist,album,src,cover,duration,lyrics}`。
3. `sw.js` 的 `warm:start` 清單加上新音檔路徑，跑 `scripts/update_sw_hashes.py`。

### 換圖示

```bash
python3 scripts/make_icon.py     # 產出 images/icon-v2-*.png
```

圖是程式畫的（深藍底＋放射頻譜環＋發光核，配色吃站上的 `--cy`／`--mint`／`--purple`），
沒有 AI 生圖，任何尺寸都銳利。改設計就改 `scripts/make_icon.py` 再跑一次。

兩件會咬人的事：

- **換圖示內容一定要一起換檔名**（`icon-v2-*` → `icon-v3-*`）。favicon 資料庫常無視快取
  標頭、SW 是 cache-first、已安裝的 PWA 圖示在安裝當下就烤進去，不改檔名等於改不動。
- **`icon-v2-192.png` 同時是預設專輯封面**（電台、沒有封面的曲目、mini player、Media
  Session 都指向它），所以它在方形封面框裡也要看得下去。

改完要同步四處：`manifest.webmanifest`、`sw.js` 的 precache 清單、`index.html` 的
`<link rel=icon>` 與 `apple-touch-icon`、以及上面那些拿它當預設封面的地方，然後跑
`scripts/update_sw_hashes.py`。

驗收：

```bash
NODE_PATH=/home/ct/line-sticker-studio/node_modules node ~/pwa-skill/tools/pwa-check.mjs . --port 8188
```

`manifest icons` 那條會讀 PNG 的 IHDR 跟 manifest 宣告的 `sizes` 比對，不符會靜默擋掉
安裝門檻。maskable 版的內容寬要落在 72–76%，太小套上 Android 的遮罩會顯得縮水。

## 部署

GitHub Pages，`main` 分支根目錄。推上去即生效。

## 授權

**雙軌**：歌曲、封面與站台內容 是 **CC BY-NC 4.0**（見 `LICENSE`），程式碼是 **MIT**（見 `LICENSE-CODE`）。
創作內容可以自由分享改作、須標示出處、不可商用；商業使用含角色授權要先問過林亞澤。
角色（格莉奇、黑洞先生）的設定正典在
[ai-brain-site](https://github.com/yazelin/ai-brain-site) 的 `persona.json`。

---

作者：[GitHub](https://github.com/yazelin) | [Facebook](https://www.facebook.com/yaze.lin.gm) | [Buy Me a Coffee](https://buymeacoffee.com/yazelin)
