# 怪物／變身圖 AI 2 倍清晰化

即時地圖上的怪物（`assets/anim`）與變身外型（`assets/morphanim`）用這裡的工具放大成 2 倍清晰圖，
輸出到 `assets/anim2x`、`assets/morphanim2x`（WebP）。遊戲端 `index.html` 的 `KM2()` 會優先讀 2 倍圖，缺圖就退回原圖，畫面大小不變。

1. 下載權重（Real-ESRGAN 官方 GitHub release）：
   - `x4anime.pth` ← https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.2.4/RealESRGAN_x4plus_anime_6B.pth
   - `animev3.pth` ← https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesr-animevideov3.pth
2. `pip install onnx onnxruntime pillow numpy`，`python3 build.py`：不需要 PyTorch，直接把權重轉成 `rrdb.onnx`、`compact.onnx`
3. `python3 batch.py ../../assets/anim ../../assets/anim2x`（4 核心約 45–70 分鐘；已存在的會跳過）
4. `python3 towebp.py ../../assets/anim2x`：轉成 WebP（q88），刪掉 PNG

做法：RRDB 放大 4 倍再縮成 2 倍，邊緣乾淨；再把低頻顏色對回原圖（`upscale_cm`），避免動漫模型把顏色變暗。
新增怪物時只要對該資料夾重跑 3、4 步。
