# Reel Video setup files

Data files only. Each tool keeps its own licence. Download from the v1 release:
https://github.com/reelvideo369/reelvideo-setup/releases/download/v1/FILE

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
