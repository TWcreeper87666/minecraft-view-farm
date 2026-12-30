# Minecraft View Farm

[中文](README.md) | **English** | [日本語](README.ja.md) | [한국어](README.ko.md)

A one-take tour through 12 kinds of "template" Minecraft videos, which is itself a template: give it any video or song and any player skin, and it renders the whole tour again, on the beat.

It is a parody. Everything is built by Python scripts in Blender; nothing is recorded in the game.

[![Watch the video](https://img.youtube.com/vi/DarHj0w-yhE/maxresdefault.jpg)](https://www.youtube.com/watch?v=DarHj0w-yhE)

| | | | |
|---|---|---|---|
| 01 Pixel Art | 02 Insane Commands | 03 Falling Sand Art | 04 Video in Blocks |
| 05 Note Block Cover | 06 Ice Boat Video | 07 Green Screen | 08 Physics Simulation |
| 09 Texture Pack Comparison | 10 Chat Controls | 11 Frame Stacking | 12 Building Animation |

## Use it (Windows)

1. Download this project: green **Code** button → **Download ZIP**, then unzip it.
2. Double-click **`start.bat`**.
3. Drag a video or music file into the window and press Enter.

That is all. The first run installs what it needs (it asks first) and prepares the assets. When the draft is done it opens, and you are asked whether to render the 1080p version.

- **Your own skin:** you are asked for it; drag in the `.png`, or press Enter to skip.
- **Music only:** the screens show the cover art, or a spectrum if there is none.
- **Continue later:** drop the same file again. Finished 1080p frames are kept.
- **Vertical Shorts:** you are asked whether to make one. 1080x1920, about 1 minute, 7 stations (Pixel Art, Falling Sand Art, Video in Blocks, Note Block Cover, Ice Boat Video, Chat Controls, Building Animation).

### You need

- **Minecraft Java Edition, installed and launched once.** Textures and village buildings are read from your own copy; none are included here. Tested with 26.1.2.
- A graphics card with about 4 GB of memory, 16 GB of RAM and about 6 GB of free disk space
- Blender 5.2 or newer (tested with 5.2.6), Python 3.10 - 3.12 and ffmpeg. `start.bat` offers to install the ones that are missing.

### Good to know

- **Length:** about 2.5 minutes or more (faster songs need less).
- **Length of a Short:** the song must be about 75 seconds or longer. Songs below 113 BPM give more than 60 seconds, and YouTube blocks Shorts over one minute that have a Content ID claim ([help page](https://support.google.com/youtube/answer/15424877?hl=en)).
- **Tempo:** must be steady. Live recordings and songs that change speed will drift.
- **Time:** on an RTX 3050 (4 GB) a draft takes about 20 minutes and the 1080p version about 2 hours. A Short takes about 10 minutes for the draft and 30 minutes for 1080x1920. With less than 10 GB of free RAM only one Blender runs, which is slower: close other heavy programs first.

## Command line

Only tested on Windows 11. macOS and Linux paths are in the code but have not been tried.

```
pip install -r requirements.txt
python make.py setup
python make.py new mysong path/to/video.mp4 --skin path/to/skin.png
python make.py final mysong
```

Add `--shorts` to `new`, `build`, `draft` or `final` for the vertical version, for example `python make.py new mysong video.mp4 --shorts`. If the wide version already exists, `python make.py build mysong --shorts` and then `draft` reuse its `song.json`.

The videos appear in `out/`. `--start 30` begins 30 seconds in, `--jobs 1` uses one Blender. If Blender or Minecraft is not found, copy `config.example.json` to `config.json` and fill in the paths.

Skins can be 64x64, old 64x32 or HD. Slim and classic arms are detected automatically; set `"skin_model": "slim"` or `"classic"` in `song.json` to force one.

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

The code is licensed under the GNU General Public License v3.0, see [LICENSE](LICENSE). Copyright (C) 2026 the minecraft-view-farm contributors.
Third-party files keep their own licenses, listed next to them in `assets/`.
