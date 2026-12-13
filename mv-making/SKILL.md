---
name: character-anime-mv
description: 替一個固定角色做一支日本動畫風的 MV：情緒線與拍點、招牌編舞、畫風鎖定、首幀產圖、MiniMax H3 動畫（在 Google Colab 上跑）、把人聲送進 H3 的唱歌鏡對嘴、卡拉 OK 逐字字幕、逐格驗收，到網頁逐格合成出片。只要 clone yazelin/glitch-music 就有全部工具。當使用者說「幫我的角色做 MV」「角色唱歌的動畫」「歌曲做成動畫影片」「MV 分鏡」「副歌舞怎麼排」「照格莉奇 4KB 的做法再做一支」時使用。
---

# 角色動畫 MV（照〈格莉奇 4KB〉的做法）

這份技能是〈格莉奇 4KB〉MV 定稿 v5 的完整做法：195 秒、82 個鏡頭全部是 H3 生成的動畫，其中 25 個唱歌鏡、22 個副歌招牌舞鏡，前後產了 398 段候選片段再挑，Colab 用掉約 290 運算單元。給人看的說明在亞澤的部落格，這份寫給 AI 代理照做：換一台電腦、只 clone 這個 repo，就能從零做出一支。

所有路徑都相對於 repo 根目錄。`mv/` 是工具與資料，`mv/build/`、`mv/h3/`、`mv/clips/`、`mv/art/raw/`、成片 mp4 都不進 git（`.gitignore` 已設好）。

## 需要的外部服務與軟體

這些不在 repo 裡，要自己準備：

| 項目 | 用在哪一步 | 怎麼裝或取得 |
| --- | --- | --- |
| Python 3.10 以上＋Pillow | 幾乎每一步 | `pip install pillow` |
| ffmpeg、ffprobe | 抽格、取段、出片 | 系統套件 |
| Node.js 18 以上 | 合成出片 | `cd mv && npm install && npx playwright install chromium` |
| demucs（htdemucs 模型） | 分出人聲軌 | 見步驟 1 |
| librosa | 算拍點 | 見步驟 1 |
| whisper.cpp（`whisper-cli`）＋ `ggml-large-v3-turbo.bin` | 逐字時間 | 從 whisper.cpp 官方發行版編譯，模型從其 Hugging Face 頁下載 |
| 能帶參考圖的產圖服務 | 首幀 | 見步驟 4；沒有服務也有替代做法 |
| Google Colab 運算單元＋Colab CLI | H3 動畫 | `uv tool install google-colab-cli`，`colab usage` 登入一次 |
| MiniMax H3 權重、DMAD 加速 LoRA、Veda 稀疏注意力權重 | H3 動畫 | 在 Colab 機器上自動從 Hugging Face 下載，清單在 `mv/tools/colab/setup/downloads*.json`，含 SHA-256 |
| ComfyUI v0.40.0、Veda-on-ComfyUI 節點 | H3 動畫 | 在 Colab 機器上由 `mv/tools/colab/cloud/vm/setup_h3.py` 自動 git clone（固定版本） |
| 一個看得懂圖的稽核代理（例如 codex） | 驗收 | 照 `mv/tools/h3_audit_prompt.txt` 的清單看圖 |
| Noto Sans CJK TC（Black） | 字幕重點詞、縮圖字 | 系統字型套件（例如 `fonts-noto-cjk`） |

注意：MiniMax H3 的授權排除美國、歐盟、英國、南韓。Colab 的 G4 機器常開在這些地區，`colab_h3.py` 開機時會印出機房位置並提醒，不會擋，要不要用自己判斷。

## 檔案地圖

| 檔案 | 是什麼 | 換歌換角色要改嗎 |
| --- | --- | --- |
| `audio/<歌>.mp3`、`tracks.json` | 歌曲與官方歌詞 | 要 |
| `mv/lyrics.lrc` | MV 專用字幕時間軸（口白拆短句，空白行＝收字幕） | 要 |
| `mv/style-lock.txt`、`mv/style-lock-bg.txt` | 每張首幀提示詞前面固定接的畫風與角色規格；背景版沒有人 | 要 |
| `mv/style-lock-subtitles.txt` | 字幕規格，不接進產圖提示詞 | 視需要 |
| `mv/refs/turnaround.webp`、`mv/refs/rig-front.png` | 角色三視圖、正面半身，產圖必帶的參考圖 | 要 |
| `mv/anime-plan.md`、`mv/anime-reference.md` | 設計文件：情緒線、母題、編舞、逐鏡表、驗收規則；參考作品拆解 | 要（照同樣格式寫新的） |
| `mv/storyboard.json` | `v3_frames`：每張首幀的 id 與英文提示詞；`end_card` 片尾卡時間 | 要 |
| `mv/tools/timeline_v3.py` → `mv/timeline_v3.json` | 逐鏡時間軸：`h3(...)` 每一鏡、`SING_ALT` 唱歌分段、`CUT` 取段起點與倍速 | 要 |
| `mv/anime_shots.json` | 少數要手寫動作描述、種子的 H3 鏡（其餘由時間軸自動產生） | 視需要 |
| `mv/v3.html`、`mv/v3.js`、`mv/v3.css`、`mv/build_v3.py` | 合成頁與它讀的資料 | 通常不用，特效與配色在 v3.js |
| `mv/tools/colab/` | Colab 上跑 H3 的程式（MIT，授權見該資料夾 `LICENSE`） | 不用 |

## 步驟 0：環境

```bash
git clone https://github.com/yazelin/glitch-music && cd glitch-music
sudo apt install ffmpeg fonts-noto-cjk python3-venv nodejs npm     # Debian／Ubuntu；ffmpeg 要有 libx264
python3 -m venv .venv-mv && source .venv-mv/bin/activate            # 之後所有 python3 都是這個環境
pip install pillow demucs librosa soundfile
cd mv && npm install && npx playwright install --with-deps chromium && cd ..
curl -LsSf https://astral.sh/uv/install.sh | sh                     # 已經有 uv 就跳過
uv tool install google-colab-cli && colab usage                     # 第一次會要你在瀏覽器登入，最後印出 Current balance
```

`colab` 裝在 `~/.local/bin`，不在 `PATH` 上就補進去。整個流程都在同一個 shell 裡做（`source .venv-mv/bin/activate` 之後），`contact.cjs` 會呼叫 `python3` 拼總覽圖，用的也是這個環境。字型不在預設位置時，用環境變數 `FONT`（一般字重）、`FONT_BLACK`（最粗字重）指定 .ttc 路徑。

驗收：`python3 -c "import PIL, demucs, librosa"` 不報錯；`ffmpeg -version | grep -o libx264`、`node -v`、`colab usage` 都有輸出；`ls /usr/share/fonts/opentype/noto/NotoSansCJK-{Regular,Black}.ttc` 兩個都在。

## 步驟 1：人聲、拍點、逐字時間

```bash
python3 -m demucs --two-stems=vocals -n htdemucs -o mv/build/sep audio/glitch-4kb.mp3
#   → mv/build/sep/htdemucs/glitch-4kb/vocals.wav（h3_specs.py 預設讀這裡，換歌用環境變數 VOCALS 指定）
python3 mv/tools/beats.py audio/glitch-4kb.mp3 mv/build/sep/htdemucs/glitch-4kb/vocals.wav    # → mv/build/beats.json
ffmpeg -i audio/glitch-4kb.mp3 -ar 16000 -ac 1 mv/build/song16k.wav
whisper-cli -m ggml-large-v3-turbo.bin -f mv/build/song16k.wav -l zh --max-len 1 -oj -of mv/build/words
python3 mv/tools/asr_words.py mv/build/words.json                                              # → mv/asr_words.json
```

- 嘴型、唱歌鏡都只該跟人聲走，原曲是混音，所以先分人聲。
- 拍點檔每一拍附 0～1 的強度，合成時特效依強度調輕重，切點對拍。
- whisper 辨識歌聲錯字很多沒關係，`karaoke.py` 只取時間，字一律用 `lyrics.lrc`。

字幕時間軸 `mv/lyrics.lrc`（合成頁的字幕全部讀這份）：

```bash
python3 scripts/align_lrc.py mv/build/words.json > mv/build/draft.lrc   # 歌詞讀 tracks.json 第一首（新歌放第一首，或暫時調順序）
```

草稿是一行一句；stderr 印出每行對到的字數比例，標 `!!` 或 `?.` 的行時間不可靠，要自己聽過再改。再手動整理成 MV 用的版本存成 `mv/lyrics.lrc`：時間格式 `[分:秒.百分秒]`；口白、長句拆成短句；某個時間點要收掉字幕就寫一行只有時間戳的空白行。`align_lrc.py` 把每句提前 0.25 秒，`karaoke.py` 把逐字時間提前 0.15 秒，兩個常數各管各的，看成片時字幕若整體早或晚，調這兩個數。

驗收：`mv/build/beats.json` 的拍數約等於「歌長 × BPM ÷ 60」，拍點是空的就是 librosa 沒抓到節奏，換一個混音版本或手動寫拍點；`mv/asr_words.json` 每筆起訖都不是 0；隨機挑三句，用 `ffplay -ss <秒> audio/<歌>.mp3` 聽，跟 `lyrics.lrc` 時間對得上。

## 步驟 2：設計（意境、母題、編舞、逐鏡表）

照 `mv/anime-plan.md` 的格式寫新的設計文件，順序如下：

1. 段落表：段落、秒數、角色狀態、光與色、鏡頭語言。光、色、鏡頭速度都從情緒推出來。主歌和橋段故意放慢，副歌才顯得爆發；全片最安靜的地方接最亮的地方。
2. 3～5 條貫穿全片的視覺母題，每段的用途要變。
3. 拆 5～10 支同類參考作品（記開場、平均鏡長、光色與字、高潮，附秒數），萃取成十幾條手法並編號（`anime-reference.md`）。
4. 副歌招牌舞：每句一個手勢、手勢對準歌詞的字，三段副歌用同一套，各換一個場景，最後一段動作加大、切得更快。每個動作 1.5～3 秒一段 H3。
5. 先避開模型畫不好的動作：雙手圍成框、兩手交疊、轉一整圈露出背面。格莉奇 MV 這三種都重做過。
6. 每個舞蹈動作的描述後面加一句全身律動（肩膀和臀部左右擺、膝蓋輕彈），不然只有手在動。

然後把逐鏡表寫進 `mv/tools/timeline_v3.py`：

- `h3(id, t0, t1, 首幀id, 動作描述(英文), zone, tx, sec, sing=..., speed=..., cam=...)`：一鏡一行。`zone` 是字幕區（bottom、top、left、right、big），`tx` 是進場轉場（fade、pixel、glitch、cut），`sec` 是段落（決定字幕配色）。
- 看得清臉、正在唱的鏡頭用 `sing=True`（或寫進 `SING_ALT` 的唱歌分段），長鏡切兩段，相鄰兩段的景別、角度、背景角落錯開。
- 新 MV 全部用 `h3()`。`rig()` 與 `SING_ALT` 是 v1～v4 骨架鏡的遺留：`SING_ALT` 只有在它底下的唱歌分段全部選好時才會取代某個 `rig()` 鏡，沒有骨架鏡時它什麼都不做。長的唱段直接寫成幾筆 `h3(..., sing=True)`。
- 首幀 id 以 `d` 開頭代表「舞蹈共用片段」：同一張 `d*` 首幀只生一組 H3，多個鏡頭輪流取不同段落。其他首幀的 id 不要用 `d` 開頭。
- 把 `timeline_v3.py` 裡格莉奇的鏡頭全部換成自己的，`LINES`、`chorus()`、`dance()`、`CUT`、`EARLY` 也都是這首歌專用的。
- `CUT = {鏡id: (起點秒, 倍速)}`：H3 片段約 4.5 秒、鏡頭常只有 2 秒，非舞蹈鏡要指定從片段哪一秒開始取，讓關鍵動作真的入鏡，倍速最多約 1.5。舞蹈鏡和唱歌鏡從頭取。

```bash
python3 mv/tools/timeline_v3.py        # → mv/timeline_v3.json
```

`mv/storyboard.json` 最少要有這些欄位（`shots`、`backgrounds` 是 v1、v2 的資料，新 MV 可以省略）：

```json
{"audio": "../audio/<歌>.mp3", "title": "<歌名>", "end_card": {"t": <片尾卡出現的秒數>},
 "v3_frames": [{"id": "o1", "prompt": "<英文提示詞>"}, {"id": "bg1", "prompt": "…", "character": false}]}
```

`mv/anime_shots.json` 沒有手寫鏡就寫 `{"shots": []}`；有的話，同 id 的手寫版優先，時間軸只會把它的長度拉長。

驗收：`python3 mv/tools/timeline_v3.py` 不報錯（它會檢查每鏡 t0 等於上一鏡 t1）；最後一鏡到歌尾；每個 `frame` 在 `v3_frames` 都有對應 id：

```bash
python3 -c "import json;t=json.load(open('mv/timeline_v3.json'));f={x['id'] for x in json.load(open('mv/storyboard.json'))['v3_frames']};print('缺首幀定義', sorted({s['frame'] for s in t['shots'] if s['kind']=='h3'}-f))"
```

## 步驟 3：畫風鎖定

寫 `mv/style-lock.txt`，每張首幀的提示詞前面都固定接它：

- 角色規格逐項寫。不對稱的特徵寫畫面方位（「畫面左側的臉頰」），不要寫角色的左右，模型常弄反。
- 頭身比寫數字，從三視圖量（格莉奇是約 6.3 頭身、腿約佔一半、手臂垂下到裙襬）。只寫「可愛」會被畫成大頭短腿。
- 畫面上唯一允許的字寫清楚（格莉奇是胸口的 ERROR 牌），其他招牌、螢幕一律畫圖形。
- 構圖：主要動作放中間、下方五分之一留給字幕、構圖得體。
- 背景另一份 `style-lock-bg.txt`。字幕規格另一份檔，不接進產圖提示詞，免得模型在圖裡畫字。

## 步驟 4：首幀

每個 H3 鏡先畫一張 1536×1024 的首幀，提示詞寫在 `storyboard.json` 的 `v3_frames`（`id`、`prompt`，可選 `pose_ref`、`character: false`）。

有產圖服務時：

```bash
export CODEX_IMAGE_URL=https://<你的產圖服務>      # 服務規格見 mv/tools/gen11.py 開頭
export CODEX_IMAGE_KEY=<金鑰>
python3 mv/tools/gen11.py o1 s01 s02 --parallel 3   # id 是 v3_frames 的 id（時間軸 frame 欄）→ mv/art/raw/<id>.png 與 <id>.json
python3 mv/tools/gen11.py s05 --take b              # 重產另一版 → mv/art/raw/s05-b.png；選哪版寫在 v3_frames 該項的 take 欄
```

格莉奇 MV 用的是作者自架的 codex-image 服務（用 ChatGPT 帳號額度畫圖，帶參考圖）。沒有同規格的服務時：

```bash
python3 mv/tools/gen11.py o1 s01 --dry-run          # → mv/art/raw/<id>.prompt.json：完整提示詞、參考圖路徑、要存成的檔名
```

`pose_ref` 指的檔案不在 repo 裡（見下方規則），沒有就把該項的 `pose_ref` 拿掉。把 `prompt` 與兩張參考圖（`mv/refs/turnaround.webp`、`mv/refs/rig-front.png`）交給任何能帶參考圖的產圖工具（例如 Codex CLI 的內建產圖、Gemini、ChatGPT 網頁），成品存成 `save_as` 指定的 `mv/art/raw/<id>.png`（1536×1024）。後面的步驟只讀這個檔，不在乎是誰畫的。

規則：

- 參考圖一律帶三視圖與正面半身（臉以正面半身為準）。手勢難擺時，可加一張無臉人台的姿勢線稿（`pose_ref`，放 `mv/art/raw/poses/`，多數姿勢圖庫禁止再散布，只能本機參考）。
- 重產一律從提示詞重產，輸出成新版本號，不拿上一版疊改。
- 唱歌鏡的首幀畫近景或腰上景、開口笑著唱、看鏡頭。胸牌這類字在全身景很容易寫錯，改腰上景把字放大，或換成字不入鏡的角度。
- 動作太晚才發生的鏡頭，首幀直接畫成動作的起始姿勢。
- 首幀 1536×1024 會被置中裁成 H3 的 1344×768，也會被裁成 16:9 給合成頁用；重要的東西不要放在最外圈。

換角色時，產圖之外還有兩處寫著格莉奇，要一起改：`mv/tools/h3_specs.py` 的 `STYLE`、`GLITCH`（角色描述）、`COMMON`（限制）、工單裡的 `voice` 與 subject 的 `key`；`mv/tools/h3_audit_prompt.txt` 的正典清單。三處跟 `style-lock.txt` 寫同一套角色規格。`v3_frames` 裡標 `character: false` 的首幀（空景），H3 工單會自動不帶角色描述與角色限制。

驗收（每張都做，不合格就重產）：放大逐項對 `style-lock.txt`：不對稱特徵的方位、配件數量、唯一的字拼對、頭身比、臉跟正面半身是同一個人、每隻看得見的手逐根數到五根、構圖得體。

## 步驟 5：H3 動畫（Colab）

```bash
# 先確認時間軸用到的首幀原圖都在（讀 mv/art/raw/<frame>.png，有 take 欄就讀 <frame>-<take>.png）
python3 -c "
import json,pathlib;t=json.load(open('mv/timeline_v3.json'));F={x['id']:x for x in json.load(open('mv/storyboard.json'))['v3_frames']}
m=[s['frame'] for s in t['shots'] if s['kind']=='h3' and not pathlib.Path('mv/art/raw/%s%s.png'%(s['frame'],'-'+F[s['frame']]['take'] if F.get(s['frame'],{}).get('take') else '')).exists()]
print('缺原圖', sorted(set(m)))"
SEEDS=41,42 python3 mv/tools/h3_specs.py batch1 all          # all＝時間軸全部 H3 鏡＋anime_shots.json 裡非 t_ 開頭的手寫鏡
SEEDS=41,42,43,44 python3 mv/tools/h3_specs.py fixA A01 B05   # 指定鏡 id（舞蹈鏡用首幀 id）→ mv/h3/<鍵>_s<種子>/{spec.json, first.png, audio.wav}，清單 mv/h3/fixA.txt
SESSION=h3mvA bash mv/tools/run_h3_mv.sh mv/h3/fixA.txt                # → 每個資料夾多出 clip.mp4；log 在 mv/h3/fixA.log
```

- `h3_specs.py` 從 `timeline_v3.json`（與 `anime_shots.json`）組工單：畫風、角色描述、動作、鏡頭、1344×768、24fps、14 步、非草稿。舞蹈鏡用首幀 id 當鍵（同一張舞蹈首幀只生一組，副歌重複時取不同段落），其他鏡用鏡 id。
- 唱歌鏡（`sing`）會把人聲從鏡頭開始前 0.1 秒切一段寫成 `audio.wav` 一起送上去，H3 生成的嘴型就跟著唱。
- 種子：一般鏡 2 個、舞蹈鏡 3 個；稽核後要重跑的鏡 4 個。
- `run_h3_mv.sh` 依序試 G4、H100、A100、L4，開到哪台就整批在那台跑；全部分不到就隔 10 分鐘再輪，最多 `ROUNDS` 輪（預設 6）。不管成功、失敗、中斷都會關機，log 記開始與結束的運算單元餘額。
- 片段長度由時間軸算：取段起點（`CUT` 的第一個數）＋鏡長 × 倍速＋0.6 秒，最少 4 秒。
- 同一個帳號同時最多開兩台；兩批並行時 `SESSION` 要不同名。
- Colab 機器要從 Hugging Face 下載約 55 GB 權重（6 個檔），開機後裝機這段照樣計費。2026-12-13 用這個 repo 實測一段：A100 每小時 9.59 單元，裝機 301 秒、生成一段 4.5 秒片段 347 秒，從開機到關機共花 1.50 單元。權重是公開的不用金鑰；遇到限流，在 `mv/tools/colab/cloud/vm/setup_h3.py` 執行下載前設 `HF_TOKEN` 環境變數再重跑。下載紀錄在 log 裡。
- 重跑同一個鍵與種子前，先刪掉舊的 `mv/h3/<鍵>_s<種子>/clip.mp4`，不然 log 的「成品 N / N」會把舊檔算進去。
- 費用參考：格莉奇 MV A100 一批 53 段約 4.2 小時、L4 一批 28 段約 4.8 小時；全片從 536.40 用到 246.32 單元。

驗收：log 最後是 `[結束] … 成品 N / N（batch 結束碼 0）`、`[關機] 完成` 且 `Active assignments: 0`（腳本會再查一次 `colab sessions`，session 還在就印 `[關機] 失敗`，這時手動 `colab stop`）；腳本結束碼 0 代表全部成功；每個 `mv/h3/<鍵>_s<種子>/clip.mp4` 存在。開機沒成功時先 `colab sessions` 確認沒有殘留機器。

## 步驟 6：稽核與挑片

每段 H3 都要過清單，判重生的就換種子或改首幀重跑，不在壞掉的片段上修。

```bash
bash mv/tools/h3_audit.sh /tmp/audit A01_s41 A01_s42          # 每秒 3 格全解析度抽格
python3 mv/tools/sing_audit.py /tmp/sing B01_s11               # 唱歌鏡：每秒 6 格，檔名標「唱／停」，附 lyrics.txt
```

把抽格資料夾和 `mv/tools/h3_audit_prompt.txt`（把 `{DIR}` 換成資料夾）交給看圖的稽核代理，例如 `codex exec "$(sed "s#{DIR}#/tmp/audit#" mv/tools/h3_audit_prompt.txt)" < /dev/null`。它會輸出「有問題的格」和「每段過／小瑕疵／重生」兩張表。清單重點：

- 每隻手逐根數到五指（比心、比 V、比槍最容易多一根）。只抽頭中尾三格會漏，要每秒 3 格全數。
- 臉頰標記方位、唯一的字拼對、天線、背帶、頭身比、臉沒有變成另一個人。
- 動作自然、關鍵動作有入鏡；唱歌鏡：該唱時有開口、該停時有閉上。
- 構圖得體的判準要先跟作者對過。格莉奇 MV 的判準：她裙下有穿安全褲，安全褲或裙底入鏡只記錄、不判重生；只擋刻意低角度拍裙底。
- 同一個動作重生幾輪都出同一種錯，就換動作（雙手取景框換成捏檔案圖示＋比 V，轉一圈換成面向鏡頭踮腳）。

選定：

```bash
bash mv/tools/take_clip.sh A01 44            # → mv/clips/A01.mp4（全關鍵格、無聲），並記到 mv/clips/picks.txt
```

## 步驟 7：合成資料與取段檢查

```bash
python3 mv/build_v3.py                       # → mv/build/data3.js；首幀轉 mv/art/<id>.webp；某骨架鏡的唱歌分段全選好才整鏡換成唱歌鏡
python3 mv/tools/cut_table.py /tmp/cut       # 每鏡用到片段的哪一段（起點、倍速、占比），頭中尾三格拼圖＋table.md
FPS=4 python3 mv/tools/used_windows.py /tmp/used A01 B05   # 只抽成片實際用到的時段，再交稽核代理看一次
```

驗收：`build_v3.py` 印出的「有 H3 片段」數等於 H3 鏡數；`cut_table` 每鏡的關鍵動作都落在用到的時段裡。

## 步驟 8：出片

```bash
python3 -m http.server 8792 &                                         # repo 根目錄；8792 被占用就換埠號，並設 BASE=http://localhost:<埠號>
PAGE=v3.html OUT=mv/my-mv.mp4 node mv/tools/render.cjs                # 整首約 30 分鐘；1920×1080、30fps、H.264＋AAC；音訊讀 storyboard.json 的 audio（或環境變數 AUDIO）
PAGE=v3.html OUT=mv/preview.mp4 node mv/tools/render.cjs 28 40        # 只出 28～40 秒預覽
```

- 合成頁 `v3.html` 的 `renderAt(t)` 畫出時間 t 那一格：H3 片段（依時間取最接近的格，24fps 對 30fps）、卡拉 OK 字幕、特效。逐格截圖直接送 ffmpeg，影格不落地。
- 音訊直接用原曲轉 AAC，不做任何濾波。
- 光敏安全：全畫面閃光每秒最多 3 次，超過的自動降成局部效果；字幕永遠在最上層。
- 已知的坑：本機伺服器不支援 Range 時，影片 seek 會一直跳回第 0 格，整支成片的動畫都變成靜止圖而且不報錯（格莉奇 MV 的 v3 就是這樣）。`v3.js` 已改成先 fetch 成 blob URL 再 seek、seek 後檢查時間，`render.cjs` 遇到頁面錯誤以非 0 結束。

驗收（每次出片都做）：

- `render.cjs` 結束碼不是 0 就是失敗（頁面錯誤或 ffmpeg 出錯）。成功後 `ffprobe` 看成片有影像軌與音軌、長度等於歌長。
- 抽 5 個以上時間點，成片那一格跟 `mv/clips/<鍵>.mp4` 同一時刻並排比，確認畫面真的在動、取到的是對的段落。對應公式：成片第 t 秒 → 片段第 `(t - 鏡頭t0) × 倍速 + 0.05 + off` 秒（`off` 在 `mv/build/data3.js` 每鏡的欄位裡）；預覽片的 0 秒是預覽起點。
- 光敏：合成頁只管得到自己加的特效，H3 片段本身的閃動要看成片。用 `ffmpeg -i <成片> -vf signalstats,metadata=print:key=lavfi.signalstats.YAVG -f null -` 看每格平均亮度，找一秒內亮暗大幅來回超過 3 次的地方。
- 總覽圖：`PAGE=v3.html node mv/tools/contact.cjs mv/contact-sheet.webp`，一眼看每鏡有沒有錯。
- 從頭看一次，對照逐鏡表逐鏡打勾。

## 步驟 9：縮圖與上傳資料

```bash
THUMB_L1=格莉奇 THUMB_L2=4KB python3 mv/tools/thumbnail.py s26   # 底圖讀 mv/art/<id>.webp（build_v3.py 產的）→ mv/thumbnail.jpg；字用字型排，不讓模型畫
```

YouTube 標題、說明、標籤照 `mv/youtube.md` 的格式寫。上傳前要作者點頭。

## 換歌、換角色要改的地方（一次列完）

下面這些寫的是〈格莉奇 4KB〉的內容，做新的 MV 要逐項換掉：

| 位置 | 內容 |
| --- | --- |
| `mv/storyboard.json` | `audio`、`title`、`end_card.t`、`v3_frames` |
| `mv/v3.html` 第 5、37～39 行 | 頁面標題、片頭卡副標、角標（歌名與作者）、片尾卡文字與網址 |
| `mv/v3.js` 的 `grade()` | 段落調色的秒數（橋段降飽和、最後副歌暖金） |
| `mv/v3.js` 白光炸開那段（`153.0`） | 最後副歌開場的全畫面白閃秒數 |
| `mv/v3.js` 的 `PAL`、`KEYS` | 各段字幕配色；字幕重點詞（放大、換字型的詞） |
| `mv/v3.js` 的 `capacity()` 與片頭亂碼 `name` | 容量條 HUD 的秒數、片頭亂碼拼出的歌名 |
| `mv/build_v3.py` | 爆閃詞（`逼——嗶`）、`RIGSEG`、`THEMES` 的背景（只有骨架鏡用到） |
| `mv/tools/timeline_v3.py` | 全部鏡頭、`CUT`、`EARLY` |
| `mv/tools/h3_specs.py`、`mv/tools/h3_audit_prompt.txt` | 角色描述與正典清單（見步驟 4） |
| `mv/tools/thumbnail.py` | `THUMB_L1`、`THUMB_L2` 與底圖 id |

改完用 `python3 -m http.server 8792` 開 `http://localhost:8792/mv/v3.html`，拖到片頭、每段副歌開頭、片尾各看一次。

## 舊版做法（v1～v4，可略過）

v1～v4 的唱歌近景用 2D 骨架逐格渲染，需要另外 clone 作者自己的 `yazelin/glitch-2d`（環境變數 `GLITCH_2D`）。工具：`vocal_env.py`（人聲音量→嘴型）、`make_mv_rig.py`（笑口、腮紅）、`v3_rig_cues.py`（表情跟句子）、`rig_render.cjs`（逐格透明 PNG）、`build.py`＋`mv.html`（v1、v2 插圖推鏡版）。v5 全部換成 H3 唱歌鏡，作者覺得更有動畫感，做新 MV 不需要這些。

## 交件前

- 成片從頭看一次，對照逐鏡表逐鏡打勾。
- 要公開素材前，掃一次有沒有金鑰、內網網址、本機路徑、帳號，以及不能再散布的參考圖：`grep -rIE "ddns|192\.168|/home/|Bearer|KEY=" <要公開的資料夾>` 應該是零筆。
