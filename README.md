# mc-oneshot

A one-take tour through 12 kinds of "template" Minecraft videos, which is itself a template: give it any music video and any player skin, and it renders the whole tour again, on the beat.

It is a parody. Everything is built by Python scripts in Blender; nothing is recorded in the game.

[![Watch the video](https://img.youtube.com/vi/DarHj0w-yhE/maxresdefault.jpg)](https://www.youtube.com/watch?v=DarHj0w-yhE)

| | | | |
|---|---|---|---|
| 01 Pixel Art | 02 Insane Commands | 03 Falling Sand Art | 04 Video in Blocks |
| 05 Note Block Cover | 06 Ice Boat Video | 07 Green Screen | 08 Physics Simulation |
| 09 Texture Pack Comparison | 10 Chat Controls | 11 Frame Stacking | 12 Building Animation |

## You need

- Blender 5.2 (tested with 5.2.6) and a graphics card with about 4 GB of memory
- Python 3.10 or newer, and `ffmpeg` + `ffprobe` on your PATH
- **Minecraft Java Edition, installed and launched once.** Textures and village buildings are read from your own copy; none are included here. Tested with 26.1.2.
- About 5 GB of free disk space per song

Only tested on Windows 11. macOS and Linux paths are in the code but have not been tried.

## Use it

```
pip install -r requirements.txt
python make.py setup
python make.py new mysong path/to/video.mp4 --skin path/to/skin.png
```

The draft appears in `out/mysong_draft.mp4`. If you like it, run `python make.py final mysong` for 1920x1080. It can be stopped and resumed.

If Blender or Minecraft is not found, copy `config.example.json` to `config.json` and fill in the paths.

- **Video:** about 2.5 minutes long or more after the starting point (faster songs need less). The tempo must be steady: live recordings and songs that change speed will drift. `--start 30` begins 30 seconds in.
- **Skin:** 64x64, old 64x32 or HD. Slim and classic arms are detected automatically; set `"skin_model": "slim"` or `"classic"` to force one.
- **Time:** a draft takes about 17 minutes on an RTX 3050 (4 GB). The final takes about 2 hours. Close other heavy programs first: the two Blender processes use about 8 GB of RAM together (`--jobs 1` uses half, but is slower).

## Tweak a song

Edit `songs/mysong/song.json`, then run `python make.py build mysong` and `python make.py draft mysong`.

| Key | Meaning |
|---|---|
| `bpm`, `first` | tempo, and the time in seconds of the first downbeat used |
| `mel` | note block melody: `[quarter-beat since power-on, pitch 0-24]`. The automatic one is only a rough guess |
| `roots` | bass note for every two beats |
| `duck` | how loud the song stays during the note block station (0-1) |
| `focus` | where to crop close-ups, `[x, y]` from 0 to 1 |

## How it stays on the beat

The scene is always built on one fixed grid of 113.64 BPM. For another song, the same frames are played at 30 × (new BPM / 113.64) frames per second, while the video on the screens is sampled at its real speed. That is why the output has an unusual frame rate.

## Rights

- Not an official Minecraft product. Not approved by or associated with Mojang or Microsoft.
- Do not commit or share the `assets/textures` folder, the `.blend` files or anything in `songs/`: they contain game textures and your video.
- You need the rights to the video, music and skin you use.
- The cathedral in station 12 is from [Moog's Voyager Structures](https://modrinth.com/mod/moogs-voyager-structures) by FinnDog (LGPL-3.0). Please credit it in your video.
- Letters are from GNU Unifont (SIL OFL 1.1).
- Note block sounds are synthesised, not taken from the game.

## License

The code is licensed under the GNU General Public License v3.0, see [LICENSE](LICENSE). Copyright (C) 2026 the mc-oneshot contributors.
Third-party files keep their own licenses, listed next to them in `assets/`.

## 中文說明

用 Blender 和 Python 做的 Minecraft「模板影片」一鏡到底，本身也是模板：換一支影片和 skin 就能重新產生一次，並自動對拍。[觀看影片](https://www.youtube.com/watch?v=DarHj0w-yhE)

```
pip install -r requirements.txt
python make.py setup
python make.py new 歌名 影片.mp4 --skin skin.png
```

歌名只能用英文、數字、`_`、`-`。貼圖和村莊建築會從你自己安裝的 Minecraft Java 版讀取，repo 裡不附。請確認你有權使用影片、音樂和 skin。

程式碼採 GPL-3.0 授權：可以使用、修改、散布，但散布修改版時也要用同樣的授權開源。
