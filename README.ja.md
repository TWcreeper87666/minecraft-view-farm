# Minecraft View Farm

[中文](README.md) | [English](README.en.md) | **日本語** | [한국어](README.ko.md)

## 紹介
- 12 種類の Minecraft「テンプレ動画」をワンカットで巡ります。
- この動画自体もテンプレートです。動画か曲を 1 つ入れるだけで、拍に合わせて全編を作り直します。スキンも変えられます。
- これは風刺作品です。すべて Blender と Python で作っていて、ゲーム内の録画は使っていません。

[![動画を見る](https://img.youtube.com/vi/DarHj0w-yhE/maxresdefault.jpg)](https://www.youtube.com/watch?v=DarHj0w-yhE)

| | | | |
|---|---|---|---|
| 01 ピクセルアート | 02 ヤバすぎコマンド | 03 落下する砂アート | 04 ブロックで動画再生 |
| 05 音符ブロックで演奏してみた | 06 氷ボート動画 | 07 グリーンバック | 08 物理シミュレーション |
| 09 テクスチャパック比較 | 10 コメントでゲームを操作 | 11 フレーム積み重ね | 12 建築アニメーション |

## 使い方（Windows）

1. ダウンロード：上の緑色の **Code** → **Download ZIP** を押して、解凍します。
2. **`start.bat`** をダブルクリックします。
3. 動画か音楽のファイルをウィンドウにドラッグして、Enter を押します。

これだけで始まります。初回は足りないものをインストールし（先に確認します）、素材を準備します。下書きができると自動で開き、1080p の完成版を作るか聞かれます。ウィンドウの案内は英語で表示されます。

- **スキンを変える**：途中で聞かれるので、`.png` をドラッグします。変えない場合はそのまま Enter を押します。
- **音楽だけの場合**：画面にはジャケット画像を使います。なければ音楽のスペクトラムを表示します。
- **縦型ショート**：途中で作るかどうか聞かれます。1080x1920、約 1 分で、7 か所だけを回ります（ピクセルアート、落下する砂アート、ブロックで動画再生、音符ブロックで演奏してみた、氷ボート動画、コメントでゲームを操作、建築アニメーション）。
- **途中で閉じた場合**：同じファイルをもう一度ドラッグしてください。できあがった 1080p のフレームは残っているので、続きから再開できます。

### 必要なもの
- **Minecraft Java 版（インストールして、一度起動しておくこと）。** テクスチャと村の建物は自分のゲームから読み込みます。ここには含まれていません。26.1.2 で確認済みです。
- グラフィックメモリ約 4 GB、メモリ 16 GB、空き容量約 6 GB
- Blender 5.2 以上（5.2.6 で確認）、Python 3.10–3.12、ffmpeg。足りないものは `start.bat` が確認してからインストールします。

### 注意点
- **長さ**：約 2 分半以上必要です。テンポの速い曲なら、もう少し短くても使えます。
- **ショートの長さ**：75 秒以上の曲が必要です。113 BPM より遅い曲は 60 秒を超えます。1 分を超え、Content ID の申し立てがあるショートは、YouTube でブロックされます（[ヘルプ](https://support.google.com/youtube/answer/15424877?hl=ja)）。
- **テンポ**：最初から最後まで一定の曲を使ってください。ライブ音源やテンポが変わる曲は、だんだん拍がずれます。
- **時間**：RTX 3050（4 GB）で、下書きは約 20 分、1080p は約 2 時間です。ショートは下書きが約 10 分、1080x1920 が約 30 分です。空きメモリが 10 GB 未満だと Blender を 1 つしか起動しないため、遅くなります。メモリを多く使うソフトは先に閉じておくのがおすすめです。

## コマンドで使う

確認したのは Windows 11 だけです。macOS と Linux のパスも書いてありますが、試していません。

```
pip install -r requirements.txt
python make.py setup
python make.py new mysong video.mp4 --skin skin.png
python make.py final mysong
```

- 曲名（`mysong`）に使えるのは英数字、`_`、`-` だけです。動画は `out/` に出力されます。
- `--shorts` を付けると縦型になります。毎回付けてください。例：`python make.py new mysong video.mp4 --shorts`、`python make.py final mysong --shorts`
- 横型を作ったあと、同じ `song.json` で縦型を作る場合：`python make.py build mysong --shorts`、続けて `python make.py draft mysong --shorts`
- `--start 30` は 30 秒の位置から始めます。`--jobs 1` は Blender を 1 つだけ使います。
- Blender や Minecraft が見つからない場合は、`config.example.json` を `config.json` にコピーして、パスを書いてください。
- スキンは 64x64、旧形式の 64x32、HD に対応しています。腕の太さは自動で判定します。指定する場合は、`song.json` に `"skin_model": "slim"` か `"classic"` と書きます。

## 微調整

`songs/mysong/song.json` を編集して、`python make.py build mysong` と `python make.py draft mysong` を実行します。

| 設定 | 意味 |
|---|---|
| `bpm`、`first` | テンポと、最初の小節が始まる秒数 |
| `mel` | 音符ブロックのメロディー：`[動き始めてから何個目の 1/4 拍か, 音の高さ 0-24]`。自動で取ったものはおおよそです |
| `roots` | 2 拍ごとの低音 |
| `duck` | 音符ブロックの場面で原曲をどのくらいの音量で残すか（0-1） |
| `focus` | アップにするとき画面のどこに合わせるか。`[x, y]`、0 から 1 |

## ライセンスと権利
- Minecraft の公式製品ではありません。Mojang や Microsoft の承認は受けておらず、両社とは関係ありません。
- `assets/textures`、`.blend` ファイル、`songs/` の中身はアップロードや共有をしないでください。ゲームのテクスチャとあなたの動画が入っています。
- 動画、音楽、スキンを使う権利があることを確認してください。
- 12 番目の城は FinnDog の [Moog's Voyager Structures](https://modrinth.com/mod/moogs-voyager-structures)（LGPL-3.0）のものです。動画の説明欄にクレジットを書いてください。
- 文字は GNU Unifont（SIL OFL 1.1）です。音符ブロックの音は合成したもので、ゲームの効果音ではありません。
- コードは [GPL-3.0](LICENSE) です。使用、改変、配布は自由ですが、改変版を配布するときは同じライセンスで公開する必要があります。Copyright (C) 2026 the minecraft-view-farm contributors.
