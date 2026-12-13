# 格莉奇音樂 · Glitch Music

「AI 腦 · 容量不足」角色格莉奇（Glitch）的專屬音樂播放器 PWA。
從[格莉奇OS](https://github.com/yazelin/ai-brain-site)拆出來的獨立站：
可以安裝成 App、離線播放、鎖屏控制，Android 螢幕關閉後繼續唱。

- 開始聽：<https://yazelin.github.io/glitch-music/>
- 格莉奇OS：<https://yazelin.github.io/ai-brain-site/>（站內「音樂」App 以 iframe 內嵌本站）

## 〈格莉奇 4KB〉MV

成片在 YouTube：<https://youtu.be/bQKrFd35btA>（v5，195 秒，82 個鏡頭全部是 MiniMax H3 生成的動畫，其中 25 個唱歌鏡、22 個副歌招牌舞鏡）。

- 給人看的製作紀錄與完整方法：[亞澤的部落格文章](https://yazelin.github.io/ai/2026/12/12/glitch-4kb-mv-making.html)（v1 到 v5 每一版改了什麼、踩到的坑，後半是九個步驟的做法）。
- 給 AI 代理照做的技能檔：[`mv-making/SKILL.md`](mv-making/SKILL.md)。環境安裝、每一步跑哪支工具、產出檔與驗收都在裡面，只 clone 這個 repo 就能做出一支新的 MV。
- 網站上的 [`/mv-making/`](https://yazelin.github.io/glitch-music/mv-making/) 是一頁導引，連到上面兩份。
- [`mv-making/release-plan.md`](mv-making/release-plan.md)：大檔（首幀原圖、H3 片段、成片）之後放 GitHub Release 的清單，還沒上傳。

`mv/` 底下進 git 的是分鏡、時間軸、腳本、縮小的首幀 WebP 與字型；首幀原圖、H3 片段、合成中間檔與成片不進 git。

| 檔案 | 用途 |
| --- | --- |
| `mv/anime-plan.md`、`mv/anime-reference.md` | 設計：情緒線、母題、招牌舞、逐鏡表、驗收規則；參考作品拆解 |
| `mv/style-lock.txt`、`mv/style-lock-bg.txt`、`mv/refs/` | 每張首幀提示詞前面固定接的畫風與角色規格；三視圖與正面半身參考圖 |
| `mv/storyboard.json` | 首幀提示詞（`v3_frames`）與片尾卡時間 |
| `mv/tools/timeline_v3.py` → `mv/timeline_v3.json` | 逐鏡時間軸；`CUT` 逐鏡取段起點與倍速，`SING_ALT` 唱歌分段 |
| `mv/lyrics.lrc`、`mv/asr_words.json` | MV 字幕時間軸；whisper 逐字時間（`mv/tools/asr_words.py` 產生），給卡拉 OK 逐字填色 |
| `mv/tools/beats.py` | librosa 算拍點與人聲起音 → `mv/build/beats.json` |
| `mv/tools/gen11.py` | 首幀產圖（環境變數 `CODEX_IMAGE_URL`、`CODEX_IMAGE_KEY`；沒有服務用 `--dry-run` 輸出提示詞） |
| `mv/tools/h3_specs.py`、`mv/tools/run_h3_mv.sh`、`mv/tools/colab/` | 組 H3 工單、在 Google Colab 上整批生成（輪試 G4、H100、A100、L4，結束一定關機）。`colab/` 的程式複製自 MIT 授權的上游，授權見該資料夾 `LICENSE` |
| `mv/tools/h3_audit.sh`、`mv/tools/sing_audit.py`、`mv/tools/h3_audit_prompt.txt` | 逐格稽核抽格與清單（手指逐根數、正典、動作、對嘴） |
| `mv/tools/take_clip.sh`、`mv/tools/cut_table.py`、`mv/tools/used_windows.py` | 選定片段、檢查每鏡用到片段的哪一段 |
| `mv/build_v3.py`、`mv/v3.html`、`mv/v3.js`、`mv/tools/render.cjs` | 合成頁與逐格出片（1920×1080、30fps、H.264＋AAC，音訊直接用原曲） |
| `mv/youtube.md`、`mv/tools/thumbnail.py` | YouTube 標題、說明、標籤；縮圖 |
| `mv/build.py`、`mv/mv.html`、`mv/tools/rig_render.cjs` 等 | v1～v4 的插圖推鏡版與 2D 骨架唱歌，v5 沒有用到 |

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
| 看 MV | `tracks.json` 的曲目帶 `"mv": "<YouTube 影片 id>"` 才出現「看 MV」按鈕（〈格莉奇 4KB〉有），沒有這個欄位的歌介面不變。點了先暫停音樂、顯示縮圖，再點縮圖才載入 youtube-nocookie 的 iframe；關掉（×、Esc、點背景、返回鍵）會拿掉 iframe，音樂停在原來的位置，按播放接著聽。`"mvMaking"` 指向製作紀錄頁（[`mv-making/`](https://yazelin.github.io/glitch-music/mv-making/)） |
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
