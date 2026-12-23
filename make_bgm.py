#!/usr/bin/env python3
"""
Original Background Music Generator
-----------------------------------
Makes 5 original background tracks for short videos. Everything is built
from pure math (oscillators + noise): no samples, no loops and no melodies
from any existing song.

Tracks:
  1. Sky Runner        - bright anime-pop / J-rock energy
  2. Neon Reboot       - dreamy melodic phonk / synth edit
  3. Replicant Dreams  - retro 80s synthwave
  4. Midnight Blue     - lo-fi chill jazzy beat
  5. Focus Mode        - dark cinematic motivation pulse

Requirements: Python 3, numpy, scipy, ffmpeg (for MP3)
Usage:        python make_bgm.py                 -> writes WAV + MP3 files to ./output
              python make_bgm.py --seed 7        -> new melodies (each seed = new tunes)
              python make_bgm.py --out ~/reel-video/output
Licence:      MIT (the script and the music it makes)
"""
import argparse, os, shutil, subprocess, wave
import numpy as np
from scipy.signal import butter, lfilter, fftconvolve

SR = 44100
# FFmpeg: from PATH, or ~/.local/bin when PATH was not kept
FFMPEG = shutil.which("ffmpeg") or os.path.expanduser("~/.local/bin/ffmpeg")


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
if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=2026, help="change for brand-new melodies")
    ap.add_argument("--out", default="output")
    a = ap.parse_args()
    for i, fn in enumerate([track1_sky_runner, track2_neon_reboot, track3_replicant_dreams,
                            track4_midnight_blue, track5_focus_mode]):
        print(f"Rendering track {i + 1}/5 ...")
        fn(np.random.default_rng(a.seed + i), a.out)
    print("Done.")
