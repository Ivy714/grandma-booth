# 新增相框

一個相框 = **一張 PNG（相片視窗是透明的）+ 一個同名 JSON（視窗座標）**。
加相框不需要改任何程式，只要三步：

## 1. 做 PNG

- 格式 PNG，**視窗要真的透明**（不是白色或米色填滿），其他地方不透明。
- 視窗可以是不同大小，但請由上到下排列；視窗數 = 一次要拍幾張。
- 放進 `assets/frames/`，例如 `frame_xxx.png`。
- 相框外圍如果有透明的留白（碰到圖片邊緣），不會被當成視窗。

## 2. 產生 JSON

```bash
pip install -r requirements-dev.txt
python tools/make_frame_json.py assets/frames/frame_xxx.png
```

會偵測所有透明視窗，寫出 `frame_xxx.json`：

```json
{
  "size": [591, 1772],
  "windows": [[80, 254, 423, 241], ...],
  "text_boxes": {"result": [250, 1688, 330, 40], "date": [250, 1732, 330, 34]},
  "text_color": [84, 52, 140]
}
```

- `windows`：自動偵測，格式 `[x, y, 寬, 高]`。
- `text_boxes`（選填）：自己填。`result` 放「第 N 關陣亡｜阿嬤」，`date` 放日期。
  相框沒有空白處可以放字，就留空，程式不會寫字。重新執行工具時，已填的內容不會被覆蓋。
- `text_color`（選填）：文字顏色 `[R, G, B]`。

## 3. 註冊

在 `config.py` 加一行：

```python
FRAMES = {
    "default": "frame_default",
    "math": "frame_math",
    "xxx": "frame_xxx",        # 新增
}
```

再決定哪個合照對象用它（同樣在 `config.py`）：

```python
PARTNERS = {
    "grandma": {"name": "阿嬤", "frame": "xxx", "icon": "grandma"},
    ...
}
```

## 看效果

```bash
python tools/make_sample_card.py xxx      # 用假照片合成一張，輸出在 cards/sample_xxx.jpg
python -m unittest discover -s tests      # 確認每個相框都能合成
```

## 注意事項

- 相機預覽會依「第一個視窗」的比例裁切，讓預覽看到的 = 卡片上看到的。
  所以**四個視窗的比例最好接近**；差很多的話，其他視窗會自動置中裁切，但可能切掉頭。
- 相框素材請自己畫，或使用可自由使用的素材，並記錄在 `docs/assets-license.md`。
