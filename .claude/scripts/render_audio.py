"""
    Renders the music and the sound effects from their .json sources, with no audio library.

    Usage (needs ffmpeg in the PATH):
        python3 .claude/scripts/render_audio.py [name ...]           render these sources (default: all)
        python3 .claude/scripts/render_audio.py --check [name ...]   only measure sources and exports

    Options:
        --assets <folder>  folder with music/ and sounds/ (default: the assets folder of the repository)
        --jobs <n>         how many files at once (default 6)
        --work <folder>    keep every rendered voice there, and reuse it while its notes and its sound are
                           the same (a new level, pan, echo or reverb then takes only seconds)

    A song is <assets>/music/raw/<name>.json -> <assets>/music/<name>.ogg (stereo loop):
        bpm, key, scale    tempo, and the scale the notes are checked against
        voices             {voice: {"preset": <PRESETS>, "level": <LUFS>, "pan", "echo", "reverb", ...}}
                           voice names are free; 'drums' is the kit. Any preset value can be replaced
        patterns           {voice: {name: text}}, for the drums {name: {drum: grid}}
        sections           {name: {"harmony": "E | A:8 B:8 | ...", voice: "pattern pattern ..."}}
                           a voice repeats its patterns until the harmony ends; ':n' is in sixteenths
        order              list of section names
        swing              where the second eighth of a beat falls (0.5 straight, 0.66 a shuffle)
        loop               false for a short tune played once: it ends in silence, with no join
        quotes             name of a song whose theme it uses on purpose

        Notes are "<note>/<sixteenths>": "E5/2 -/2 ~G#5/8" ('-' rest, '~' slides from the last note,
        '!' after the note: out of the scale on purpose, '.' after it: short).
        Instead of a note: R T F S O (root, third, fifth, seventh, octave of the chord), for a bass;
        1 to 8 (chord tones going up), for an arpeggio.
        Grids have one character per sixteenth: chords 'X' open, 'x' muted, '-' hold, '.' rest;
        drums 'X' accent, 'x' normal, 'o' ghost, '.' nothing.
        "thirds:<voice>" as the pattern makes a second voice under that one.

    An effect is <assets>/sounds/raw/<name>.json -> <assets>/sounds/<name>.wav (mono), made of
    layers (see render_layer), or of the steps of an engine (see render_engine).

    Exit code: 0 = ok, 1 = a check failed, 2 = bad arguments or a bad source.
"""
import argparse
import hashlib
import json
import math
import random
import re
import subprocess
import sys
import tempfile
import wave

from array import array
from multiprocessing import Pool
from operator import add
from pathlib import Path

RATE = 32000
STEPS_PER_BEAT = 4
STEPS_PER_BAR = 16
# samples between two updates of pitch, filter and volume
BLOCK = 32
TABLE_SIZE = 4096

MUSIC_LOUDNESS = -16.0
MUSIC_PEAK = -1.0
MUSIC_SECONDS = (60.0, 90.0)
MUSIC_MAX_BYTES = 1024 * 1024
# the encoder only ends a file on a multiple of this many samples
MUSIC_FRAME = 128

NOTE_NAMES = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
SCALES = {
    'major': (0, 2, 4, 5, 7, 9, 11),
    'minor': (0, 2, 3, 5, 7, 8, 10),
    'dorian': (0, 2, 3, 5, 7, 9, 10),
    'mixolydian': (0, 2, 4, 5, 7, 9, 10),
    'phrygian_dominant': (0, 1, 4, 5, 7, 8, 10),
}
CHORDS = {
    '': (0, 4, 7), 'm': (0, 3, 7), '7': (0, 4, 7, 10), 'm7': (0, 3, 7, 10), 'maj7': (0, 4, 7, 11),
    'sus4': (0, 5, 7), 'sus2': (0, 2, 7), 'dim': (0, 3, 6), 'add9': (0, 4, 7, 14), '5': (0, 7),
}

# level: loudness of the voice in the mix (LUFS); env: attack, decay, sustain level, release;
# filter: cutoff, how far the envelope opens it (octaves), its decay, q; vibrato: hertz, cents, delay
PRESETS = {
    'guitar_lead': {
        'kind': 'synth', 'waves': [['saw', 0.0, 0.6], ['saw', 9.0, 0.5], ['pulse25', -1200.0, 0.18]],
        'env': [0.006, 1.6, 0.6, 0.07], 'filter': [2600.0, 1.0, 0.25, 0.9], 'drive': 3.2, 'cab': 4600.0,
        'vibrato': [5.6, 24.0, 0.18], 'gate': 0.96, 'level': -20.0, 'echo': 0.22, 'reverb': 0.16,
    },
    'synth_lead': {
        'kind': 'synth', 'waves': [['pulse25', 0.0, 0.6], ['saw', 7.0, 0.45], ['saw', -8.0, 0.45]],
        'env': [0.008, 0.9, 0.65, 0.14], 'filter': [2100.0, 1.6, 0.35, 1.5], 'drive': 1.3, 'cab': 0.0,
        'vibrato': [5.2, 16.0, 0.22], 'gate': 0.94, 'level': -20.0, 'echo': 0.32, 'reverb': 0.22,
    },
    'guitar_rhythm': {
        'kind': 'guitar', 'drive': 9.0, 'cab': 4200.0, 'sustain': 0.9985, 'damp': 0.22, 'gate': 0.98,
        'double': True, 'base': 40, 'level': -23.0, 'reverb': 0.08,
    },
    'pick_bass': {
        'kind': 'synth', 'waves': [['saw', 0.0, 0.7], ['square', 4.0, 0.3], ['sine', 0.0, 0.7]],
        'env': [0.003, 0.35, 0.55, 0.03], 'filter': [620.0, 2.2, 0.10, 1.1], 'drive': 1.8, 'cab': 3800.0,
        'gate': 0.9, 'base': 28, 'level': -20.5,
    },
    'pulse_bass': {
        'kind': 'synth', 'waves': [['saw', 0.0, 0.6], ['saw', 10.0, 0.5], ['sine', 0.0, 0.8]],
        'env': [0.003, 0.22, 0.35, 0.04], 'filter': [330.0, 3.0, 0.13, 2.4], 'drive': 1.5, 'cab': 0.0,
        'gate': 0.8, 'base': 28, 'level': -20.5, 'duck': 0.35,
    },
    'arp': {
        'kind': 'synth', 'waves': [['pulse12', 0.0, 0.6], ['pulse25', 6.0, 0.5]],
        'env': [0.002, 0.14, 0.12, 0.08], 'filter': [2400.0, 1.4, 0.09, 1.2], 'drive': 0.0, 'cab': 0.0,
        'gate': 0.7, 'base': 64, 'level': -28.0, 'echo': 0.35, 'reverb': 0.2,
    },
    'soft_lead': {
        'kind': 'synth', 'waves': [['triangle', 0.0, 0.8], ['sine', 5.0, 0.4], ['pulse25', -4.0, 0.14]],
        'env': [0.03, 1.4, 0.75, 0.2], 'filter': [2600.0, 0.6, 0.5, 0.7], 'drive': 0.0, 'cab': 0.0,
        'vibrato': [4.8, 14.0, 0.3], 'gate': 0.96, 'level': -20.0, 'echo': 0.32, 'reverb': 0.3,
    },
    'brass': {
        'kind': 'synth', 'waves': [['saw', 0.0, 0.6], ['saw', 12.0, 0.5], ['pulse25', -7.0, 0.3]],
        'env': [0.018, 0.7, 0.7, 0.08], 'filter': [900.0, 2.3, 0.45, 1.0], 'drive': 1.2, 'cab': 0.0,
        'vibrato': [5.4, 12.0, 0.3], 'gate': 0.88, 'level': -20.0, 'echo': 0.18, 'reverb': 0.2,
    },
    'pluck_guitar': {
        'kind': 'guitar', 'drive': 1.1, 'cab': 5200.0, 'sustain': 0.997, 'damp': 0.12, 'gate': 0.98,
        'base': 52, 'level': -25.0, 'echo': 0.2, 'reverb': 0.18,
    },
    'growl_bass': {
        'kind': 'synth', 'waves': [['saw', 0.0, 0.7], ['square', 7.0, 0.5], ['sine', 0.0, 0.6]],
        'env': [0.003, 0.4, 0.6, 0.03], 'filter': [480.0, 2.4, 0.12, 1.6], 'drive': 3.4, 'cab': 3000.0,
        'gate': 0.88, 'base': 28, 'level': -20.0,
    },
    'mallet': {
        'kind': 'synth', 'waves': [['sine', 0.0, 0.8], ['sine', 2400.0, 0.22], ['triangle', 3.0, 0.3]],
        'env': [0.002, 0.42, 0.04, 0.09], 'filter': [5200.0, 0.5, 0.1, 0.7], 'drive': 0.0, 'cab': 0.0,
        'gate': 0.95, 'level': -20.0, 'echo': 0.25, 'reverb': 0.2,
    },
    'pad': {
        'kind': 'synth', 'waves': [['saw', -11.0, 0.4], ['saw', 11.0, 0.4], ['pulse25', 0.0, 0.25]],
        'env': [0.09, 1.2, 0.8, 0.35], 'filter': [1100.0, 0.8, 0.8, 0.8], 'drive': 0.0, 'cab': 0.0,
        'gate': 0.98, 'base': 52, 'double': True, 'level': -29.0, 'reverb': 0.35,
    },
    'rock_kit': {'kind': 'drums', 'kit': 'rock', 'level': -18.0, 'reverb': 0.10},
    'electro_kit': {'kind': 'drums', 'kit': 'electro', 'level': -18.5, 'reverb': 0.12},
}

DRUM_VELOCITY = {'X': 1.0, 'x': 0.78, 'o': 0.36}
# gain and pan of each drum
DRUM_MIX = {
    'kick': (1.0, 0.0), 'snare': (0.80, 0.0), 'hat': (0.24, 0.28), 'open': (0.26, 0.28), 'ride': (0.24, -0.3),
    'crash': (0.42, -0.35), 'tom1': (0.75, -0.4), 'tom2': (0.78, 0.0), 'tom3': (0.82, 0.4), 'clap': (0.55, 0.1),
    'metal': (0.4, 0.35),
}


class SourceError(Exception):
    pass


# -------------------------
# building blocks
# -------------------------

_tables = {}


def wave_table(name: str, frequency: float, rate: float) -> list:
    """
        One cycle of a wave with only the harmonics that fit under half the rate (no aliasing).
    """
    limit = max(1, int(min(rate * 0.5, 15500.0) / max(1.0, frequency)))
    # one table for each group of close pitches
    harmonics = 1
    for count in (2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 24, 32, 40, 52, 64, 80, 110):
        if count <= limit:
            harmonics = count
    key = (name, harmonics)
    if key in _tables:
        return _tables[key]

    sine = _tables.setdefault('sine', [math.sin(2 * math.pi * n / TABLE_SIZE) for n in range(TABLE_SIZE)])
    if name == 'sine':
        return sine

    table = [0.0] * TABLE_SIZE
    duty = {'square': 0.5, 'pulse25': 0.25, 'pulse12': 0.125}.get(name)
    for h in range(1, harmonics + 1):
        # rolls the last harmonics off, so the wave does not ring
        soft = 1.0 if h == 1 else math.sin(math.pi * h / (harmonics + 1)) / (math.pi * h / (harmonics + 1))
        if name == 'saw':
            gain, turn = 0.64 / h, 0
        elif name == 'triangle':
            if h % 2 == 0:
                continue
            gain, turn = 0.81 / (h * h) * (-1 if (h // 2) % 2 else 1), 0
        elif duty is not None:
            gain, turn = 1.27 / h * math.sin(math.pi * h * duty), TABLE_SIZE // 4
        else:
            raise SourceError(f"unknown wave '{name}'")
        gain *= soft
        if abs(gain) < 1e-6:
            continue
        for n in range(TABLE_SIZE):
            table[n] += gain * sine[(n * h + turn) % TABLE_SIZE]
    _tables[key] = table
    return table


def filter_factors(cutoff: float, q: float, rate: float) -> tuple:
    g = math.tan(math.pi * min(max(cutoff, 15.0), rate * 0.46) / rate)
    a1 = 1.0 / (1.0 + g * (g + 1.0 / q))
    return a1, g * a1, g * g * a1


def run_filter(samples, kind: str, cutoff, q: float = 0.7, rate: float = RATE) -> list:
    """
        Two-pole filter ('low', 'high' or 'band'); the cutoff is a number or a function of seconds.
    """
    out = []
    ic1 = ic2 = 0.0
    k = 1.0 / q
    moving = callable(cutoff)
    a1, a2, a3 = filter_factors(cutoff(0.0) if moving else cutoff, q, rate)
    for start in range(0, len(samples), BLOCK):
        if moving:
            a1, a2, a3 = filter_factors(cutoff(start / rate), q, rate)
        part = samples[start:start + BLOCK] if moving else samples
        for x in part:
            v3 = x - ic2
            v1 = a1 * ic1 + a2 * v3
            v2 = ic2 + a2 * ic1 + a3 * v3
            ic1 = 2.0 * v1 - ic1
            ic2 = 2.0 * v2 - ic2
            if kind == 'low':
                out.append(v2)
            elif kind == 'band':
                out.append(v1 * k)
            else:
                out.append(x - k * v1 - v2)
        if not moving:
            break
    return out


def halve_rate(samples: list) -> list:
    samples = run_filter(samples, 'low', 12500.0, 0.7, RATE * 2)
    return [0.5 * (a + b) for a, b in zip(samples[0::2], samples[1::2])]


def amp(samples: list, drive: float, cab: float) -> list:
    """
        Guitar amp: overdrive at twice the rate, then the dull and narrow speaker at the normal one.
    """
    tanh = math.tanh
    # a little bias gives the even harmonics of a tube
    offset = tanh(0.12)
    samples = halve_rate([tanh(drive * x + 0.12) - offset for x in samples])
    samples = run_filter(samples, 'high', 75.0)
    if cab:
        body = run_filter(samples, 'band', cab * 0.55, 0.9)
        samples = run_filter([a + 0.45 * b for a, b in zip(samples, body)], 'low', cab, 0.75)
        samples = run_filter(samples, 'low', cab * 1.25, 0.6)
    return samples


def frequency_of(pitch: float) -> float:
    return 440.0 * 2.0 ** ((pitch - 69.0) / 12.0)


# -------------------------
# instruments (each returns the mono samples of one note)
# -------------------------

def synth_note(voice: dict, pitches: tuple, seconds: float, slide_from=None, seed: int = 0) -> list:
    drive = voice.get('drive', 0.0)
    cab = voice.get('cab', 0.0)
    rate = RATE * 2 if drive else RATE
    attack, decay, sustain, release = voice['env']
    cutoff, opening, filter_decay, q = voice['filter']
    speed, depth, delay = voice.get('vibrato', (0.0, 0.0, 0.0))
    total = int((seconds + release) * rate)

    parts = []
    for pitch in pitches:
        for index, (name, cents, gain) in enumerate(voice['waves']):
            # a doubled voice is a little out of tune with its pair
            shift = cents + seed * (4.0 if index % 2 else -4.0)
            base = frequency_of(pitch + shift / 100.0)
            table = wave_table(name, base * 1.03, rate)
            phase = (index * 0.37 + seed * 0.21 + pitch * 0.13) % 1.0 * TABLE_SIZE if name != 'sine' else 0.0
            parts.append([table, base * TABLE_SIZE / rate, phase, gain / len(pitches) ** 0.7])

    out = []
    ic1 = ic2 = 0.0
    mask = TABLE_SIZE - 1
    volume = 0.0
    for start in range(0, total, BLOCK):
        time = start / rate
        bend = 0.0
        if depth and time > delay:
            bend = depth * min(1.0, (time - delay) / 0.25) * math.sin(2 * math.pi * speed * (time - delay))
        if slide_from is not None and time < 0.07:
            bend += (slide_from - pitches[0]) * 100.0 * (1.0 - time / 0.07) ** 2
        ratio = 2.0 ** (bend / 1200.0)

        # volume at the end of this block
        end = (start + BLOCK) / rate
        if end < attack:
            target = end / attack
        else:
            target = sustain + (1.0 - sustain) * math.exp(-3.0 * (end - attack) / decay)
        if end > seconds:
            target *= max(0.0, 1.0 - (end - seconds) / release) ** 1.5
        slope = (target - volume) / BLOCK

        a1, a2, a3 = filter_factors(cutoff * 2.0 ** (opening * math.exp(-3.0 * time / filter_decay)), q, rate)
        count = min(BLOCK, total - start)
        mix = [0.0] * count
        for part in parts:
            table, step, phase, gain = part
            step *= ratio
            mix = [m + gain * table[int(phase + step * n) & mask] for n, m in enumerate(mix)]
            part[2] = (phase + step * count) % TABLE_SIZE
        for x in mix:
            v3 = x - ic2
            v1 = a1 * ic1 + a2 * v3
            v2 = ic2 + a2 * ic1 + a3 * v3
            ic1 = 2.0 * v1 - ic1
            ic2 = 2.0 * v2 - ic2
            volume += slope
            out.append(v2 * volume)

    if drive:
        out = amp(out, drive, cab)
    return fade_ends(out)


def guitar_note(voice: dict, pitches: tuple, seconds: float, muted: bool = False, seed: int = 0) -> list:
    """
        Plucked strings (Karplus-Strong), all through the same amp.
    """
    rate = RATE * 2
    if muted:
        seconds = min(seconds, 0.13)
    total = int((seconds + 0.03) * rate)
    damp = 0.5 if muted else voice['damp']
    out = [0.0] * total
    for index, pitch in enumerate(pitches):
        noise = random.Random(int(pitch * 10) * 7 + seed * 1000 + muted)
        period = rate / frequency_of(pitch + (seed * 0.05 - 0.02 * index))
        size = int(period - damp)
        part = period - damp - size
        # loses the same share of its sound per second at any pitch
        keep = (0.80 if muted else voice['sustain']) ** (period / 390.0)
        pick = run_filter([noise.uniform(-1.0, 1.0) for _ in range(size + 3)], 'low', 2600.0 if muted else 5200.0, 0.7, rate)
        # plucked near the bridge: removes one harmonic out of seven
        near = size // 7
        line = [a - pick[n - near] for n, a in enumerate(pick)]
        middle = sum(line) / len(line)
        line = [x - middle for x in line]
        w0, w1, w2 = keep * (1 - damp) * (1 - part), keep * ((1 - damp) * part + damp * (1 - part)), keep * damp * part
        append = line.append
        for n in range(size + 3, total + 3):
            append(w0 * line[n - size] + w1 * line[n - size - 1] + w2 * line[n - size - 2])
        gain = 0.9 / len(pitches) ** 0.5
        # the strings are hit one after the other
        late = index * int(0.004 * rate)
        for n in range(late, total):
            out[n] += gain * line[n - late]
    # tight low end before the amp
    out = run_filter(out, 'high', 130.0, 0.7, rate)
    out = amp(out, voice['drive'] * (0.8 if muted else 1.0), voice['cab'])
    release = int(0.03 * RATE)
    for n in range(release):
        out[len(out) - release + n] *= 1.0 - n / release
    return fade_ends(out)


def fade_ends(samples: list, count: int = 24) -> list:
    count = min(count, len(samples) // 2)
    for n in range(count):
        samples[n] *= n / count
        samples[-1 - n] *= n / count
    return samples


def noise_list(count: int, seed: int) -> list:
    noise = random.Random(seed)
    return [noise.uniform(-1.0, 1.0) for _ in range(count)]


def sweep(count: int, high: float, low: float, fall: float) -> list:
    """
        Sine that falls from one pitch to another.
    """
    out = []
    phase = 0.0
    for n in range(count):
        phase += (low + (high - low) * math.exp(-n / RATE / fall)) / RATE
        out.append(math.sin(2 * math.pi * phase))
    return out


def decay_by(samples: list, seconds: float) -> list:
    factor = math.exp(-1.0 / (seconds * RATE))
    gain = 1.0
    out = []
    for x in samples:
        out.append(x * gain)
        gain *= factor
    return out


def drum_hit(name: str, kit: str) -> list:
    electro = kit == 'electro'
    if name == 'kick':
        count = int(RATE * 0.32)
        body = decay_by(sweep(count, 230.0 if electro else 190.0, 47.0 if electro else 54.0, 0.028), 0.10 if electro else 0.085)
        click = decay_by(run_filter(noise_list(count, 1), 'band', 3200.0, 0.8), 0.006)
        return fade_ends([math.tanh(1.9 * b + 1.1 * c) for b, c in zip(body, click)], 8)
    if name == 'snare':
        count = int(RATE * 0.34)
        body = decay_by(sweep(count, 330.0, 188.0, 0.018), 0.055)
        noise = run_filter(run_filter(noise_list(count, 2), 'high', 900.0), 'low', 8500.0)
        snap = decay_by(noise, 0.022)
        rattle = decay_by(noise, 0.085 if electro else 0.07)
        return fade_ends([math.tanh(1.1 * b + 1.2 * s + 0.75 * r) for b, s, r in zip(body, snap, rattle)], 6)
    if name in ('hat', 'open', 'ride', 'crash', 'metal'):
        length, fall, low = {'hat': (0.09, 0.018, 7000.0), 'open': (0.34, 0.10, 6500.0), 'ride': (0.5, 0.13, 5200.0),
                             'crash': (1.9, 0.50, 3400.0), 'metal': (0.4, 0.09, 1500.0)}[name]
        count = int(RATE * length)
        ratios = (2.0, 3.0, 4.16, 5.43, 6.79, 8.21)
        base = {'ride': 410.0, 'crash': 317.0, 'metal': 196.0}.get(name, 540.0)
        ring = [0.0] * count
        for ratio in ratios:
            step = base * ratio / RATE
            ring = [r + (1.0 if (n * step) % 1.0 < 0.5 else -1.0) for n, r in enumerate(ring)]
        ring_gain = {'ride': 0.16, 'crash': 0.07, 'metal': 0.2}.get(name, 0.09)
        source = [ring_gain * r + 0.8 * x for r, x in zip(ring, noise_list(count, 3))]
        if name == 'metal':
            source = [ring_gain * r + 0.2 * x for r, x in zip(ring, noise_list(count, 3))]
        return fade_ends(decay_by(run_filter(run_filter(source, 'high', low), 'high', low * 0.8), fall), 6)
    if name in ('tom1', 'tom2', 'tom3'):
        low = {'tom1': 165.0, 'tom2': 122.0, 'tom3': 88.0}[name]
        count = int(RATE * 0.45)
        body = decay_by(sweep(count, low * 1.9, low, 0.035), 0.12)
        skin = decay_by(run_filter(noise_list(count, 4), 'band', 1500.0, 0.7), 0.02)
        return fade_ends([math.tanh(1.5 * b + 0.7 * s) for b, s in zip(body, skin)], 8)
    if name == 'clap':
        count = int(RATE * 0.28)
        noise = run_filter(noise_list(count, 5), 'band', 1500.0, 1.1)
        out = []
        for n, x in enumerate(noise):
            time = n / RATE
            burst = max(math.exp(-(time - late) / 0.007) if time >= late else 0.0 for late in (0.0, 0.011, 0.022))
            out.append(1.6 * x * max(burst, math.exp(-(time - 0.03) / 0.07) if time > 0.03 else 0.0))
        return fade_ends(out, 6)
    raise SourceError(f"unknown drum '{name}'")


# -------------------------
# reading a song
# -------------------------

def parse_pitch(text: str) -> int:
    match = re.fullmatch(r'([A-G])([#b]?)(-?\d)', text)
    if not match:
        raise SourceError(f"bad note '{text}'")
    return NOTE_NAMES[match[1]] + {'#': 1, 'b': -1, '': 0}[match[2]] + 12 * (int(match[3]) + 1)


def parse_chord(text: str) -> dict:
    match = re.fullmatch(r'([A-G][#b]?)([a-z0-9]*)(!?)', text)
    if not match or match[2] not in CHORDS:
        raise SourceError(f"bad chord '{text}'")
    root = parse_pitch(match[1] + '-1') % 12
    return {'name': text, 'root': root, 'tones': CHORDS[match[2]], 'marked': bool(match[3])}


def parse_harmony(text: str) -> list:
    """
        [(first step, steps, chord)] of a section.
    """
    out = []
    step = 0
    for bar in text.split('|'):
        parts = bar.split()
        used = 0
        for part in parts:
            name, _, length = part.partition(':')
            length = int(length) if length else STEPS_PER_BAR // len(parts)
            out.append((step, length, parse_chord(name)))
            step += length
            used += length
        if used != STEPS_PER_BAR:
            raise SourceError(f"the bar '{bar.strip()}' has {used} sixteenths")
    return out


def chord_at(harmony: list, step: int) -> dict:
    for first, length, chord in harmony:
        if first <= step < first + length:
            return chord
    return harmony[-1][2]


def chord_pitch(chord: dict, index: int, base: int) -> int:
    """
        The chord tones going up from the first root at or above the base.
    """
    root = base + (chord['root'] - base) % 12
    tones = chord['tones']
    return root + tones[index % len(tones)] + 12 * (index // len(tones))


def pattern_steps(text) -> int:
    if isinstance(text, dict):
        return max(len(grid) for grid in text.values())
    if is_grid(text):
        return len(text.replace(' ', ''))
    return sum(int(token.rpartition('/')[2]) for token in text.split())


def is_grid(text: str) -> bool:
    return re.fullmatch(r'[Xx.\- ]+', text) is not None and '/' not in text


def read_notes(text: str, start: int, harmony: list, base: int) -> list:
    """
        Notes of one pattern: dicts with step, steps, pitches, and how to play them.
    """
    notes = []
    if is_grid(text):
        text = text.replace(' ', '')
        for index, mark in enumerate(text):
            if mark not in 'Xx':
                continue
            length = 1
            while index + length < len(text) and text[index + length] == '-':
                length += 1
            chord = chord_at(harmony, start + index)
            notes.append({'step': start + index, 'steps': length, 'chord': chord, 'muted': mark == 'x', 'marked': True})
        return notes

    step = start
    for token in text.split():
        name, _, length = token.rpartition('/')
        length = int(length)
        note = {'step': step, 'steps': length, 'slide': name.startswith('~'), 'marked': '!' in name, 'short': name.endswith('.')}
        name = name.strip('~.').replace('!', '')
        chord = chord_at(harmony, step)
        step += length
        if name == '-':
            continue
        if name in 'RTFSO':
            index = {'R': 0, 'T': 1, 'F': 2, 'S': 3, 'O': len(chord['tones'])}[name]
            note['pitches'] = (chord_pitch(chord, index, base),)
            note['marked'] = True
        elif name in '12345678':
            note['pitches'] = (chord_pitch(chord, int(name) - 1, base),)
            note['marked'] = True
        else:
            note['pitches'] = (parse_pitch(name),)
            note['written'] = True
        notes.append(note)
    return notes


def scale_notes(song: dict) -> set:
    root = parse_pitch(song['key'] + '-1') % 12
    return {(root + tone) % 12 for tone in SCALES[song['scale']]}


def second_voice(notes: list, harmony: list, scale: set) -> list:
    """
        A voice under the melody: a chord tone below the long notes, a third of the scale below the short ones.
    """
    out = []
    for note in notes:
        pitch = note['pitches'][0]
        chord = chord_at(harmony, note['step'])
        tones = {(chord['root'] + tone) % 12 for tone in chord['tones']}
        allowed = tones if note['steps'] >= 3 or note['step'] % 4 == 0 or chord['marked'] else scale
        low = pitch - 3
        while low % 12 not in allowed:
            low -= 1
        out.append(dict(note, pitches=(low,), written=False, marked=True, slide=False))
    return out


def voice_settings(song: dict, name: str) -> dict:
    own = song['voices'][name]
    if own['preset'] not in PRESETS:
        raise SourceError(f"unknown preset '{own['preset']}'")
    return {'swing': song.get('swing', 0.5), **PRESETS[own['preset']], **own}


def read_song(song: dict) -> dict:
    """
        Puts every section in its place: {'steps', 'harmony', 'notes': {voice: [...]}, 'drums': [(step, drum, mark)]}.
    """
    out = {'harmony': [], 'notes': {name: [] for name in song['voices'] if name != 'drums'}, 'drums': [], 'sections': []}
    start = 0
    for section_name in song['order']:
        section = song['sections'][section_name]
        harmony = [(start + step, length, chord) for step, length, chord in parse_harmony(section['harmony'])]
        steps = sum(length for _, length, _ in harmony)
        out['harmony'] += harmony
        out['sections'].append((section_name, start))
        for voice, names in section.items():
            if voice == 'harmony':
                continue
            if voice not in song['voices']:
                raise SourceError(f"section '{section_name}' uses the unknown voice '{voice}'")
            if names.startswith('thirds:'):
                source = [note for note in out['notes'][names[7:]] if note['step'] >= start]
                out['notes'][voice] += second_voice(source, harmony, scale_notes(song))
                continue
            patterns = song['patterns'][voice]
            step = start
            names = names.split()
            index = 0
            while step < start + steps:
                name = names[index % len(names)]
                index += 1
                if name == '-':
                    step += STEPS_PER_BAR
                    continue
                if name not in patterns:
                    raise SourceError(f"'{section_name}' uses the unknown pattern '{name}' of '{voice}'")
                pattern = patterns[name]
                if pattern_steps(pattern) % STEPS_PER_BAR:
                    raise SourceError(f"pattern '{name}' of '{voice}' has {pattern_steps(pattern)} sixteenths")
                if voice == 'drums':
                    for drum, grid in pattern.items():
                        out['drums'] += [(step + n, drum, mark) for n, mark in enumerate(grid) if mark in DRUM_VELOCITY]
                else:
                    out['notes'][voice] += read_notes(pattern, step, harmony, voice_settings(song, voice).get('base', 60))
                step += pattern_steps(pattern)
            if step != start + steps:
                raise SourceError(f"the patterns of '{voice}' in '{section_name}' do not end with it")
        start += steps
    out['steps'] = start
    return out


# -------------------------
# rendering a song
# -------------------------

def mix_in(bus: array, samples, start: int, gain: float = 1.0):
    """
        Adds samples to a bus that is a circle: what passes the end goes on at the start.
    """
    size = len(bus)
    start %= size
    done = 0
    while done < len(samples):
        count = min(len(samples) - done, size - start)
        part = samples if count == len(samples) else samples[done:done + count]
        if gain != 1.0:
            part = [gain * x for x in part]
        bus[start:start + count] = array('d', map(add, bus[start:start + count], part))
        done += count
        start = 0


def pan_gains(pan: float) -> tuple:
    angle = (pan + 1.0) * math.pi / 4.0
    return math.cos(angle) * 1.414, math.sin(angle) * 1.414


def swung(step: float, swing: float) -> float:
    """
        Place of a sixteenth, in sixteenths, once the beats swing.
    """
    beat, place = divmod(step, STEPS_PER_BEAT)
    half = STEPS_PER_BEAT / 2
    if place < half:
        return beat * STEPS_PER_BEAT + place * 2 * swing
    return beat * STEPS_PER_BEAT + STEPS_PER_BEAT * swing + (place - half) * 2 * (1.0 - swing)


def render_voice(voice: dict, notes: list, size: int, step_time: float, seed: int) -> array:
    """
        One voice, dry and mono; a doubled voice is played twice, with another seed on each side.
    """
    bus = array('d', bytes(8 * size))
    cache = {}
    last = None
    swing = voice.get('swing', 0.5)
    for note in notes:
        first = swung(note['step'], swing)
        seconds = (swung(note['step'] + note['steps'], swing) - first) * step_time * (0.45 if note.get('short') else voice['gate'])
        if 'chord' in note:
            chord = note['chord']
            if voice['kind'] == 'guitar':
                # power chord: root, fifth, octave
                root = chord_pitch(chord, 0, voice['base'])
                fifth = 6 if chord['tones'][:3] == (0, 3, 6) else 7
                pitches = (root, root + fifth) if note['muted'] else (root, root + fifth, root + 12)
            else:
                pitches = tuple(sorted(voice['base'] + (chord['root'] + tone - voice['base']) % 12 for tone in chord['tones']))
        else:
            pitches = note['pitches']
        slide = last if note.get('slide') else None
        last = pitches[0]
        key = (pitches, round(seconds, 4), slide, note.get('muted', False))
        if key not in cache:
            if voice['kind'] == 'guitar':
                cache[key] = guitar_note(voice, pitches, seconds, note.get('muted', False), seed)
            else:
                cache[key] = synth_note(voice, pitches, seconds, slide, seed)
        start = round(first * step_time * RATE)
        mix_in(bus, cache[key], start)
    return bus


def render_drums(voice: dict, hits: list, size: int, step_time: float, seed: int) -> array:
    """
        One side of the kit (seed 0 = left, 1 = right).
    """
    bus = array('d', bytes(8 * size))
    cache = {}
    for step, drum, mark in hits:
        if drum not in DRUM_MIX:
            raise SourceError(f"unknown drum '{drum}'")
        if drum not in cache:
            cache[drum] = drum_hit(drum, voice['kit'])
        gain, pan = DRUM_MIX[drum]
        gain *= DRUM_VELOCITY[mark] * voice.get('gains', {}).get(drum, 1.0)
        mix_in(bus, cache[drum], round(swung(step, voice.get('swing', 0.5)) * step_time * RATE), gain * pan_gains(pan)[seed])
    return bus


def duck(bus: array, kicks: list, step_time: float, depth: float):
    """
        Lowers a voice for a moment on every kick.
    """
    count = int(0.16 * RATE)
    curve = [1.0 - depth * (1.0 - n / count) ** 1.5 * min(1.0, n / 60) for n in range(count)]
    size = len(bus)
    for step in kicks:
        start = round(step * step_time * RATE) % size
        for n in range(min(count, size - start)):
            bus[start + n] *= curve[n]


def raw_input(channels: int) -> list:
    return ['-f', 'f32le', '-ar', str(RATE), '-ac', str(channels), '-i', 'pipe:0']


def run_ffmpeg(arguments: list, data: bytes) -> subprocess.CompletedProcess:
    """
        Everything goes through pipes: ffmpeg from a snap cannot open files in the temp folder.
    """
    result = subprocess.run(['ffmpeg', '-hide_banner', *arguments], input=data, capture_output=True)
    if result.returncode:
        raise SourceError(f"ffmpeg: {result.stderr.decode()[-400:]}")
    return result


def loudness(data: bytes, channels: int = 2, encoded: bool = False) -> tuple:
    """
        Loudness (LUFS), and the true peak (dB) of an encoded file.
    """
    text = run_ffmpeg([*(['-i', 'pipe:0'] if encoded else raw_input(channels)), '-af', f"ebur128=peak={'true' if encoded else 'none'}:framelog=verbose", '-f', 'null', '-'], data).stderr.decode()
    text = text[text.rindex('Summary:'):]
    peak = re.search(r'Peak:\s+(-?[\d.]+|-inf)', text)
    return float(re.search(r'I:\s+(-?[\d.]+|-inf)', text)[1]), float(peak[1]) if peak else 0.0


def song_size(song: dict, data: dict) -> tuple:
    """
        Samples of the loop, and seconds per sixteenth (the tempo moves a hair, so the file ends exactly on the loop).
    """
    size = round(data['steps'] * 60.0 / song['bpm'] / STEPS_PER_BEAT * RATE / MUSIC_FRAME) * MUSIC_FRAME
    return size, size / RATE / data['steps']


def song_parts(song: dict) -> list:
    """
        (voice, seed, pan) of everything that is rendered on its own: two sides for the drums and the doubled voices.
    """
    out = []
    for name in song['voices']:
        voice = voice_settings(song, name)
        if name == 'drums':
            out += [(name, 0, -1.0), (name, 1, 1.0)]
        elif voice.get('double'):
            out += [(name, 0, -0.8), (name, 1, 0.8)]
        else:
            out.append((name, 0, voice.get('pan', 0.0)))
    return out


def part_path(song: dict, data: dict, name: str, seed: int, work: Path) -> Path:
    """
        The file of a rendered voice, named after all that changes its samples.
    """
    voice = {key: value for key, value in voice_settings(song, name).items() if key not in ('level', 'pan', 'echo', 'reverb')}
    notes = data['drums'] if name == 'drums' else data['notes'][name]
    kicks = data['drums'] if voice.get('duck') else None
    code = hashlib.sha1(Path(__file__).read_bytes()).hexdigest()
    text = json.dumps([code, voice, notes, kicks, seed, song_size(song, data)], sort_keys=True)
    return work / (hashlib.sha1(text.encode()).hexdigest()[:20] + '.part')


def render_part(job: tuple):
    """
        One voice, dry and mono, saved in the work folder.
    """
    source, name, seed, work = job
    song = json.loads(source.read_text())
    data = read_song(song)
    path = part_path(song, data, name, seed, work)
    if path.exists():
        return
    size, step_time = song_size(song, data)
    voice = voice_settings(song, name)
    if name == 'drums':
        bus = render_drums(voice, data['drums'], size, step_time, seed)
    else:
        bus = render_voice(voice, data['notes'][name], size, step_time, seed)
    if voice.get('duck'):
        kicks = [step for step, drum, mark in data['drums'] if drum == 'kick' and mark != 'o']
        duck(bus, kicks, step_time, voice['duck'])
    part = path.with_suffix('.tmp')
    part.write_bytes(array('f', bus).tobytes())
    part.rename(path)


def mix_filter(song: dict, parts: list, levels: list, step_time: float) -> str:
    """
        The mixing desk, as an ffmpeg filter: levels and pans, an echo in time with the song, and a small room.
    """
    dry, echo, room = ([[], []], [[], []], [[], []])
    for index, ((name, _, pan), gain) in enumerate(zip(parts, levels)):
        voice = voice_settings(song, name)
        for side, pan_gain in enumerate(pan_gains(pan)):
            dry[side].append(f'{gain * pan_gain:.5f}*c{index}')
            echo[side].append(f"{gain * pan_gain * voice.get('echo', 0.0):.5f}*c{index}")
            room[side].append(f"{gain * voice.get('reverb', 0.0):.5f}*c{index}")
    desk = lambda sides: f"pan=stereo|c0={'+'.join(sides[0])}|c1={'+'.join(sides[1])}"
    # one dotted eighth to one side, twice that to the other
    delay = 3 * step_time * 1000
    # each pass of the room adds a late copy of all the echoes so far
    passes = ''.join(f',aecho=1:1:{first}|{second}:{gain}|{gain * 0.7:.3f}'
                     for first, second, gain in ((11, 17, 0.5), (23, 31, 0.45), (41, 59, 0.4), (73, 97, 0.3)))
    return (f"[0:a]asplit=3[a][b][c];[a]{desk(dry)}[dry];"
            f"[b]{desk(echo)},adelay={delay:.0f}|{2 * delay:.0f},volume=1[echo];"
            f"[c]{desk(room)},highpass=f=260,lowpass=f=4200,adelay=12|19{passes}[room];"
            f"[dry][echo][room]amix=inputs=3:duration=first,volume=3")


def ogg_checksum(page: bytes) -> int:
    value = 0
    for byte in page:
        value ^= byte << 24
        for _ in range(8):
            value = ((value << 1) ^ 0x04c11db7 if value & 0x80000000 else value << 1) & 0xffffffff
    return value


def cut_ogg(data: bytes, size: int) -> bytes:
    """
        Writes the exact number of samples in the last page: the encoder may leave some silence after
        them, and a player stops where that page says.
    """
    start = data.rindex(b'OggS')
    page = bytearray(data[start:])
    page[6:14] = size.to_bytes(8, 'little')
    page[22:26] = bytes(4)
    page[22:26] = ogg_checksum(page).to_bytes(4, 'little')
    return data[:start] + bytes(page)


def ogg_samples(data: bytes) -> int:
    """
        Length of an Ogg file as the game reads it, from its last page.
    """
    start = data.rindex(b'OggS')
    return int.from_bytes(data[start + 6:start + 14], 'little')


def render_song(source: Path, export: Path, work: Path) -> str:
    song = json.loads(source.read_text())
    data = read_song(song)
    size, step_time = song_size(song, data)
    parts = song_parts(song)
    count = len(parts)
    # one pipe with every voice as a channel
    lead_in = 4 * RATE
    floats = array('f', bytes(4 * count * (size + lead_in)))
    loops = song.get('loop', True)
    silence = array('f', bytes(4 * lead_in))
    power = {}
    for index, (name, seed, _) in enumerate(parts):
        bus = array('f')
        bus.frombytes(part_path(song, data, name, seed, work).read_bytes())
        # the mix hears the end of the loop before its start, so the two meet
        floats[index::count] = (bus[-lead_in:] if loops else silence) + bus
        # loudness of a voice in the middle of the stereo, both sides of a doubled one together
        found, _ = loudness(bus.tobytes(), channels=1)
        power[name] = power.get(name, 0.0) + 10.0 ** ((found + 3.01) / 10.0)
    levels = [10.0 ** (voice_settings(song, name)['level'] / 20.0) / math.sqrt(max(power[name], 1e-7)) for name, _, _ in parts]

    keep = f'atrim=start_sample={lead_in},asetpts=PTS-STARTPTS'
    glue = 'highpass=f=32,acompressor=threshold=0.18:ratio=2.2:attack=12:release=140:makeup=1'
    desk = f'{mix_filter(song, parts, levels, step_time)},{glue},{keep}'
    glued = run_ffmpeg([*raw_input(count), '-filter_complex', desk, '-f', 'f32le', '-ac', '2', 'pipe:1'], floats.tobytes()).stdout
    gain = MUSIC_LOUDNESS - loudness(glued)[0]
    ceiling = 10.0 ** ((MUSIC_PEAK - 0.8) / 20.0)
    # the limiter takes a little loudness away: corrected once if it matters
    for _ in range(2):
        limit = f'volume={gain:.3f}dB,alimiter=limit={ceiling:.4f}:attack=4:release=60:level=disabled,{keep}'
        final = run_ffmpeg([*raw_input(2), '-af', limit, '-f', 'f32le', 'pipe:1'], (glued[-lead_in * 8:] if loops else bytes(lead_in * 8)) + glued).stdout
        missing = MUSIC_LOUDNESS - loudness(final)[0]
        if abs(missing) < 0.15:
            break
        gain += missing
    encode = ['-c:a', 'libvorbis', '-q:a', '1.5', '-fflags', '+bitexact', '-f', 'ogg', 'pipe:1']
    export.write_bytes(cut_ogg(run_ffmpeg([*raw_input(2), *encode], final).stdout, size))
    return f"{source.stem}: {size / RATE:.1f} s, {export.stat().st_size // 1024} KB"


# -------------------------
# rendering an effect
# -------------------------

def curve(points, seconds: float, exponential: bool = False) -> float:
    """
        Value of [[time, value], ...] (or of one number) at a time.
    """
    if isinstance(points, (int, float)):
        return points
    if seconds <= points[0][0]:
        return points[0][1]
    for (t0, v0), (t1, v1) in zip(points, points[1:]):
        if seconds < t1:
            ratio = (seconds - t0) / (t1 - t0)
            return v0 * (v1 / v0) ** ratio if exponential else v0 + (v1 - v0) * ratio
    return points[-1][1]


def render_layer(layer: dict, seconds: float) -> list:
    """
        One layer: wave ('noise', 'sine', 'saw', 'square', 'pulse25', 'pulse12', 'triangle'), pitch in hertz,
        volume, filter {type, cutoff, q}, drive, start, wobble [hertz, depth 0..1] of the volume,
        vibrato [hertz, semitones], gain, seed. Pitch, volume and cutoff are numbers or [[time, value], ...].
    """
    total = int(seconds * RATE)
    start = int(layer.get('start', 0.0) * RATE)
    count = total - start
    if layer['wave'] == 'noise':
        out = noise_list(count, layer.get('seed', 1))
    else:
        out = []
        speed, depth = layer.get('vibrato', (0.0, 0.0))
        highest = layer['pitch'] if isinstance(layer['pitch'], (int, float)) else max(v for _, v in layer['pitch'])
        table = wave_table(layer['wave'], highest * 2 ** (depth / 12.0), RATE)
        phase = 0.0
        for first in range(0, count, BLOCK):
            time = first / RATE
            pitch = curve(layer['pitch'], time, True) * 2.0 ** (depth * math.sin(2 * math.pi * speed * time) / 12.0)
            step = pitch * TABLE_SIZE / RATE
            for n in range(min(BLOCK, count - first)):
                out.append(table[int(phase) % TABLE_SIZE])
                phase += step
            phase %= TABLE_SIZE
    for shape in layer.get('filters', [layer['filter']] if 'filter' in layer else []):
        cutoff = shape['cutoff']
        out = run_filter(out, shape['type'], cutoff if isinstance(cutoff, (int, float)) else lambda t, c=cutoff: curve(c, t, True), shape.get('q', 0.7))
    if layer.get('drive'):
        out = [math.tanh(layer['drive'] * x) for x in out]
    speed, depth = layer.get('wobble', (0.0, 0.0))
    gain = layer.get('gain', 1.0)
    volume = layer.get('volume', 1.0)
    level = curve(volume, 0.0) * gain
    for first in range(0, count, BLOCK):
        time = (first + BLOCK) / RATE
        target = curve(volume, time) * gain * (1.0 - depth * (0.5 + 0.5 * math.sin(2 * math.pi * speed * time)))
        slope = (target - level) / BLOCK
        for n in range(first, min(first + BLOCK, count)):
            out[n] *= level
            level += slope
        level = target
    return [0.0] * start + out


def render_engine(sound: dict) -> list:
    """
        A sheet of short loops, one per rpm step. Every loop has the same length and a whole number of
        turns, so any loop can follow any other one. 'fire': explosions per second of the first and the
        last step; 'cylinders': strength of each explosion, and 'uneven' how much it changes; 'pipes': [hertz, fall in seconds, gain] of
        the exhaust, which do not move with the rpm.
    """
    steps, size = sound['steps'], sound['samples']
    turn = len(sound['cylinders'])
    noise = random.Random(5)
    out = []
    for step in range(steps):
        ratio = step / (steps - 1)
        wanted = sound['fire'][0] + (sound['fire'][1] - sound['fire'][0]) * ratio
        count = max(1, round(wanted * size / RATE / turn)) * turn
        # one explosion: rings in every pipe, brighter with more rpm
        length = int(0.05 * RATE)
        burst = [0.0] * length
        for index, (hertz, fall, gain) in enumerate(sound['pipes']):
            gain *= 1.0 + ratio * sound['bright'] * index
            for n in range(length):
                burst[n] += gain * math.exp(-n / RATE / fall) * math.sin(2 * math.pi * hertz * n / RATE)
        hiss = [x * math.exp(-n / RATE / 0.004) for n, x in enumerate(noise_list(length, 9))]
        loop = [0.0] * size
        for index in range(count):
            # the later explosions never fall exactly in time
            first = index * size / count + (noise.uniform(-1.0, 1.0) * sound['rough'] * size / count if index else 0.0)
            strength = sound['cylinders'][index % turn] * (1.0 + noise.uniform(-1.0, 1.0) * sound['uneven'])
            for n in range(length):
                loop[(int(first) + n) % size] += strength * (burst[n] + sound['hiss'] * hiss[n])
        middle = sum(loop) / size
        # rms of the loop set to one value before the drive, so no step jumps out
        power = math.sqrt(sum((x - middle) ** 2 for x in loop) / size)
        loop = [math.tanh(sound['drive'] * (x - middle) / power) for x in loop]
        # the exhaust box; run three times around, so the filter meets itself at the ends
        low = sound['cutoff'][0] * (sound['cutoff'][1] / sound['cutoff'][0]) ** ratio
        loop = run_filter(loop * 3, 'low', low, 0.8)[-size:]
        # every loop starts where the wave goes up through zero, so any loop can follow another one
        rises = [n for n in range(size) if loop[n - 1] < 0.0 <= loop[n]]
        # (the gentlest rise near an explosion, so the step between two loops stays small)
        gap = size / count
        near = [n for n in rises if min(n % gap, gap - n % gap) < gap / 4] or rises
        first = min(near, key=lambda n: loop[n] - loop[n - 1])
        loop = loop[first:] + loop[:first]
        gain = 0.75 + 0.25 * ratio
        out += [gain * x for x in loop]
    return out


def render_sound(source: Path, export: Path) -> str:
    sound = json.loads(source.read_text())
    if sound.get('kind') == 'engine':
        out = render_engine(sound)
    else:
        seconds = sound['seconds']
        fade = sound.get('loop_fade', 0.0)
        out = [0.0] * int((seconds + fade) * RATE)
        for layer in sound['layers']:
            out = list(map(add, out, render_layer(layer, seconds + fade)))
        if fade:
            # a loop: what comes after the end fades into the start
            size, count = int(seconds * RATE), len(out) - int(seconds * RATE)
            for n in range(count):
                ratio = n / count
                out[n] = out[n] * math.sqrt(ratio) + out[size + n] * math.sqrt(1.0 - ratio)
            out = out[:size]
        else:
            fade_ends(out, 48)
    # level: the loudest 50 ms (rms, dB), but never over the peak limit
    window = min(len(out), int(0.05 * RATE))
    power = max(sum(x * x for x in out[n:n + window]) / window for n in range(0, len(out) - window + 1, window))
    peak = max(abs(x) for x in out)
    gain = min(10.0 ** (sound['level'] / 20.0) / math.sqrt(power), 0.89 / peak)
    with wave.open(str(export), 'wb') as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes(array('h', [round(32767 * gain * x) for x in out]).tobytes())
    return f"{source.stem}: {len(out) / RATE:.2f} s, {export.stat().st_size // 1024} KB"


# -------------------------
# checks
# -------------------------

def decode(path: Path, channels: int = 1) -> array:
    out = array('f')
    out.frombytes(run_ffmpeg(['-i', 'pipe:0', '-ac', str(channels), '-ar', str(RATE), '-f', 'f32le', 'pipe:1'], path.read_bytes()).stdout)
    return out


def loop_jump(samples, size: int) -> float:
    """
        Jump from the end to the start against the largest normal step near it (over 1.0 = a click).
    """
    near = list(samples[size - 400:size]) + list(samples[:400])
    steps = [abs(b - a) for a, b in zip(near, near[1:])]
    seam = steps.pop(399)
    return seam / max(max(steps), 1e-4)


def check_notes(song: dict, data: dict) -> list:
    problems = []
    scale = scale_notes(song)
    names = ('C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B')
    where = lambda step: f"bar {step // STEPS_PER_BAR + 1} step {step % STEPS_PER_BAR}"
    for step, _, chord in data['harmony']:
        outside = [names[(chord['root'] + t) % 12] for t in chord['tones'] if (chord['root'] + t) % 12 not in scale]
        if outside and not chord['marked']:
            problems.append(f"{where(step)}: chord {chord['name']} leaves the scale ({', '.join(outside)})")
    for voice, notes in data['notes'].items():
        for note in notes:
            if 'pitches' not in note:
                continue
            for pitch in note['pitches']:
                name = names[pitch % 12]
                if pitch % 12 not in scale and not note['marked']:
                    problems.append(f"{where(note['step'])}: {voice} {name} is out of the scale")
                chord = chord_at(data['harmony'], note['step'])
                tones = {(chord['root'] + t) % 12 for t in chord['tones']}
                if note['step'] % 8 == 0 and pitch % 12 not in tones and (pitch - 1) % 12 in tones:
                    problems.append(f"{where(note['step'])}: {voice} {name} clashes with {chord['name']}")
    return problems


def check_twins(sources: list) -> list:
    """
        Songs that share a melody (four bars in a row, in any key) or a pair of drum and bass patterns.
        A song says on purpose with 'quotes': "<song>" that it uses another one's theme.
    """
    melodies, grooves, problems = {}, {}, []
    for source in sources:
        song = json.loads(source.read_text())
        if not song.get('loop', True):
            continue
        data = read_song(song)
        for voice, notes in data['notes'].items():
            line = [(note['step'], note['pitches'][0]) for note in notes if note.get('written')]
            for first in range(0, data['steps'], 4 * STEPS_PER_BAR):
                part = [(step - first, pitch) for step, pitch in line if first <= step < first + 4 * STEPS_PER_BAR]
                if len(part) >= 8:
                    shape = tuple((step, pitch - part[0][1]) for step, pitch in part)
                    melodies.setdefault(shape, {})[source.stem] = song.get('quotes')
        bass = {re.sub(r'\s+', ' ', text) for text in song['patterns'].get('bass', {}).values()}
        for grids in song['patterns'].get('drums', {}).values():
            if 'snare' not in grids or 'kick' not in grids or 'tom3' in grids:
                continue
            for text in bass:
                grooves.setdefault((grids['kick'], grids['snare'], grids.get('hat'), grids.get('ride'), text), set()).add(source.stem)
    pairs = set()
    for found in melodies.values():
        quoted = set(found.values())
        names = [name for name, quotes in found.items() if quotes not in found and name not in quoted]
        if len(names) > 1:
            pairs.add(('melody', tuple(sorted(names))))
    pairs |= {('drums and bass', tuple(sorted(found))) for found in grooves.values() if len(found) > 1}
    return [f"same {what}: {', '.join(names)}" for what, names in sorted(pairs)]


def check_file(job: tuple) -> tuple:
    kind, source, export = job
    problems = []
    if not export.exists():
        return source.stem, ['not rendered'], ''
    # only a hint: git does not keep the dates of the files
    newer = ' (source newer than its export: render it again?)' if export.stat().st_mtime < source.stat().st_mtime else ''
    if kind == 'music':
        song = json.loads(source.read_text())
        data = read_song(song)
        problems += check_notes(song, data)
        # this ffmpeg may decode past the end of the file; the game does not
        samples = decode(export)[:ogg_samples(export.read_bytes())]
        seconds = len(samples) / RATE
        level, peak = loudness(export.read_bytes(), encoded=True)
        jump = loop_jump(samples, len(samples))
        expected = song_size(song, data)[0] / RATE
        if seconds != expected:
            problems.append(f"lasts {seconds:.3f} s, not {expected:.3f} s")
        if song.get('loop', True) and not MUSIC_SECONDS[0] <= seconds <= MUSIC_SECONDS[1]:
            problems.append(f"length {seconds:.1f} s")
        if abs(level - MUSIC_LOUDNESS) > 0.5:
            problems.append(f"loudness {level:.1f} LUFS")
        if peak > 0.0:
            problems.append(f"clips ({peak:.1f} dB)")
        if song.get('loop', True) and jump > 1.0:
            problems.append(f"click at the loop point ({jump:.1f})")
        if export.stat().st_size > MUSIC_MAX_BYTES:
            problems.append(f"{export.stat().st_size // 1024} KB")
        return source.stem, problems, f"{seconds:.1f} s, {level:.1f} LUFS, peak {peak:.1f} dB, seam {jump:.2f}, {export.stat().st_size // 1024} KB{newer}"

    sound = json.loads(source.read_text())
    samples = decode(export)
    peak = max(abs(x) for x in samples)
    info = f"{len(samples) / RATE:.2f} s, peak {20 * math.log10(peak):.1f} dB"
    if peak > 0.95:
        problems.append('clips')
    if sound.get('loop_fade'):
        jump = loop_jump(samples, len(samples))
        info += f", seam {jump:.2f}"
        if jump > 1.0:
            problems.append(f"click at the loop point ({jump:.1f})")
    if sound.get('kind') == 'engine':
        size = sound['samples']
        worst = 0.0
        for step in range(sound['steps']):
            own = samples[step * size:(step + 1) * size]
            for other in (step, step + 1):
                if other < sound['steps']:
                    following = samples[other * size:(other + 1) * size]
                    worst = max(worst, seam_between(own, following))
        info += f", seam {worst:.2f}"
        if worst > 1.0:
            problems.append(f"click between two steps ({worst:.1f})")
    return source.stem, problems, info + newer


def seam_between(first, second) -> float:
    return loop_jump(list(second[:400]) + list(first[-400:]), 800)


# -------------------------
# command line
# -------------------------

def render_file(job: tuple) -> str:
    kind, source, export, work = job
    return render_song(source, export, work) if kind == 'music' else render_sound(source, export)


def find_sources(assets: Path, names: list) -> list:
    jobs = []
    for kind, suffix in (('music', '.ogg'), ('sounds', '.wav')):
        for source in sorted((assets / kind / 'raw').glob('*.json')):
            if not names or source.stem in names:
                jobs.append((kind, source, assets / kind / (source.stem + suffix)))
    missing = set(names) - {source.stem for _, source, _ in jobs}
    if missing:
        raise SourceError(f"no source for {', '.join(sorted(missing))}")
    return jobs


def main() -> int:
    parser = argparse.ArgumentParser(description="Renders the music and the sound effects from their .json sources.")
    parser.add_argument('names', nargs='*')
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--assets', type=Path, default=Path(__file__).resolve().parents[2] / 'assets')
    parser.add_argument('--jobs', type=int, default=6)
    parser.add_argument('--work', type=Path)
    options = parser.parse_args()
    try:
        jobs = find_sources(options.assets, options.names)
        with Pool(options.jobs) as pool, tempfile.TemporaryDirectory() as work:
            work = options.work or Path(work)
            work.mkdir(parents=True, exist_ok=True)
            if not options.check:
                parts = []
                for kind, source, _ in jobs:
                    if kind == 'music':
                        song = json.loads(source.read_text())
                        parts += [(source, name, seed, work) for name, seed, _ in song_parts(song)]
                # the drums are the quickest: last, so no core waits at the end
                parts.sort(key=lambda part: part[1] == 'drums')
                for _ in pool.imap_unordered(render_part, parts):
                    pass
                for line in pool.imap(render_file, [(*job, work) for job in jobs]):
                    print(line, flush=True)
            failed = 0
            for name, problems, info in pool.imap(check_file, jobs):
                failed += bool(problems)
                print(f"{'FAIL' if problems else 'ok  '} {name}: {info}")
                for problem in problems:
                    print(f"       {problem}")
            for problem in check_twins([source for kind, source, _ in jobs if kind == 'music']):
                failed += 1
                print(f"FAIL {problem}")
        return 1 if failed else 0
    except (SourceError, KeyError, ValueError) as error:
        print(f"error: {error!r}", file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
