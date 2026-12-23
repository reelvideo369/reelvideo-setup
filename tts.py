#!/usr/bin/env python3
"""Offline voice-over with Kokoro TTS (kokoro-onnx). Free, runs on the CPU, no internet needed after setup.

Usage:
  ~/reel-video/.venv/bin/python ~/reel-video/tools/tts.py "Hello there." out/vo-01.wav --lang en-us --voice am_michael
  ~/reel-video/.venv/bin/python ~/reel-video/tools/tts.py script.txt out/vo-01.wav --lang hi --voice hm_omega --speed 0.95
  ~/reel-video/.venv/bin/python ~/reel-video/tools/tts.py --list-voices

The text can be the text itself or the path of a UTF-8 .txt file (best for Hindi and other non-Latin text).
Model files: kokoro-v1.0.int8.onnx and voices-v1.0.bin, looked for in --model-dir, then next to this script,
then ~/reel-video/kokoro. Licence: MIT (this script); the Kokoro model and voices are Apache-2.0.
"""
import argparse
import os
import sys

import soundfile as sf
from kokoro_onnx import Kokoro

MODEL, VOICES = "kokoro-v1.0.int8.onnx", "voices-v1.0.bin"
HERE = os.path.dirname(os.path.abspath(__file__))
HOME_DIR = os.path.join(os.path.expanduser("~"), "reel-video", "kokoro")

# Kokoro language codes, with a few easy names
LANGS = {"en": "en-us", "english": "en-us", "en-us": "en-us", "en-gb": "en-gb", "hi": "hi", "hindi": "hi",
         "es": "es", "spanish": "es", "fr": "fr-fr", "fr-fr": "fr-fr", "french": "fr-fr", "it": "it", "italian": "it",
         "pt": "pt-br", "pt-br": "pt-br", "portuguese": "pt-br", "ja": "ja", "japanese": "ja",
         "zh": "cmn", "cmn": "cmn", "chinese": "cmn"}
# a sensible voice for each language when --voice is not given (first letter = language, second = f/m)
DEFAULT_VOICE = {"en-us": "af_heart", "en-gb": "bf_emma", "hi": "hf_alpha", "es": "ef_dora", "fr-fr": "ff_siwis",
                 "it": "if_sara", "pt-br": "pf_dora", "ja": "jf_alpha", "cmn": "zf_xiaobei"}
PREFIX = {"en-us": "a", "en-gb": "b", "hi": "h", "es": "e", "fr-fr": "f", "it": "i", "pt-br": "p", "ja": "j", "cmn": "z"}


def find(name, model_dir):
    for d in ([model_dir] if model_dir else []) + [HERE, HOME_DIR]:
        f = os.path.join(os.path.expanduser(d), name)
        if os.path.isfile(f):
            return f
    sys.exit("Missing Kokoro file %s: put it in ~/reel-video/kokoro (see the README)." % name)


def main():
    p = argparse.ArgumentParser(description="Offline voice-over with Kokoro TTS")
    p.add_argument("text", nargs="?", help="the text, or the path of a UTF-8 .txt file")
    p.add_argument("out", nargs="?", help="the .wav file to write")
    p.add_argument("--lang", default="en-us", help="en-us, en-gb, hi, es, fr-fr, it, pt-br, ja or cmn (default en-us)")
    p.add_argument("--voice", help="a Kokoro voice, for example af_heart, am_michael, hf_alpha, hm_omega")
    p.add_argument("--speed", type=float, default=1.0, help="1.0 = normal; 0.9 a little slower")
    p.add_argument("--model-dir", help="folder with %s and %s" % (MODEL, VOICES))
    p.add_argument("--list-voices", action="store_true", help="print the voices for --lang (or all) and stop")
    a = p.parse_args()

    lang = LANGS.get(a.lang.lower(), a.lang)
    k = Kokoro(find(MODEL, a.model_dir), find(VOICES, a.model_dir))
    voices = sorted(k.get_voices())
    if a.list_voices:
        pre = PREFIX.get(lang) if "--lang" in sys.argv else None
        print("\n".join(v for v in voices if not pre or v.startswith(pre)))
        return
    if not a.text or not a.out:
        p.error("give the text and the .wav file to write (or --list-voices)")
    voice = a.voice or DEFAULT_VOICE.get(lang, "af_heart")
    if voice not in voices:
        sys.exit("Unknown voice %s. See: tts.py --list-voices --lang %s" % (voice, lang))
    text = open(a.text, encoding="utf-8").read() if os.path.isfile(a.text) else a.text
    samples, sr = k.create(text.strip(), voice=voice, speed=a.speed, lang=lang)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    sf.write(a.out, samples, sr)
    print("saved %s (%.2f s, %s, %s)" % (a.out, len(samples) / sr, lang, voice))


if __name__ == "__main__":
    main()
