# Minecraft View Farm

**中文** | [English](README.en.md) | [日本語](README.ja.md) | [한국어](README.ko.md)

## 介紹
- 一鏡到底，走過 12 種 Minecraft「模板影片」。
- 它本身也是模板：丟一支影片或一首歌進去，就會自動對拍、重新做出一整支，還能換成你的 skin。
- 這是諷刺作品。全部用 Blender 和 Python 做出來，沒有在遊戲裡錄影。

[![觀看影片](https://img.youtube.com/vi/DarHj0w-yhE/maxresdefault.jpg)](https://www.youtube.com/watch?v=DarHj0w-yhE)

| | | | |
|---|---|---|---|
| 01 像素畫 | 02 發瘋啦指令 | 03 落沙畫 | 04 像素影片 |
| 05 音階盒cover | 06 冰船影片 | 07 綠幕 | 08 物理模擬 |
| 09 材質包比較 | 10 聊天室控制遊戲 | 11 疊像素影格 | 12 建築動畫 |

## 使用方法（Windows）

1. 下載：按上面綠色的 **Code** → **Download ZIP**，然後解壓縮。
2. 雙擊 **`start.bat`**。
3. 把影片或音樂檔拖進視窗，按 Enter。

這樣就會開始跑。第一次會先安裝缺少的東西（會先問你）並準備素材。草稿做好會自動打開，再問你要不要算 1080p 正式版。

- **換 skin**：過程中會問，把 `.png` 拖進去就好；不換就直接按 Enter。
- **只有音樂**：畫面會用專輯封面，沒有封面就用音樂頻譜。
- **中途關掉**：再拖同一個檔案進去。算好的 1080p 畫面會保留，可以接著算。
- **直式 Shorts**：過程中會問要不要做。1080x1920、約 1 分鐘，只走 7 站（像素畫、落沙畫、像素影片、音階盒cover、冰船影片、聊天室控制遊戲、建築動畫）。

### 需要準備
- **Minecraft Java 版，要安裝並開啟過一次。** 貼圖和村莊建築會從你自己的遊戲讀取，這裡不附。用 26.1.2 測試過。
- 顯示卡記憶體約 4 GB、電腦記憶體 16 GB、硬碟空間約 6 GB
- Blender 5.2 以上（用 5.2.6 測試）、Python 3.10–3.12、ffmpeg。缺少的 `start.bat` 會問你要不要自動安裝。

### 注意事項
- **長度**：大約要 2 分半以上，節奏快的歌可以短一點。
- **Shorts 長度**：歌要有 75 秒以上。每分鐘 113 拍以下的歌會超過 60 秒；超過 1 分鐘又被認出版權音樂的 Shorts 會被 YouTube 封鎖（[說明](https://support.google.com/youtube/answer/15424877?hl=zh-Hant)）。
- **速度**：整首歌的速度要固定，現場演唱或會變速的歌，拍子會慢慢跑掉。
- **時間**：用 RTX 3050（4 GB）算，草稿約 20 分鐘，1080p 約 2 小時；Shorts 的草稿約 10 分鐘，1080x1920 約 30 分鐘。可用記憶體不到 10 GB 時只會開一個 Blender，會比較慢，建議先關掉其他吃記憶體的程式。

## 用指令執行

只在 Windows 11 測試過。macOS 和 Linux 有寫路徑，但沒有試過。

```
pip install -r requirements.txt
python make.py setup
python make.py new 歌名 影片.mp4 --skin skin.png
python make.py final 歌名
```

- 歌名只能用英文、數字、`_`、`-`，影片會出現在 `out/`。
- 加上 `--shorts` 就是直式版，每個指令都要加，例如 `python make.py new 歌名 影片.mp4 --shorts`、`python make.py final 歌名 --shorts`。
- 已經做過橫式版，想用同一份 `song.json` 做直式版：`python make.py build 歌名 --shorts`，再 `python make.py draft 歌名 --shorts`。
- `--start 30` 從第 30 秒開始，`--jobs 1` 只開一個 Blender。
- 找不到 Blender 或 Minecraft 時，把 `config.example.json` 複製成 `config.json`，填入路徑。
- skin 可以是 64x64、舊版 64x32 或高清，粗細手臂會自動判斷；要指定就在 `song.json` 寫 `"skin_model": "slim"` 或 `"classic"`。

## 微調

修改 `songs/歌名/song.json`，再執行 `python make.py build 歌名` 和 `python make.py draft 歌名`。

| 設定 | 意思 |
|---|---|
| `bpm`、`first` | 速度，以及第一個小節開始的秒數 |
| `mel` | 音階盒的旋律：`[通電後第幾個 1/4 拍, 音高 0-24]`，自動抓的只是大概 |
| `roots` | 每兩拍的低音 |
| `duck` | 音階盒那站原曲留多大聲（0-1） |
| `focus` | 特寫要對準畫面哪裡，`[x, y]`，0 到 1 |

## 授權與版權
- 非 Minecraft 官方產品，未經 Mojang 或 Microsoft 認可，也與它們無關。
- 不要上傳或分享 `assets/textures`、`.blend` 檔和 `songs/` 裡的東西，裡面有遊戲貼圖和你的影片。
- 請確認你有權使用影片、音樂和 skin。
- 第 12 站的城堡來自 FinnDog 的 [Moog's Voyager Structures](https://modrinth.com/mod/moogs-voyager-structures)（LGPL-3.0），請在影片說明標註。
- 文字使用 GNU Unifont（SIL OFL 1.1）。音階盒的聲音是合成的，不是遊戲音效。
- 程式碼採 [GPL-3.0](LICENSE)：可以使用、修改、散布，但散布修改版時也要用同樣的授權開源。Copyright (C) 2026 the minecraft-view-farm contributors。
