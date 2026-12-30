# Minecraft View Farm

[中文](README.md) | [English](README.en.md) | [日本語](README.ja.md) | **한국어**

## 소개
- 12가지 마인크래프트 "템플릿 영상"을 원테이크로 돌아봅니다.
- 이 영상 자체도 템플릿입니다. 영상이나 노래를 하나 넣으면 박자에 맞춰 전체를 다시 만들어 줍니다. 스킨도 바꿀 수 있습니다.
- 풍자 작품입니다. 모두 Blender와 Python으로 만들었고, 게임 안에서 녹화한 장면은 없습니다.

[![영상 보기](https://img.youtube.com/vi/DarHj0w-yhE/maxresdefault.jpg)](https://www.youtube.com/watch?v=DarHj0w-yhE)

| | | | |
|---|---|---|---|
| 01 픽셀 아트 | 02 미친 명령어 | 03 떨어지는 모래 아트 | 04 블록으로 영상 재생 |
| 05 소리 블록 커버 | 06 얼음 보트 영상 | 07 그린 스크린 | 08 물리 시뮬레이션 |
| 09 텍스처 팩 비교 | 10 채팅으로 게임 조종 | 11 프레임 쌓기 | 12 건축 애니메이션 |

## 사용 방법 (Windows)

1. 다운로드: 위의 초록색 **Code** → **Download ZIP**을 누르고 압축을 풉니다.
2. **`start.bat`**을 더블클릭합니다.
3. 영상이나 음악 파일을 창에 끌어다 놓고 Enter를 누릅니다.

이러면 바로 시작됩니다. 처음 실행할 때는 없는 프로그램을 설치하고(먼저 물어봅니다) 소재를 준비합니다. 초안이 완성되면 자동으로 열리고, 1080p 완성본을 만들지 물어봅니다. 창의 안내는 영어로 나옵니다.

- **스킨 바꾸기**: 중간에 물어볼 때 `.png`를 끌어다 놓으면 됩니다. 바꾸지 않으려면 그냥 Enter를 누르세요.
- **음악만 있을 때**: 화면에 앨범 커버를 사용합니다. 커버가 없으면 음악 스펙트럼을 보여 줍니다.
- **세로 Shorts**: 만들지 중간에 물어봅니다. 1080x1920, 약 1분이며 7곳만 돌아봅니다(픽셀 아트, 떨어지는 모래 아트, 블록으로 영상 재생, 소리 블록 커버, 얼음 보트 영상, 채팅으로 게임 조종, 건축 애니메이션).
- **중간에 껐을 때**: 같은 파일을 다시 끌어다 놓으세요. 완성된 1080p 프레임은 남아 있어서 이어서 할 수 있습니다.

### 필요한 것
- **Minecraft Java 에디션(설치하고 한 번 실행해 두어야 합니다).** 텍스처와 마을 건물은 내 게임에서 읽어 옵니다. 여기에는 들어 있지 않습니다. 26.1.2에서 테스트했습니다.
- 그래픽 메모리 약 4 GB, 메모리 16 GB, 저장 공간 약 6 GB
- Blender 5.2 이상(5.2.6에서 테스트), Python 3.10–3.12, ffmpeg. 없는 것은 `start.bat`이 물어보고 설치해 줍니다.

### 주의할 점
- **길이**: 약 2분 30초 이상이어야 합니다. 빠른 노래는 조금 더 짧아도 됩니다.
- **Shorts 길이**: 노래가 75초 이상이어야 합니다. 113 BPM보다 느린 노래는 60초를 넘습니다. 1분이 넘고 Content ID 소유권 주장이 있는 Shorts는 YouTube에서 차단됩니다([도움말](https://support.google.com/youtube/answer/15424877?hl=ko)).
- **템포**: 처음부터 끝까지 일정해야 합니다. 라이브 음원이나 템포가 바뀌는 노래는 박자가 점점 어긋납니다.
- **시간**: RTX 3050(4 GB) 기준으로 초안은 약 20분, 1080p는 약 2시간 걸립니다. Shorts는 초안이 약 10분, 1080x1920이 약 30분입니다. 남은 메모리가 10 GB보다 적으면 Blender를 하나만 실행해서 더 느립니다. 메모리를 많이 쓰는 프로그램은 미리 닫아 두는 것이 좋습니다.

## 명령어로 실행하기

Windows 11에서만 테스트했습니다. macOS와 Linux 경로도 들어 있지만 실행해 보지는 않았습니다.

```
pip install -r requirements.txt
python make.py setup
python make.py new mysong video.mp4 --skin skin.png
python make.py final mysong
```

- 노래 이름(`mysong`)에는 영문, 숫자, `_`, `-`만 쓸 수 있습니다. 영상은 `out/`에 저장됩니다.
- `--shorts`를 붙이면 세로 영상이 됩니다. 명령어마다 붙여야 합니다. 예: `python make.py new mysong video.mp4 --shorts`, `python make.py final mysong --shorts`
- 가로 영상을 만든 뒤 같은 `song.json`으로 세로 영상을 만들려면: `python make.py build mysong --shorts`, 이어서 `python make.py draft mysong --shorts`
- `--start 30`은 30초 지점부터 시작하고, `--jobs 1`은 Blender를 하나만 사용합니다.
- Blender나 Minecraft를 찾지 못하면 `config.example.json`을 `config.json`으로 복사하고 경로를 적으세요.
- 스킨은 64x64, 구버전 64x32, HD를 지원합니다. 팔 굵기는 자동으로 판단합니다. 직접 지정하려면 `song.json`에 `"skin_model": "slim"` 또는 `"classic"`을 적으세요.

## 세부 조정

`songs/mysong/song.json`을 수정한 다음 `python make.py build mysong`과 `python make.py draft mysong`을 실행합니다.

| 설정 | 의미 |
|---|---|
| `bpm`, `first` | 템포와 첫 마디가 시작하는 시간(초) |
| `mel` | 소리 블록 멜로디: `[작동을 시작한 뒤 몇 번째 1/4박인지, 음높이 0-24]`. 자동으로 뽑은 값은 대략적입니다 |
| `roots` | 두 박마다의 저음 |
| `duck` | 소리 블록 장면에서 원곡을 얼마나 크게 남길지(0-1) |
| `focus` | 클로즈업할 때 화면의 어디에 맞출지. `[x, y]`, 0에서 1 |

## 라이선스와 권리
- Minecraft 공식 제품이 아닙니다. Mojang이나 Microsoft의 승인을 받지 않았으며 두 회사와 관련이 없습니다.
- `assets/textures`, `.blend` 파일, `songs/` 안의 내용은 업로드하거나 공유하지 마세요. 게임 텍스처와 내 영상이 들어 있습니다.
- 영상, 음악, 스킨을 사용할 권리가 있는지 확인하세요.
- 12번째 성은 FinnDog의 [Moog's Voyager Structures](https://modrinth.com/mod/moogs-voyager-structures)(LGPL-3.0)에서 가져왔습니다. 영상 설명에 출처를 적어 주세요.
- 글자는 GNU Unifont(SIL OFL 1.1)입니다. 소리 블록 소리는 합성한 것이며 게임 효과음이 아닙니다.
- 코드는 [GPL-3.0](LICENSE)입니다. 사용, 수정, 배포는 자유지만, 수정한 버전을 배포할 때는 같은 라이선스로 공개해야 합니다. Copyright (C) 2026 the minecraft-view-farm contributors.
