# 〈格莉奇 4KB〉MV 製作素材：GitHub Release 上傳計畫

狀態：**只列清單，還沒上傳。** 成片 v5 已在 YouTube 公開（https://youtu.be/bQKrFd35btA），教學頁已更新到 v5。素材要不要上 Release、上哪些，等亞澤決定。

- Release tag 建議：`mv-making-v5`（repo：yazelin/glitch-music）
- GitHub Release 單一檔案上限 2 GB，下面每一包都壓在這之下。
- #1、#4、#6、#7 的大小與數量是 2026-12-13 v5 完成後在本機重量的；其餘沿用 12-11 的量測。

## 清單

| # | 內容 | 本機路徑（repo 內） | 大小 | 打包方式 | 備註 |
| --- | --- | --- | --- | --- | --- |
| 1 | v5 成片（1080p30） | `mv/glitch-4kb-mv-v5.mp4` | 約 310 MB | 直接上傳 mp4 | 已在 YouTube 公開；v3、v4 成片另有 `mv/glitch-4kb-mv-v3.mp4`、`-v4.mp4`，要不要放再決定 |
| 2 | v2 成片 | `mv/glitch-4kb-mv-16x9.mp4`（目前內容，依檔名推斷是 v2，上傳前要確認） | 約 194 MB | 改名 `glitch-4kb-mv-v2.mp4` 上傳 | v3 出片前要先另存，避免被覆蓋 |
| 3 | v1 成片 | `mv/glitch-4kb-mv-16x9-v1.mp4` | 約 149 MB | 改名 `glitch-4kb-mv-v1.mp4` 上傳 | |
| 4 | 首幀原圖（PNG） | `mv/art/raw/*.png` | 224 張，資料夾約 441 MB | `mv-firstframes-raw.zip` | **排除 `mv/art/raw/poses/`**（姿勢線稿原作者禁止再散布）。同名 `.json` 不直接放，見下方「要先清理」 |
| 5 | 首幀提示詞 | `mv/art/raw/*.json` | 224 份，數百 KB | 轉成 `mv-firstframes-prompts.json` 一份 | 只留 `prompt`、`size` 和參考圖檔名；拿掉 `service`、`job`、本機路徑 |
| 6 | 選定的 H3 片段 | `mv/clips/*.mp4` | 80 段，約 1.0 GB | `mv-h3-picks.zip` | 全關鍵格、無聲，可直接拿來剪 |
| 7 | 全部 H3 試拍 | `mv/h3/*/clip.mp4` | 398 段，資料夾約 5.5 GB（要分包，每包 2 GB 以下） | `mv-h3-all-takes.zip`，檔名改成 `<鏡號>_s<種子>.mp4` | 每段旁邊的 `spec.json`、`prompt.txt` 一起放；`workflow_api.json`、`first.png`、`audio.wav` 不放（首幀已在 #4、音訊可從原曲切） |
| 8 | 骨架與 H3 唱歌鏡對照 | `mv/compare-sing-rig-vs-h3.mp4` | 約 5 MB | 直接上傳 | 教學頁放的是壓小版 |
| 9 | 骨架笑著唱樣片 | `mv/mv-smile-sing-sample.mp4` | 約 6 MB | 直接上傳 | |
| 10 | 骨架逐格 PNG | `mv/build/rig/` | 約 1.5 GB | **不上傳** | v5 沒有用到骨架；用 `mv/tools/rig_render.cjs` 可重出 |

## 要先清理的地方（上傳前）

- **#4、#7 上傳前要逐張逐段篩過。** 被退件的試拍要照教學頁的驗收清單篩過，構圖不得體的整段排除。`mv/h3/d7_s12`（M7 轉身版）轉身時露出的是安全褲，亞澤 12-11 說沒關係，可以照常放。

- **`mv/` 原始碼還在本機分支 `mv/glitch-4kb`，沒有推上 GitHub。** 要一起公開前先清：
  - `mv/tools/gen11.py` 寫了自架產圖服務的網址和讀金鑰的方式，公開版要改成讀環境變數、網址留空。
  - `mv/tools/h3_audit_prompt.txt`、`mv/tools/run_h3_mv.sh` 有本機絕對路徑。
  - `mv/art/raw/*.json` 的 `service`、`job`、`refs` 欄位（見 #5）。
- 打包後用 `grep -rIE "ddns|192\.168|/home/|Bearer|KEY="` 掃一次解開的內容，應該是零筆。
- 姿勢線稿（`mv/art/raw/poses/`）任何形式都不上傳，教學頁只寫編號。

## 上傳指令（之後用，現在不要跑）

```bash
gh release create mv-making-v5 -R yazelin/glitch-music --title "〈格莉奇 4KB〉MV 製作素材" --notes-file <說明檔>
gh release upload mv-making-v5 -R yazelin/glitch-music <檔案…>
```

上傳後把教學頁「檔案與技能」那一段補上各檔的下載連結。
