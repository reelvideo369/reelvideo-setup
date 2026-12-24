#!/usr/bin/env python3
"""reel.py - all the helper tools for making a narrated video reel, in one file.

Commands (run with the venv Python, for example ~/reel-video/.venv/bin/python ~/reel-video/tools/reel.py <command> ...):
  tts        offline voice-over with Kokoro          reel.py tts "Hello there." out/vo-01.wav --lang en-us --voice am_michael
  bgm        5 original background music tracks      reel.py bgm --seed 6 --out ~/reel-video/output
  capture    frames of an HTML page with render(t)   reel.py capture page.html frames/s1 --start 0 --secs 5 --fps 30 --size 1080x1920
  encode     scene frames -> scene MP4s -> one MP4   reel.py encode frames scenes --fps 30
  music-fit  fit a music track to the video length   reel.py music-fit audio/music/bgm.mp3 30 audio/music/music.wav
  loudnorm   two-pass loudness (-15 LUFS)            reel.py loudnorm audio/mix_pre.wav audio/mix_final.wav 30
  check      final checks of the finished MP4        reel.py check out/video.mp4 --secs 30 --size 1080x1920
"reel.py <command> --help" shows the options of a command. Each command loads only the libraries it needs.
Licence: MIT (this file and the music it makes); the Kokoro model and voices are Apache-2.0.
"""
import argparse
import glob
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import wave

FFMPEG = shutil.which("ffmpeg") or os.path.expanduser("~/.local/bin/ffmpeg")
FFPROBE = shutil.which("ffprobe") or os.path.expanduser("~/.local/bin/ffprobe")


# ===================================================================== tts (Kokoro voice-over)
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


def _tts_find(name, model_dir):
    for d in ([model_dir] if model_dir else []) + [HERE, HOME_DIR]:
        f = os.path.join(os.path.expanduser(d), name)
        if os.path.isfile(f):
            return f
    sys.exit("Missing Kokoro file %s: put it in ~/reel-video/kokoro (see the README)." % name)


def cmd_tts(argv):
    p = argparse.ArgumentParser(prog="reel.py tts", description="Offline voice-over with Kokoro TTS")
    p.add_argument("text", nargs="?", help="the text, or the path of a UTF-8 .txt file")
    p.add_argument("out", nargs="?", help="the .wav file to write")
    p.add_argument("--lang", default="en-us", help="en-us, en-gb, hi, es, fr-fr, it, pt-br, ja or cmn (default en-us)")
    p.add_argument("--voice", help="a Kokoro voice, for example af_heart, am_michael, hf_alpha, hm_omega")
    p.add_argument("--speed", type=float, default=1.0, help="1.0 = normal; 0.9 a little slower")
    p.add_argument("--model-dir", help="folder with %s and %s" % (MODEL, VOICES))
    p.add_argument("--list-voices", action="store_true", help="print the voices for --lang (or all) and stop")
    a = p.parse_args(argv)

    lang = LANGS.get(a.lang.lower(), a.lang)
    import soundfile as sf
    from kokoro_onnx import Kokoro
    k = Kokoro(_tts_find(MODEL, a.model_dir), _tts_find(VOICES, a.model_dir))
    voices = sorted(k.get_voices())
    if a.list_voices:
        pre = PREFIX.get(lang) if "--lang" in argv else None
        print("\n".join(v for v in voices if not pre or v.startswith(pre)))
        return
    if not a.text or not a.out:
        p.error("give the text and the .wav file to write (or --list-voices)")
    voice = a.voice or DEFAULT_VOICE.get(lang, "af_heart")
    if voice not in voices:
        sys.exit("Unknown voice %s. See: reel.py tts --list-voices --lang %s" % (voice, lang))
    text = open(a.text, encoding="utf-8").read() if os.path.isfile(a.text) else a.text
    samples, sr = k.create(text.strip(), voice=voice, speed=a.speed, lang=lang)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    sf.write(a.out, samples, sr)
    print("saved %s (%.2f s, %s, %s)" % (a.out, len(samples) / sr, lang, voice))


# ===================================================================== bgm (original background music)

def _bgm_imports():
    """numpy and scipy are loaded only for the bgm command."""
    global np, butter, lfilter, fftconvolve
    import numpy as np
    from scipy.signal import butter, lfilter, fftconvolve


SR = 44100
# FFmpeg: from PATH, or ~/.local/bin when PATH was not kept


# ------------------------------------------------------------------ basics
def mtof(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


def secs(n):
    return int(round(n * SR))


def adsr(n, a=0.01, d=0.1, s=0.7, r=0.1):
    a_n, d_n, r_n = secs(a), secs(d), secs(r)
    e = np.full(n, s, dtype=float)
    a_n = min(a_n, n)
    e[:a_n] = np.linspace(0, 1, a_n, endpoint=False)
    d_end = min(a_n + d_n, n)
    e[a_n:d_end] = np.linspace(1, s, d_end - a_n, endpoint=False)
    if r_n > 0 and n > 0:
        r_n = min(r_n, n)
        e[-r_n:] *= np.linspace(1, 0, r_n)
    return e


def osc(kind, freq, n, phase0=0.0):
    f = np.broadcast_to(np.asarray(freq, dtype=float), (n,))
    ph = (phase0 + np.cumsum(f) / SR) % 1.0
    if kind == "sine":
        return np.sin(2 * np.pi * ph)
    if kind == "saw":
        return 2 * ph - 1
    if kind == "square":
        return np.where(ph < 0.5, 1.0, -1.0)
    if kind == "tri":
        return 4 * np.abs(ph - 0.5) - 1
    raise ValueError(kind)


def lp(x, cut, order=2):
    cut = min(cut, SR * 0.45)
    b, a = butter(order, cut / (SR / 2), "low")
    return lfilter(b, a, x, axis=0)


def hp(x, cut, order=2):
    b, a = butter(order, cut / (SR / 2), "high")
    return lfilter(b, a, x, axis=0)


def bp(x, lo, hi, order=2):
    b, a = butter(order, [lo / (SR / 2), hi / (SR / 2)], "band")
    return lfilter(b, a, x, axis=0)


def pan(mono, p=0.0):
    """p = -1 (left) .. +1 (right), equal-power."""
    ang = (p + 1) * np.pi / 4
    return np.stack([mono * np.cos(ang), mono * np.sin(ang)], axis=1)


def add(buf, sig, t):
    i = secs(t)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[: j - i]


def reverb(x, decay=2.0, mix=0.25, tone=6000, seed=1):
    rng = np.random.default_rng(seed)
    n = secs(decay)
    t = np.arange(n) / SR
    out = np.zeros_like(x)
    for ch in range(2):
        ir = rng.standard_normal(n) * np.exp(-5.0 * t / decay)
        ir = lp(ir, tone)
        ir /= np.sqrt(np.sum(ir ** 2)) + 1e-9
        out[:, ch] = fftconvolve(x[:, ch], ir)[: len(x)]
    return x * (1 - mix) + out * mix


def delay(x, time, fb=0.35, mix=0.25):
    d = secs(time)
    y = x.copy()
    for k in range(1, 5):
        g = fb ** k
        if d * k >= len(x):
            break
        sh = np.zeros_like(x)
        sh[d * k:] = x[: len(x) - d * k] * g
        if k % 2:  # ping-pong
            sh = sh[:, ::-1]
        y += sh * mix / fb
    return y


def sidechain(n, hits, bpm, depth=0.6, rel=0.35):
    g = np.ones(n)
    rl = secs(rel * 60 / bpm)
    curve = 1 - depth * np.exp(-np.linspace(0, 5, rl))
    for t in hits:
        i = secs(t)
        j = min(n, i + rl)
        if i < n:
            g[i:j] = np.minimum(g[i:j], curve[: j - i])
    return g


# ------------------------------------------------------------------ instruments
def synth_note(midi, dur, kind="saw", voices=3, detune=0.12, env=(0.01, 0.15, 0.6, 0.15),
               cut=3000, cut_env=0.0, vel=1.0, vibrato=0.0, seed=0):
    n = secs(dur + env[3])
    rng = np.random.default_rng(seed)
    sig = np.zeros(n)
    t = np.arange(n) / SR
    for v in range(voices):
        off = (v - (voices - 1) / 2) * detune / max(1, voices - 1) * 2 if voices > 1 else 0
        f = mtof(midi + off)
        if vibrato:
            f = f * (1 + vibrato * np.sin(2 * np.pi * 5.2 * t) * np.clip(t / 0.3, 0, 1))
        sig += osc(kind, f, n, rng.random())
    sig /= voices
    e = adsr(n, env[0], env[1], env[2], env[3])
    if cut_env:
        # simple filter sweep: blend a dark and a bright version by the envelope
        bright = lp(sig, min(cut * (1 + cut_env), 16000))
        dark = lp(sig, cut)
        fe = np.exp(-t / 0.18)
        sig = dark * (1 - fe) + bright * fe
    else:
        sig = lp(sig, cut)
    return sig * e * vel


def epiano(midi, dur, vel=1.0):
    n = secs(dur + 0.6)
    t = np.arange(n) / SR
    f = mtof(midi)
    sig = (np.sin(2 * np.pi * f * t)
           + 0.35 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 3)
           + 0.15 * np.sin(2 * np.pi * 3.01 * f * t) * np.exp(-t * 6)
           + 0.08 * np.sin(2 * np.pi * 7.1 * f * t) * np.exp(-t * 18))
    sig *= adsr(n, 0.004, 0.8, 0.35, 0.5) * (1 + 0.15 * np.sin(2 * np.pi * 4.5 * t))
    return lp(sig, 4500) * vel


def kick(vel=1.0, punch=1.0, length=0.45):
    n = secs(length)
    t = np.arange(n) / SR
    f = 45 + 120 * punch * np.exp(-t * 28)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7)
    click = np.random.default_rng(3).standard_normal(n) * np.exp(-t * 300) * 0.25
    return np.tanh(1.6 * (s + click)) * vel


def bass808(midi, dur, vel=1.0, glide_from=None, drive=2.0):
    n = secs(dur)
    t = np.arange(n) / SR
    f = np.full(n, mtof(midi))
    if glide_from is not None:
        g = np.clip(t / 0.08, 0, 1)
        f = mtof(glide_from) * (1 - g) + mtof(midi) * g
    s = np.sin(2 * np.pi * np.cumsum(f) / SR)
    s = np.tanh(drive * s) / np.tanh(drive)
    return lp(s * adsr(n, 0.003, 0.3, 0.75, 0.08), 900) * vel


def snare(vel=1.0, tone=190, length=0.25, seed=5):
    n = secs(length)
    t = np.arange(n) / SR
    noise = bp(np.random.default_rng(seed).standard_normal(n), 1200, 9000) * np.exp(-t * 18)
    body = np.sin(2 * np.pi * tone * t) * np.exp(-t * 30)
    return (0.8 * noise + 0.6 * body) * vel


def clap(vel=1.0, seed=6):
    n = secs(0.3)
    t = np.arange(n) / SR
    noise = bp(np.random.default_rng(seed).standard_normal(n), 900, 5000)
    e = np.zeros(n)
    for k, off in enumerate([0, 0.011, 0.022]):
        i = secs(off)
        e[i:] += np.exp(-(t[: n - i]) * (60 if k < 2 else 16))
    return noise * e * 0.7 * vel


def hat(vel=1.0, open_=False, seed=7):
    n = secs(0.35 if open_ else 0.06)
    t = np.arange(n) / SR
    s = hp(np.random.default_rng(seed).standard_normal(n), 7000)
    return s * np.exp(-t * (9 if open_ else 70)) * 0.45 * vel


def riser(length, up=True, seed=9):
    n = secs(length)
    t = np.linspace(0, 1, n)
    s = np.random.default_rng(seed).standard_normal(n)
    s = bp(s, 500, 9000) * (t ** 2 if up else (1 - t) ** 2)
    return s * 0.35


def vinyl(n, seed=11):
    rng = np.random.default_rng(seed)
    s = lp(rng.standard_normal(n), 3000) * 0.012
    pops = (rng.random(n) < 0.00025) * rng.standard_normal(n) * 0.25
    return s + lp(pops, 6000)


# ------------------------------------------------------------------ music theory
SCALES = {"major": [0, 2, 4, 5, 7, 9, 11], "minor": [0, 2, 3, 5, 7, 8, 10],
          "dorian": [0, 2, 3, 5, 7, 9, 10]}


def scale_notes(root, mode, lo, hi):
    pcs = [(root + s) % 12 for s in SCALES[mode]]
    return [m for m in range(lo, hi + 1) if m % 12 in pcs]


def chord(root_midi, quality):
    shapes = {"maj": [0, 4, 7], "min": [0, 3, 7], "maj7": [0, 4, 7, 11], "min7": [0, 3, 7, 10],
              "dom7": [0, 4, 7, 10], "sus2": [0, 2, 7], "add9": [0, 4, 7, 14], "min9": [0, 3, 7, 10, 14]}
    return [root_midi + i for i in shapes[quality]]


RHYTHMS = [  # one bar, in 8th-note steps (sum = 8); 0 = rest
    [2, 1, 1, 2, 2], [1, 1, 2, 1, 1, 2], [3, 1, 2, 2], [2, 2, 1, 1, 2],
    [1, 2, 1, 2, 2], [2, 1, 1, 1, 1, 2], [4, 2, 2], [1, 1, 1, 1, 2, 2],
]


def make_melody(rng, chords, scale, steps_per_beat=2, start=None, density=None):
    """Original melody: rhythm cells + chord-tone targeting + stepwise motion.
    Phrase form A A' B A'' so it sounds like a real hook, but every note is generated here."""
    density = density or RHYTHMS
    bars = len(chords)
    motif_r = [density[rng.integers(len(density))] for _ in range(2)]
    b_r = [density[rng.integers(len(density))] for _ in range(2)]
    notes = []  # (start_beat, dur_beats, midi)
    cur = start if start is not None else scale[len(scale) // 2]
    idx = lambda m: min(range(len(scale)), key=lambda i: abs(scale[i] - m))
    for bar in range(bars):
        sect = (bar // 2) % 4
        rhythm = (b_r if sect == 2 else motif_r)[bar % 2]
        beat = bar * 4.0
        pcs = {c % 12 for c in chords[bar]}
        for k, d in enumerate(rhythm):
            dur = d / steps_per_beat
            if k == 0 or rng.random() < 0.35:
                cands = [m for m in scale if m % 12 in pcs and abs(m - cur) <= 7]
                cur = cands[rng.integers(len(cands))] if cands else cur
            else:
                i = idx(cur) + rng.choice([-2, -1, -1, 1, 1, 2])
                cur = scale[int(np.clip(i, 0, len(scale) - 1))]
            if rng.random() > 0.08 or k == 0:
                notes.append((beat, dur * 0.95, cur))
            beat += dur
    return notes


# ------------------------------------------------------------------ mixing helpers
def finish(buses, name, outdir, target_peak=0.89):
    mix = sum(buses)
    mix = hp(mix, 28)
    mix = np.tanh(mix * 1.2) / np.tanh(1.2)  # gentle glue / soft clip
    mix *= target_peak / (np.max(np.abs(mix)) + 1e-9)
    fade = secs(1.5)
    mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
    os.makedirs(outdir, exist_ok=True)
    wav = os.path.join(outdir, name + ".wav")
    pcm = (mix * 32767).astype(np.int16)
    with wave.open(wav, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    mp3 = os.path.join(outdir, name + ".mp3")
    subprocess.run([FFMPEG, "-nostdin", "-v", "error", "-y", "-i", wav, "-c:a", "libmp3lame",
                    "-b:a", "320k", "-metadata", f"title={name.split('_', 1)[1].replace('_', ' ')}",
                    "-metadata", "artist=Original BGM (Python generated)",
                    "-metadata", "comment=Original composition, no samples", mp3], check=True)
    print("  wrote", mp3)


def drum_pattern(buf, bpm, bars, start_bar, kick_steps, snare_steps, hat_steps,
                 vel_k=1.0, vel_s=0.8, vel_h=0.5, snare_fn=snare, swing=0.0, open_hat_steps=()):
    """Steps are 16ths (0..15)."""
    spb = 60 / bpm
    kicks = []
    for bar in range(start_bar, start_bar + bars):
        for s in range(16):
            sw = swing * spb / 4 if s % 2 else 0
            t = (bar * 4 + s / 4) * spb + sw
            if s in kick_steps:
                add(buf, pan(kick(vel_k)), t)
                kicks.append(t)
            if s in snare_steps:
                add(buf, pan(snare_fn(vel_s)), t)
            if s in hat_steps:
                add(buf, pan(hat(vel_h * (1 if s % 4 == 0 else 0.7), seed=7 + s), 0.25), t)
            if s in open_hat_steps:
                add(buf, pan(hat(vel_h, open_=True), 0.25), t)
    return kicks


# ================================================================== TRACKS
def track1_sky_runner(rng, outdir):
    """Bright anime-pop: fast, major key, royal-road style progression, pluck lead."""
    bpm, root = 152, 62  # D major
    spb = 60 / bpm
    # IV - V - iii - vi  (a very common pop pattern; progressions are not copyrightable)
    prog = [(67, "maj7"), (69, "maj"), (66, "min7"), (71, "min")] * 2
    bars = 24
    chords = [chord(r - 12, q) for r, q in prog] * 3
    n = secs(bars * 4 * spb + 3)
    drums, bass, music, lead = (np.zeros((n, 2)) for _ in range(4))
    # drums from bar 4
    k = drum_pattern(drums, bpm, 4, 4, {0, 8, 10}, {4, 12}, set(range(0, 16, 2)), vel_h=0.45)
    k += drum_pattern(drums, bpm, 16, 8, {0, 6, 8, 14}, {4, 12}, set(range(16)), vel_h=0.4,
                      open_hat_steps={14})
    for b in range(bars):
        t0 = b * 4 * spb
        c = chords[b]
        # power-strum chords (8ths), muted in intro
        for e in range(8):
            v = 0.25 if b < 4 else 0.38
            for i, m in enumerate(c[:3]):
                s = synth_note(m + 12, spb * 0.45, "saw", 2, 0.08, (0.003, 0.08, 0.4, 0.05),
                               cut=2600, vel=v / 3, seed=b * 9 + e)
                add(music, pan(s, -0.35 + 0.35 * i), t0 + e * spb / 2)
        # driving 8th bass
        if b >= 4:
            for e in range(8):
                s = synth_note(c[0] - 12, spb * 0.42, "square", 1, 0, (0.002, 0.05, 0.7, 0.03),
                               cut=700, vel=0.5)
                add(bass, pan(s), t0 + e * spb / 2)
    scale = scale_notes(root, "major", 74, 93)
    mel = make_melody(rng, chords[8:24], scale, start=81)
    for beat, dur, m in mel:
        s = synth_note(m, dur * spb, "square", 2, 0.06, (0.004, 0.12, 0.55, 0.12), cut=5000,
                       cut_env=1.5, vel=0.32, vibrato=0.004)
        add(lead, pan(s, 0.1), 8 * 4 * spb + beat * spb)
    add(music, pan(riser(4 * spb)), 4 * 4 * spb - 4 * spb)
    sc = sidechain(n, k, bpm, 0.35)[:, None]
    lead = delay(lead, spb * 0.75, 0.3, 0.2)
    finish([drums * 0.9, bass * sc, reverb(music, 1.6, 0.2) * sc, reverb(lead, 1.8, 0.22)],
           "1_Sky_Runner_anime_pop", outdir)


def track2_neon_reboot(rng, outdir):
    """Dreamy melodic phonk: minor key, glassy arps, sliding 808, half-time clap."""
    bpm, root = 128, 57  # A minor
    spb = 60 / bpm
    prog = [(57, "min9"), (53, "maj7"), (60, "add9"), (55, "sus2")]
    bars = 24
    chords = [chord(r - 12, q) for r, q in prog] * 6
    n = secs(bars * 4 * spb + 3)
    drums, bass, music, lead = (np.zeros((n, 2)) for _ in range(4))
    k = drum_pattern(drums, bpm, 16, 8, {0, 7, 10}, {8}, {2, 6, 10, 14, 3, 11},
                     snare_fn=lambda v: clap(v), vel_s=1.0, vel_h=0.35)
    for b in range(bars):
        t0 = b * 4 * spb
        c = chords[b]
        # pad
        for i, m in enumerate(c):
            s = synth_note(m + 12, 4 * spb, "saw", 4, 0.18, (0.6, 0.5, 0.7, 1.0), cut=1500,
                           vel=0.11, seed=b * 7 + i)
            add(music, pan(s, -0.6 + 1.2 * i / max(1, len(c) - 1)), t0)
        # glassy 16th arp
        arp = [c[0] + 24, c[2] + 24, c[1] + 24, c[-1] + 12]
        for s16 in range(16):
            m = arp[s16 % 4] + (12 if s16 % 8 == 6 else 0)
            s = synth_note(m, spb / 4, "tri", 1, 0, (0.002, 0.08, 0.2, 0.08), cut=7000, vel=0.16)
            add(lead, pan(s, 0.5 if s16 % 2 else -0.5), t0 + s16 * spb / 4)
        # 808 with slides
        if b >= 8:
            prev = chords[b - 1][0] - 12
            add(bass, pan(bass808(c[0] - 12, 2.4 * spb, 0.9, glide_from=prev if b % 2 else None)), t0)
            add(bass, pan(bass808(c[0] - 12 + (7 if b % 4 == 3 else 0), 1.2 * spb, 0.75)), t0 + 2.5 * spb)
    scale = scale_notes(root, "minor", 69, 88)
    mel = make_melody(rng, chords[8:24], scale, start=76,
                      density=[[3, 1, 4], [2, 2, 4], [4, 2, 2], [3, 3, 2]])
    for beat, dur, m in mel:
        s = synth_note(m, dur * spb, "saw", 3, 0.1, (0.02, 0.2, 0.6, 0.3), cut=3200, vel=0.2,
                       vibrato=0.006)
        add(lead, pan(s), 8 * 4 * spb + beat * spb)
    add(music, pan(riser(4 * spb)), 4 * 4 * spb)
    sc = sidechain(n, k, bpm, 0.5)[:, None]
    finish([drums * 0.85, bass * 0.9, reverb(music, 3.0, 0.35) * sc,
            reverb(delay(lead, spb * 0.75, 0.4, 0.3), 2.5, 0.3) * sc],
           "2_Neon_Reboot_melodic_phonk", outdir)


def track3_replicant_dreams(rng, outdir):
    """80s synthwave: 16th arp bass, gated snare, warm poly pads, soaring lead."""
    bpm, root = 100, 53  # F minor
    spb = 60 / bpm
    prog = [(53, "min"), (49, "maj"), (51, "maj"), (48, "min")]
    bars = 20
    chords = [chord(r, q) for r, q in prog] * 5
    n = secs(bars * 4 * spb + 4)
    drums, bass, music, lead = (np.zeros((n, 2)) for _ in range(4))
    big_snare = lambda v: reverb(pan(snare(v, 180, 0.4)), 0.5, 0.5, 5000)[:, 0] * 1.4
    k = drum_pattern(drums, bpm, 16, 4, {0, 8}, {4, 12}, set(range(0, 16, 2)),
                     snare_fn=big_snare, vel_s=0.9, vel_h=0.35)
    for b in range(bars):
        t0 = b * 4 * spb
        c = chords[b]
        for i, m in enumerate(c + [c[0] + 12]):
            s = synth_note(m, 4 * spb, "saw", 5, 0.2, (0.4, 0.6, 0.8, 1.2), cut=2000,
                           vel=0.1, seed=b * 5 + i)
            add(music, pan(s, -0.7 + 0.47 * i), t0)
        for s16 in range(16):  # octave-pumping arp bass
            m = c[0] - 24 + (12 if s16 % 2 else 0)
            s = synth_note(m, spb / 4 * 0.9, "saw", 2, 0.05, (0.002, 0.06, 0.5, 0.03), cut=900,
                           cut_env=2, vel=0.42 if b >= 4 else 0.25)
            add(bass, pan(s), t0 + s16 * spb / 4)
    scale = scale_notes(root, "minor", 65, 87)
    mel = make_melody(rng, chords[4:20], scale, start=72,
                      density=[[4, 4], [2, 2, 4], [3, 1, 4], [6, 2]])
    for beat, dur, m in mel:
        s = synth_note(m, dur * spb, "saw", 3, 0.08, (0.05, 0.3, 0.7, 0.4), cut=3500, vel=0.22,
                       vibrato=0.008)
        add(lead, pan(s), 4 * 4 * spb + beat * spb)
    sc = sidechain(n, k, bpm, 0.4)[:, None]
    finish([drums * 0.9, bass * sc, reverb(music, 3.5, 0.4) * sc,
            reverb(delay(lead, spb * 0.75, 0.45, 0.3), 3.0, 0.35)],
           "3_Replicant_Dreams_synthwave", outdir)


def track4_midnight_blue(rng, outdir):
    """Lo-fi chill: jazzy 7th chords on e-piano, swung lazy drums, vinyl crackle."""
    bpm, root = 78, 63  # Eb major
    spb = 60 / bpm
    # ii7 - V7 - Imaj7 - vi7
    prog = [(65, "min7"), (70, "dom7"), (63, "maj7"), (60, "min7")]
    bars = 16
    chords = [chord(r - 12, q) for r, q in prog] * 4
    n = secs(bars * 4 * spb + 3)
    drums, bass, music, lead = (np.zeros((n, 2)) for _ in range(4))
    soft_snare = lambda v: lp(snare(v, 210, 0.2), 4000)
    drum_pattern(drums, bpm, 14, 2, {0, 10}, {4, 12}, set(range(0, 16, 2)),
                 vel_k=0.8, vel_s=0.55, vel_h=0.3, snare_fn=soft_snare, swing=0.33)
    for b in range(bars):
        t0 = b * 4 * spb
        c = chords[b]
        for hit, dur in [(0, 1.5), (1.75, 2.2)]:
            for i, m in enumerate(c):
                add(music, pan(epiano(m + 12, dur * spb, 0.16), -0.3 + 0.2 * i), t0 + (hit + 0.012 * i) * spb)
        if b >= 2:
            add(bass, pan(synth_note(c[0] - 12, 1.8 * spb, "sine", 1, 0, (0.01, 0.3, 0.6, 0.1),
                                     cut=500, vel=0.6)), t0)
            add(bass, pan(synth_note(c[2] - 12, 1.4 * spb, "sine", 1, 0, (0.01, 0.3, 0.6, 0.1),
                                     cut=500, vel=0.5)), t0 + 2.5 * spb)
    scale = scale_notes(root, "major", 70, 87)
    mel = make_melody(rng, chords[4:16], scale, start=79,
                      density=[[3, 1, 4], [2, 1, 1, 4], [4, 3, 1], [1, 1, 2, 4]])
    for beat, dur, m in mel:
        s = synth_note(m, dur * spb, "tri", 1, 0, (0.03, 0.3, 0.5, 0.4), cut=2200, vel=0.22)
        add(lead, pan(s, 0.2), 4 * 4 * spb + beat * spb)
    wobble = 1 + 0.004 * np.sin(2 * np.pi * 0.5 * np.arange(n) / SR)  # tape wow
    music = lp(music, 3800) * wobble[:, None]
    finish([lp(drums, 6000) * 0.9, bass, reverb(music, 2.0, 0.25), reverb(lead, 2.2, 0.3),
            pan(vinyl(n))], "4_Midnight_Blue_lofi_chill", outdir)


def track5_focus_mode(rng, outdir):
    """Dark cinematic motivation: pulsing 16ths, sub booms, rising strings, build + drop."""
    bpm, root = 112, 48  # C minor
    spb = 60 / bpm
    prog = [(48, "min"), (44, "maj"), (51, "maj"), (46, "maj")]
    bars = 20
    chords = [chord(r, q) for r, q in prog] * 5
    n = secs(bars * 4 * spb + 4)
    drums, bass, music, lead = (np.zeros((n, 2)) for _ in range(4))
    k = drum_pattern(drums, bpm, 4, 8, {0, 8}, set(), set(range(0, 16, 2)), vel_h=0.3)
    k += drum_pattern(drums, bpm, 8, 12, {0, 3, 8, 11}, {4, 12}, set(range(16)),
                      vel_s=0.9, vel_h=0.35, snare_fn=lambda v: clap(v) + np.pad(snare(v * 0.5), (0, secs(0.05))))
    for b in range(bars):
        t0 = b * 4 * spb
        c = chords[b]
        build = min(1.0, 0.3 + b / 12)
        for s16 in range(16):  # ticking pulse
            m = c[0] - 12 + (7 if s16 % 4 == 3 else 0)
            s = synth_note(m, spb / 4 * 0.8, "saw", 1, 0, (0.002, 0.05, 0.3, 0.02),
                           cut=500 + 1800 * build, vel=0.32)
            add(bass, pan(s, 0.15 if s16 % 2 else -0.15), t0 + s16 * spb / 4)
        for i, m in enumerate(c + [c[0] + 12]):  # strings
            s = synth_note(m + 12, 4 * spb, "saw", 4, 0.15, (1.0, 0.5, 0.8, 1.5), cut=1200 + 1500 * build,
                           vel=0.085 * build, vibrato=0.003, seed=b + i)
            add(music, pan(s, -0.6 + 0.4 * i), t0)
        if b % 4 == 0:  # sub boom on phrase starts
            add(bass, pan(bass808(c[0] - 12, 3 * spb, 0.8, drive=1.2)), t0)
    add(music, pan(riser(4 * 4 * spb)), 8 * 4 * spb)  # build into the drop
    scale = scale_notes(root, "minor", 67, 84)
    mel = make_melody(rng, chords[12:20], scale, start=72, density=[[4, 4], [6, 2], [2, 2, 4]])
    for beat, dur, m in mel:
        s = synth_note(m, dur * spb, "saw", 3, 0.1, (0.08, 0.3, 0.7, 0.5), cut=3000, vel=0.2,
                       vibrato=0.006)
        add(lead, pan(s), 12 * 4 * spb + beat * spb)
    sc = sidechain(n, k, bpm, 0.45)[:, None]
    finish([drums * 0.9, bass * sc, reverb(music, 3.5, 0.4) * sc, reverb(lead, 2.8, 0.35)],
           "5_Focus_Mode_cinematic", outdir)


# ------------------------------------------------------------------ main

def cmd_bgm(argv):
    _bgm_imports()
    ap = argparse.ArgumentParser(prog="reel.py bgm", description="Make 5 original background music tracks (WAV and MP3)")
    ap.add_argument("--seed", type=int, default=2026, help="change for brand-new melodies")
    ap.add_argument("--out", default="output")
    a = ap.parse_args(argv)
    for i, fn in enumerate([track1_sky_runner, track2_neon_reboot, track3_replicant_dreams,
                            track4_midnight_blue, track5_focus_mode]):
        print(f"Rendering track {i + 1}/5 ...")
        fn(np.random.default_rng(a.seed + i), os.path.expanduser(a.out))
    print("Done.")


# ===================================================================== capture (HTML page -> PNG frames)
def find_chromium(given):
    for c in [given, os.environ.get("CHROME_PATH")] + [shutil.which(n) for n in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable")]:
        if c and os.path.isfile(c) and os.access(c, os.X_OK):
            return c
    for pat in ("~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome", "/opt/pw-browsers/chromium-*/chrome-linux*/chrome", "~/reel-video/chromium/**/chrome"):
        hits = sorted(glob.glob(os.path.expanduser(pat), recursive=True))
        if hits:
            return hits[-1]
    sys.exit("capture: no Chromium found. Pass --chromium <path> or set CHROME_PATH.")


def cmd_capture(argv):
    from playwright.sync_api import sync_playwright
    p = argparse.ArgumentParser(prog="reel.py capture", description="Capture an HTML page with a render(t) function, frame by frame")
    p.add_argument("page"); p.add_argument("out")
    p.add_argument("--start", type=float, default=0.0, help="first time in seconds (default 0)")
    p.add_argument("--secs", type=float, required=True, help="how many seconds to capture")
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--size", default="1080x1920", help="WIDTHxHEIGHT")
    p.add_argument("--chromium", help="path of the Chromium or Chrome program")
    a = p.parse_args(argv)
    w, h = (int(x) for x in a.size.lower().split("x"))
    n = int(round(a.secs * a.fps))
    os.makedirs(a.out, exist_ok=True)
    for f in glob.glob(os.path.join(a.out, "*.png")):
        os.remove(f)
    url = a.page if "://" in a.page else "file://" + os.path.abspath(a.page)
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=find_chromium(a.chromium),
                               args=["--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--force-color-profile=srgb"])
        pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
        pg.goto(url, wait_until="load")
        pg.evaluate("""async () => {
            if (document.fonts && document.fonts.ready) await document.fonts.ready;
            await Promise.all([...document.images].map(i => i.decode().catch(() => null)));
        }""")
        if not pg.evaluate("typeof window.render === 'function'"):
            b.close()
            sys.exit("capture: the page has no window.render(t) function.")
        for i in range(n):
            t = a.start + i / a.fps
            pg.evaluate("async t => { await window.render(t); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); }", t)
            pg.screenshot(path=os.path.join(a.out, "f%04d.png" % (i + 1)), clip={"x": 0, "y": 0, "width": w, "height": h})
        b.close()
    print("saved %d frames (%gs at %d fps, %dx%d) in %s" % (n, a.secs, a.fps, w, h, a.out))


# ===================================================================== encode (frames -> MP4)


def frames_of(path):
    r = subprocess.run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries", "stream=nb_read_frames",
                        "-of", "csv=p=0", path], capture_output=True, text=True)
    return int((r.stdout.strip() or "0").split(",")[0])


def cmd_encode(argv):
    p = argparse.ArgumentParser(prog="reel.py encode", description="Encode scene frames and join them into one MP4")
    p.add_argument("frames"); p.add_argument("scenes")
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--crf", type=int, default=17)
    a = p.parse_args(argv)
    dirs = sorted((d for d in glob.glob(os.path.join(a.frames, "s*")) if re.fullmatch(r"s\d+", os.path.basename(d))),
                  key=lambda d: int(os.path.basename(d)[1:]))
    if not dirs:
        sys.exit("encode: no scene folders (s1, s2, ...) in %s" % a.frames)
    os.makedirs(a.scenes, exist_ok=True)
    parts, total = [], 0
    for d in dirs:
        k = int(os.path.basename(d)[1:])
        pngs = sorted(glob.glob(os.path.join(d, "*.png")))
        out = os.path.join(a.scenes, "scene-%02d.mp4" % k)
        if not pngs:
            sys.exit("scene %d failed: %s has no PNG frames" % (k, d))
        r = subprocess.run([FFMPEG, "-y", "-v", "error", "-nostdin", "-framerate", str(a.fps), "-pattern_type", "glob",
                            "-i", os.path.join(d, "*.png"), "-vf", "setsar=1", "-c:v", "libx264", "-preset", "veryfast",
                            "-crf", str(a.crf), "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                            "-color_trc", "bt709", "-r", str(a.fps), out])
        if r.returncode:
            sys.exit("scene %d failed: FFmpeg could not encode %s" % (k, d))
        n = frames_of(out)
        if n != len(pngs):
            sys.exit("scene %d failed: %d frames in, %d frames out" % (k, len(pngs), n))
        print("scene %02d: %d frames (%.2f s)" % (k, n, n / a.fps))
        parts.append(out); total += n
    lst = os.path.join(a.scenes, "list.txt")
    with open(lst, "w") as f:
        f.writelines("file '%s'\n" % os.path.basename(x) for x in parts)
    video = os.path.join(a.scenes, "video.mp4")
    subprocess.run([FFMPEG, "-y", "-v", "error", "-nostdin", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", video], check=True)
    n = frames_of(video)
    print("joined %d scenes: %s, %d frames (%.2f s)%s" % (len(parts), video, n, n / a.fps, "" if n == total else "  WARNING: expected %d" % total))


# ===================================================================== music-fit


def _mf_length(path):
    r = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", path],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def cmd_music_fit(argv):
    p = argparse.ArgumentParser(prog="reel.py music-fit", description="Fit a music track to the video length")
    p.add_argument("src"); p.add_argument("secs", type=float); p.add_argument("dst")
    p.add_argument("--fade-in", type=float, default=0.5); p.add_argument("--fade-out", type=float, default=1.5)
    p.add_argument("--crossfade", type=float, default=1.0)
    a = p.parse_args(argv)
    L = _mf_length(a.src)
    x = min(a.crossfade, L / 4)
    k = 1 if L >= a.secs else math.ceil((a.secs - x) / (L - x))
    ins, filt = [], []
    for i in range(k):
        ins += ["-i", a.src]
    if k == 1:
        chain = "[0:a]"
    else:
        prev = "[0:a]"
        for i in range(1, k):
            out = "[x%d]" % i
            filt.append("%s[%d:a]acrossfade=d=%g:c1=tri:c2=tri%s" % (prev, i, x, out))
            prev = out
        chain = prev
    filt.append("%satrim=0:%g,asetpts=N/SR/TB,afade=t=in:st=0:d=%g,afade=t=out:st=%g:d=%g,aresample=48000[out]" % (
        chain, a.secs, a.fade_in, max(0, a.secs - a.fade_out), a.fade_out))
    subprocess.run([FFMPEG, "-y", "-v", "error", "-nostdin"] + ins + ["-filter_complex", ";".join(filt), "-map", "[out]",
                    "-ac", "2", "-c:a", "pcm_s16le", a.dst], check=True)
    print("saved %s (%g s from a %.1f s track, %d cop%s)" % (a.dst, a.secs, L, k, "y" if k == 1 else "ies"))


# ===================================================================== loudnorm


def cmd_loudnorm(argv):
    p = argparse.ArgumentParser(prog="reel.py loudnorm", description="Two-pass loudness normalisation with FFmpeg")
    p.add_argument("src"); p.add_argument("dst"); p.add_argument("secs", type=float)
    p.add_argument("--lufs", type=float, default=-15.0); p.add_argument("--tp", type=float, default=-1.5)
    a = p.parse_args(argv)
    base = "loudnorm=I=%g:TP=%g:LRA=11" % (a.lufs, a.tp)
    r = subprocess.run([FFMPEG, "-hide_banner", "-nostdin", "-i", a.src, "-af", base + ":print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    found = re.findall(r"\{[^{}]*\}", r.stderr)
    if r.returncode or not found:
        sys.exit("loudnorm: could not measure %s\n%s" % (a.src, r.stderr[-800:]))
    m = json.loads(found[-1])
    f = "%s:measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s:linear=true,aresample=48000" % (
        base, m["input_i"], m["input_tp"], m["input_lra"], m["input_thresh"], m["target_offset"])
    subprocess.run([FFMPEG, "-y", "-v", "error", "-nostdin", "-i", a.src, "-af", f, "-t", "%g" % a.secs,
                    "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", a.dst], check=True)
    print("saved %s (%g s, %g LUFS)" % (a.dst, a.secs, a.lufs))


# ===================================================================== check


def probe(path):
    r = subprocess.run([FFPROBE, "-v", "error", "-count_frames", "-show_streams", "-show_format", "-of", "json", path],
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit("check: ffprobe could not read %s" % path)
    return json.loads(r.stdout)


def rows_ok(path, t, w, h, band=40):
    """The top and bottom `band` rows look like the rows just inside them (no empty bars)."""
    with tempfile.TemporaryDirectory() as d:
        png = os.path.join(d, "f.png")
        subprocess.run([FFMPEG, "-y", "-v", "error", "-nostdin", "-ss", "%.3f" % t, "-i", path, "-frames:v", "1", png], check=True)
        from PIL import Image
        im = Image.open(png).convert("RGB")

        def avg(y0, y1):
            px = im.crop((0, y0, w, y1)).resize((1, 1), Image.BOX).getpixel((0, 0))
            return px

        ok = True
        for edge, inner in (((0, band), (band, band * 2)), ((h - band, h), (h - band * 2, h - band))):
            a, b = avg(*edge), avg(*inner)
            if max(abs(x - y) for x, y in zip(a, b)) > 40 and max(a) < 24:
                ok = False
        return ok


def cmd_check(argv):
    p = argparse.ArgumentParser(prog="reel.py check", description="Final checks of a finished video")
    p.add_argument("video"); p.add_argument("--secs", type=float, required=True)
    p.add_argument("--size", default="1080x1920"); p.add_argument("--fps", type=int, default=30)
    p.add_argument("--no-audio", action="store_true", help="the video has no sound on purpose")
    a = p.parse_args(argv)
    w, h = (int(x) for x in a.size.lower().split("x"))
    info = probe(a.video)
    v = next((s for s in info["streams"] if s.get("codec_type") == "video"), None)
    au = next((s for s in info["streams"] if s.get("codec_type") == "audio"), None)
    fails = 0

    def say(ok, text):
        nonlocal fails
        fails += 0 if ok else 1
        print(("PASS  " if ok else "FAIL  ") + text)

    if not v:
        say(False, "no video stream"); sys.exit(1)
    dur = float(info["format"].get("duration", 0))
    frames = int(v.get("nb_read_frames") or 0)
    say(abs(dur - a.secs) <= 0.05, "length %.2f s (wanted %g s)" % (dur, a.secs))
    say(frames == int(round(a.secs * a.fps)), "frames %d (wanted %d at %d fps)" % (frames, round(a.secs * a.fps), a.fps))
    say((v["width"], v["height"]) == (w, h), "size %dx%d (wanted %dx%d)" % (v["width"], v["height"], w, h))
    sar = v.get("sample_aspect_ratio", "1:1")
    say(sar in ("1:1", "0:1"), "square pixels (SAR %s)" % sar)
    say(v.get("pix_fmt") == "yuv420p", "pixel format %s (wanted yuv420p)" % v.get("pix_fmt"))
    if a.no_audio:
        say(au is None, "no sound, as wanted")
    else:
        say(au is not None, "sound: %s" % ("%s, %s Hz, %s channels" % (au["codec_name"], au.get("sample_rate"), au.get("channels")) if au else "missing"))
    last = max(0.0, dur - 1.5 / a.fps)  # a time that still has a frame, even in a very short video
    for t in (min(0.1, last), min(dur / 2, last), min(max(0.0, dur - 0.1), last)):
        say(rows_ok(a.video, t, v["width"], v["height"]), "no empty bars at the top and bottom at %.1f s" % t)
    print("ALL PASS" if not fails else "%d check(s) failed" % fails)
    sys.exit(1 if fails else 0)


# ===================================================================== command line
COMMANDS = {"tts": cmd_tts, "bgm": cmd_bgm, "capture": cmd_capture, "encode": cmd_encode,
            "music-fit": cmd_music_fit, "loudnorm": cmd_loudnorm, "check": cmd_check}


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help", "help") or sys.argv[1] not in COMMANDS:
        print(__doc__.strip())
        sys.exit(0 if len(sys.argv) >= 2 and sys.argv[1] in ("-h", "--help", "help") else 2)
    COMMANDS[sys.argv[1]](sys.argv[2:])


if __name__ == "__main__":
    main()
