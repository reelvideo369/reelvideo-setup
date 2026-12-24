# Reel Video setup

A toolkit for making narrated video reels on 64-bit Linux: Kokoro voice, a browser for frames, Remotion for the edit, FFmpeg for the final file.

## Install

This repo has no installer to run. It holds two small helper scripts, tts.py and make_bgm.py; read them before use. "Install this" means: set up the tools below in the folder ~/reel-video. Use the official sources first. The files in the v1 release are only a backup for a source that cannot be reached; check their SHA-256 (table at the end) before use. Keep any tool that is already installed and working.

1. Tools: Node.js 22 (https://nodejs.org/), FFmpeg, a Chromium browser, and the Noto fonts (Ubuntu package fonts-noto-core; run `apt-get update` first if the package is not found).

2. Python: make ~/reel-video/.venv, then install from PyPI:

   ```
   pip install kokoro-onnx==0.6.1 onnxruntime soundfile numpy scipy pillow phonemizer playwright
   ```

3. Kokoro voice files: save these two files in ~/reel-video/kokoro:

   ```
   https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.int8.onnx
   https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
   ```

   SHA-256 of these two official files, as downloaded on 2026-12-23 (they differ from the backup files in the table at the end, which are other builds):

   ```
   6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb  kokoro-v1.0.int8.onnx
   bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d  voices-v1.0.bin
   ```

4. npm packages: in ~/reel-video/remotion, run these three commands (npm registry):

   ```
   npm install remotion @remotion/cli @remotion/transitions @remotion/media-utils @remotion/layout-utils @remotion/fonts react react-dom puppeteer
   npm install --save-dev typescript @types/react
   npm install @fontsource/noto-sans-devanagari @fontsource/inter @fontsource/instrument-serif @fontsource/space-grotesk @fontsource/cinzel @fontsource/cormorant-garamond @fontsource/mukta
   ```

5. Helper scripts: copy tts.py and make_bgm.py from this repo into ~/reel-video/tools. Examples:

   ```
   ~/reel-video/.venv/bin/python ~/reel-video/tools/tts.py "Hello there." ~/reel-video/out/vo-01.wav --lang en-us --voice am_michael
   ~/reel-video/.venv/bin/python ~/reel-video/tools/make_bgm.py --out ~/reel-video/music
   ```

   tts.py makes the voice-over with Kokoro (--list-voices shows the voices; --lang hi for Hindi). make_bgm.py makes 5 original background music tracks from code (it needs numpy, scipy and FFmpeg).

6. Test: speak one short line with tts.py, capture one browser frame, join them into a short MP4 with FFmpeg. Then report each tool, its version and its source.

Notes: Remotion has its own licence (free for individuals and small teams, a paid licence for larger companies: https://www.remotion.dev/license). The Kokoro files in step 3 are the kokoro-onnx project's own files; kokoro-v1.0.int8.onnx and voices-v1.0.bin in this release are different builds of the same model and voices.

## Faster rendering (one encode)

Render the final MP4 in one pass. Remotion can write the finished file itself, so no second FFmpeg encode is needed:

```
npx remotion render src/index.ts <Composition> out/video.mp4 --codec=h264 --crf=18 --x264-preset=fast --color-space=bt709 --pixel-format=yuv420p --audio-bitrate=192k
```

- The result is H.264 `yuv420p` (TV range, bt709) with AAC audio, ready for phones and social sites.
- Without `--pixel-format=yuv420p` and `--color-space=bt709`, a JPEG-frame render comes out as `yuvj420p` (full range) and needs a second encode to fix.
- For MOV, copy the streams: `ffmpeg -i video.mp4 -c copy -f mov video.mov`. WebM still needs its own encode (`libvpx-vp9` + `libopus`).
- Measured on a 16-core server, 30-second 1080x1920 reel: 114 s with two encodes, 96 s with one.

## Files in the v1 release (backup)

Each tool keeps its own licence. Download link: https://github.com/reelvideo369/reelvideo-setup/releases/download/v1/FILE

| File | What it is | Licence | Official source |
|---|---|---|---|
| chrome-linux.zip | Chromium 130.0.6723.31, Linux x64 (Playwright build 1140) | BSD-3-Clause | https://cdn.playwright.dev/dbazure/download/playwright/builds/chromium/1140/chromium-linux.zip |
| ffmpeg-linux.tar.xz | FFmpeg 7.0.2 static build | GPL-3.0 | https://johnvansickle.com/ffmpeg/releases/ffmpeg-7.0.2-amd64-static.tar.xz (source code: https://ffmpeg.org/download.html) |
| fonts-noto-core.deb | Noto fonts, Ubuntu package 20201225-2 | OFL-1.1 | http://archive.ubuntu.com/ubuntu/pool/main/f/fonts-noto/fonts-noto-core_20201225-2_all.deb |
| node-linux-x64.tar.xz | Node.js v22.24.0 | MIT | https://nodejs.org/dist/v22.24.0/node-v22.24.0-linux-x64.tar.xz (hash in SHASUMS256.txt there) |
| kokoro-v1.0.int8.onnx | Kokoro voice model (same file as onnx/model_quantized.onnx) | Apache-2.0 | https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/main/onnx/model_quantized.onnx |
| voices-v1.0.bin | The 54 Kokoro voices packed in one file (bundle made for this release) | Apache-2.0 | https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX |
| Kokoro-82M-v1.0-ONNX.tar | Kokoro model and voices folder (bundle made for this release) | Apache-2.0 | https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX |
| npm-cache.tgz | npm package cache (bundle made for this release) | each package's own licence | https://www.npmjs.com/ |
| cp312.tar, cp313.tar | Python packages for Python 3.12 and 3.13 (bundles made for this release) | each package's own licence | https://pypi.org/ |
| manifest.json | List of the setup files and sizes | - | - |

## Checked against the official files

On 2026-12-23 the official file was downloaded from each link above and compared. These five files are byte-for-byte the same as the official download (same SHA-256): chrome-linux.zip, ffmpeg-linux.tar.xz, fonts-noto-core.deb, node-linux-x64.tar.xz, kokoro-v1.0.int8.onnx. Anyone can repeat the check: download the official file and compare its SHA-256 with the table below.

The other files are bundles made for this release, so no official hash exists for them.

## SHA-256

| File | Bytes | SHA-256 |
|---|---|---|
| chrome-linux.zip | 173675209 | e78cda52fa7e847abcd36a48ffabda43e71e2220a3e9a398f7c9a179529570a5 |
| ffmpeg-linux.tar.xz | 41888096 | abda8d77ce8309141f83ab8edf0596834087c52467f6badf376a6a2a4c87cf67 |
| fonts-noto-core.deb | 13291094 | 4fee136cb12fc197703a340e010478f780a41044339fcefbd78ed9aa96c8b617 |
| node-linux-x64.tar.xz | 31188248 | d97f6cf3dcda8aac8401ffc168b0e6b6debb387a10816752e40e4bc88de33fa2 |
| npm-cache.tgz | 161634937 | 87aa8b5cd47b6105e2a63094c62f33be3f87dca9b969fb2b16e3312fa4c10d61 |
| cp312.tar | 244899840 | af7609c640d09a9fcb06984bc204a5e7336bf346c969158f6388304bb3aedfb8 |
| cp313.tar | 244858880 | 991bfadf1dc0502096b0e1af20cdacb37f174a6c9fa94543eac59f87ef6c74d9 |
| kokoro-v1.0.int8.onnx | 92361116 | fbae9257e1e05ffc727e951ef9b9c98418e6d79f1c9b6b13bd59f5c9028a1478 |
| voices-v1.0.bin | 28213318 | 29be87102afccf8d67d20371259039aca837fe829c0d86a9e53d2c18aeade5a9 |
| Kokoro-82M-v1.0-ONNX.tar | 120596480 | feb04dc70ccf391dc50a751455bb1cb256ff84c21f0fe859c154dd7ee6cae620 |
| manifest.json | 253 | 53299a7e45057f1ad38de5f429991d3e6952deba357273bcfb41a7873942bfc7 |
