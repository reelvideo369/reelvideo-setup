# Reel Video setup

A toolkit for making narrated video reels on 64-bit Linux (x86_64, which is what `uname -m` prints): Kokoro voice, an HTML page captured with Playwright for the frames, FFmpeg for the final file.

## Install

This repo has no installer to run. It holds two helper files: reel.py (voice, contact sheet, whole video, and the single steps) and reel.js (ready-made motion, captions and screen parts for the HTML page). Read both before use. "Install this" means: set up the tools below in the folder ~/reel-video. Use the official sources first, with one exception: fonts.tgz in step 4 is the main source of the fonts and is always used. The other files in the v3 release are only a backup for a source that cannot be reached. Check the SHA-256 of every release file (table at the end) before use. Keep any tool that is already installed and working.

1. Tools: Node.js 22 (https://nodejs.org/; only needed if fonts.tgz in step 4 cannot be reached), FFmpeg, a Chromium browser, and the Noto fonts (Ubuntu package fonts-noto-core; run `apt-get update` first if the package is not found).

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

4. Fonts (main source, not a backup): get fonts.tgz from release v3 (https://github.com/reelvideo369/reelvideo-setup/releases/download/v3/fonts.tgz), check its SHA-256 (table at the end), and extract it into ~/reel-video, which gives `~/reel-video/fonts/@fontsource/<font>/`. It holds the 7 web fonts of the setup with their licence files (SIL Open Font License 1.1).

   Use npm only if that download fails (this route needs Node.js from step 1):

   ```
   mkdir -p ~/reel-video/fonts && cd ~/reel-video/fonts && npm install @fontsource/noto-sans-devanagari @fontsource/inter @fontsource/instrument-serif @fontsource/space-grotesk @fontsource/cinzel @fontsource/cormorant-garamond @fontsource/mukta && { [ -e @fontsource ] || ln -s node_modules/@fontsource @fontsource; }
   ```

   The last part links fonts/@fontsource to the npm folder, so both routes give the same path: `~/reel-video/fonts/@fontsource/<font>/`.

   HTML pages load the fonts from these local files (@font-face with a file:// or relative path); never from a web font service.

   Frames are captured with Python Playwright (installed in step 2). Never download a Playwright browser: launch the Chromium from step 1 with executable_path, for example `p.chromium.launch(executable_path="<path to chromium>", args=["--no-sandbox"])`.

5. Helper files: copy reel.py and reel.js from this repo into ~/reel-video/tools, and link the 2 Kokoro files next to it:

   ```
   ln -sf ~/reel-video/kokoro/kokoro-v1.0.int8.onnx ~/reel-video/kokoro/voices-v1.0.bin ~/reel-video/tools/
   ```

   Examples (run with the venv Python, for example `~/reel-video/.venv/bin/python ~/reel-video/tools/reel.py <command> ...`):

   ```
   reel.py voice reel.json        # every voice line, checked against its scene, and the time of every word -> reel-data.js
   reel.py sheet reel.json        # contact sheet of page.html -> sheet.jpg
   reel.py make reel.json         # frames, blank-frame check, music, sound effects, loudness, MP4 and final checks
   ```

   reel.json is the plan of one video; `reel.py --help` shows its format. reel.py make stops cleanly before a time limit with "NOT DONE YET": run the same command again until it says "VIDEO READY". After a change to one scene, add `--redo 3` (the scene number).

   Kokoro makes the voice by default. For a scene that needs another voice, make that voice elsewhere and name its file in the scene: `{"secs": 4, "say": "the exact words spoken", "wav": "voice/scene1.mp3"}`. reel.py then uses that file for the scene (any sound format; "say" gives the captions) and Kokoro for the other scenes.

   page.html loads reel-data.js and tools/reel.js and calls Reel.start. The guide is at the top of reel.js. reel.js loads the fonts of step 4 by itself.

   Single steps, only when one is needed by itself:

   ```
   reel.py tts "Hello there." out/vo-01.wav --lang en-us --voice am_michael
   reel.py bgm --seed 6 --out ~/reel-video/output
   reel.py capture page.html frames/s1 --start 0 --secs 5 --fps 30 --size 1080x1920
   reel.py words audio/lines.json audio/words.json
   reel.py blank frames --size 1080x1920
   reel.py encode frames scenes --fps 30
   reel.py music-fit audio/music/bgm.mp3 30 audio/music/music.wav
   reel.py loudnorm audio/mix_pre.wav audio/mix_final.wav 30
   reel.py check out/video.mp4 --secs 30 --size 1080x1920
   ```

   Warning: reel.py capture first deletes every .jpg and .png file already in its output folder (frames/s1 above). Give each capture its own folder that holds nothing else. It saves JPEG frames (quality 95); add --png for PNG.

   `reel.py <command> --help` shows the options of a command.

   reel.py tts makes the voice-over with Kokoro (--list-voices shows the voices; --lang hi for Hindi). reel.py bgm makes 5 original background music tracks from code (it needs numpy, scipy and FFmpeg).

6. Test: in an empty folder ~/reel-video/test, write a reel.json with 2 scenes of 2 seconds ("music": null, one short line in each scene) and a small page.html with Reel.start and 2 scenes (`../tools/reel.js`). Run from that folder: reel.py voice reel.json, reel.py sheet reel.json, then reel.py make reel.json until it says VIDEO READY. Look at sheet.jpg. Then delete the test folder and report each tool, its version and its source.

Notes: The Kokoro files in step 3 are the kokoro-onnx project's own files; kokoro-v1.0.int8.onnx and voices-v1.0.bin in this release are different builds of the same model and voices.

## Encoding the frames

reel.py make and reel.py encode do this. By hand, for the numbered frames of one scene (f0001.jpg, f0002.jpg, ...; with --png use f%04d.png):

```
ffmpeg -framerate 30 -i frames/f%04d.jpg -i voice.wav -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -c:v libx264 -preset fast -crf 18 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -c:a aac -b:a 192k -shortest -movflags +faststart scene.mp4
```

## Files in the v3 release (backup, except fonts.tgz)

Each tool keeps its own licence. All files: https://github.com/reelvideo369/reelvideo-setup/releases/tag/v3 - direct link of one file: `https://github.com/reelvideo369/reelvideo-setup/releases/download/v3/<file name>`

| File | What it is | Licence | Official source |
|---|---|---|---|
| chrome-linux.zip | Chromium 130.0.6723.31, Linux x64 (Playwright build 1140) | BSD-3-Clause | https://cdn.playwright.dev/dbazure/download/playwright/builds/chromium/1140/chromium-linux.zip |
| ffmpeg-linux.tar.xz | FFmpeg 7.0.2 static build | GPL-3.0 | https://johnvansickle.com/ffmpeg/releases/ffmpeg-7.0.2-amd64-static.tar.xz (source code: https://ffmpeg.org/download.html) |
| fonts-noto-core.deb | Noto fonts, Ubuntu package 20201225-2 | OFL-1.1 | http://archive.ubuntu.com/ubuntu/pool/main/f/fonts-noto/fonts-noto-core_20201225-2_all.deb |
| node-linux-x64.tar.xz | Node.js v22.24.0 | MIT | https://nodejs.org/dist/v22.24.0/node-v22.24.0-linux-x64.tar.xz (hash in SHASUMS256.txt there) |
| kokoro-v1.0.int8.onnx | Kokoro voice model (same file as onnx/model_quantized.onnx) | Apache-2.0 | https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/main/onnx/model_quantized.onnx |
| voices-v1.0.bin | The 54 Kokoro voices packed in one file (bundle made for this release) | Apache-2.0 | https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX |
| py-common.tar | Python packages that are the same for Python 3.12 and 3.13 (bundle made for this release) | each package's own licence | https://pypi.org/ |
| cp312.tar, cp313.tar | Python packages built for Python 3.12 and for 3.13; use py-common.tar plus the one for your Python: extract both into one folder and run `pip install --no-index --find-links <folder>` with the packages of step 2 (bundles made for this release) | each package's own licence | https://pypi.org/ |
| fonts.tgz | The 7 web fonts of the setup (@fontsource packages with their licence files). Main source for step 4, not a backup | OFL-1.1 (fonts), MIT (packaging) | https://fontsource.org/ |

## Checked against the official files

On 2026-12-23 the official file was downloaded from each link above and compared. These five files are byte-for-byte the same as the official download (same SHA-256): chrome-linux.zip, ffmpeg-linux.tar.xz, fonts-noto-core.deb, node-linux-x64.tar.xz, kokoro-v1.0.int8.onnx. Anyone can repeat the check: download the official file and compare its SHA-256 with the table below.

The other files are bundles made for this release, so no official hash exists for them.

## SHA-256

| File | Size (bytes) | SHA-256 |
|---|---|---|
| chrome-linux.zip | 173675209 | e78cda52fa7e847abcd36a48ffabda43e71e2220a3e9a398f7c9a179529570a5 |
| ffmpeg-linux.tar.xz | 41888096 | abda8d77ce8309141f83ab8edf0596834087c52467f6badf376a6a2a4c87cf67 |
| fonts-noto-core.deb | 13291094 | 4fee136cb12fc197703a340e010478f780a41044339fcefbd78ed9aa96c8b617 |
| node-linux-x64.tar.xz | 31188248 | d97f6cf3dcda8aac8401ffc168b0e6b6debb387a10816752e40e4bc88de33fa2 |
| py-common.tar | 67102720 | 2705b35aa8d26aef51a5f96692fb2fd3cc678893954447b76975c5be46ae5b9c |
| cp312.tar | 86845440 | 8c043e3b89c0ec2bf62c2ad8e5d41d4c6c3b4ab39ec4ed85b070893c258ad7c5 |
| cp313.tar | 86804480 | 1de8175a6442980fa41e8735951e88b2080325b390e411f2266f73464a399309 |
| kokoro-v1.0.int8.onnx | 92361116 | fbae9257e1e05ffc727e951ef9b9c98418e6d79f1c9b6b13bd59f5c9028a1478 |
| voices-v1.0.bin | 28213318 | 29be87102afccf8d67d20371259039aca837fe829c0d86a9e53d2c18aeade5a9 |
| fonts.tgz | 4514127 | a2a0be9dcdf69e0d6a94f153983b1f11e0a309a9b27d3e748429e22e816b10cf |
