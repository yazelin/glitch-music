# mv/tools/colab：在 Google Colab 上跑 H3

MV 的動畫片段用 MiniMax H3 生成。H3 要一張大顯卡，這個資料夾的程式在本機下指令，開一台 Colab 雲端機器，裝好 ComfyUI 與 H3，把每一鏡的工單（spec）送上去生成，再把片段下載回本機。程式碼複製自一個 MIT 授權的上游專案，授權聲明見 `LICENSE`。

平常不用直接呼叫這裡的程式，用 `mv/tools/run_h3_mv.sh` 就好，它會輪試顯卡、整批生成、結束一定關機。

## 檔案

| 檔案 | 在哪裡跑 | 做什麼 |
| --- | --- | --- |
| `cloud/colab_h3.py` | 本機 | 開機、上傳、輪詢進度、下載、關機。子指令：`check`、`start`、`batch`、`keepalive`、`stop`、`status` |
| `cloud/vm/setup_h3.py` | Colab | 下載模型權重、裝 ComfyUI v0.40.0 與 Veda 節點、開 N 個 ComfyUI，印出 `SETUP_DONE` |
| `cloud/vm/run_batch.py` | Colab | 把一批工單分給各個 ComfyUI，逐鏡呼叫 `tools/h3_shot.py`，最後打包成 zip |
| `tools/h3_shot.py` | Colab | 讀一份 spec，組 H3 提示詞與 ComfyUI 工作流，生成 `clip.mp4` |
| `tools/dmad_lora_convert.py` | Colab | 把 DMAD 加速 LoRA 轉成 ComfyUI 讀得懂的格式 |
| `setup/download.py`、`setup/downloads*.json` | Colab | 依清單從 Hugging Face 下載權重並驗 SHA-256 |
| `setup/extra_model_paths.yaml` | Colab | 告訴 ComfyUI 模型放在哪 |

## 需要先準備

- Colab CLI：`uv tool install google-colab-cli`，再執行一次 `colab usage`，用有 Colab 運算單元的 Google 帳號登入。
- 本機只要 Python 3（標準函式庫）。

## 費用與注意

- G4（96 GB 顯卡）約每小時 8.9 運算單元，上游在 G4 量到一段約 42 秒。〈格莉奇 4KB〉做的時候多半分不到 G4：A100 一批 53 段跑了約 4.2 小時，L4 一批 28 段約 4.8 小時（`mv/h3/*.log`，不進 git）。
- 機器閒著也照樣扣單元，用完一定 `stop`。`run_h3_mv.sh` 不管成功、失敗或中斷都會關機。
- 開機時會印出機房所在地。MiniMax H3 的授權排除美國、歐盟、英國、南韓，G4 常常開在這些地區，程式只會提醒、不會擋，要不要用請自己判斷。
