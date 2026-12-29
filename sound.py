"""Short sound effects for the cuts and the key words, made here from noise and tones so there is nothing to license."""

import array
import math
import random
import wave

RATE = 48000


def whoosh(seconds=.38, seed=7):
    # Noise through a two-pole low-pass whose cutoff sweeps up and back down, under a swelling envelope.
    rng, n = random.Random(seed), int(seconds * RATE)
    out, a1, a2, peak = [0.] * n, 0., 0., 1e-9
    for i in range(n):
        p = i / n
        cutoff = 350 + 5600 * math.sin(math.pi * min(1., p * 1.15)) ** 2
        k = 1 - math.exp(-2 * math.pi * cutoff / RATE)
        a1 += k * (rng.uniform(-1, 1) - a1)
        a2 += k * (a1 - a2)
        env = math.sin(math.pi / 2 * p / .62) ** 2 if p < .62 else (1 - (p - .62) / .38) ** 2
        out[i] = a2 * env
        peak = max(peak, abs(out[i]))
    return [x / peak for x in out]


def pop(seconds=.12):
    # A bubbly pop: a quick downward pitch sweep with a fast decay.
    n, phase, out = int(seconds * RATE), 0., []
    for i in range(n):
        p = i / n
        phase += 2 * math.pi * (240 + 1150 * math.exp(-p * 4.5)) / RATE
        out.append(math.sin(phase) * math.exp(-p * 5.5) * min(1., i / (.003 * RATE)))
    return out


def click(seconds=.035):
    # A soft tap as a small card appears.
    n, rng, out = int(seconds * RATE), random.Random(3), []
    for i in range(n):
        p = i / n
        out.append((.7 * math.sin(2 * math.pi * 1750 * i / RATE) + .3 * rng.uniform(-1, 1)) * math.exp(-p * 7) * min(1., i / (.001 * RATE)))
    return out


def ring(seconds=.8):
    # A phone's ring: two tones, trembling twenty times a second, with soft ends.
    n, out = int(seconds * RATE), []
    for i in range(n):
        t = i / RATE; tremble = .55 + .45 * math.sin(2 * math.pi * 20 * t)
        out.append(.5 * (math.sin(2 * math.pi * 880 * t) + math.sin(2 * math.pi * 1108 * t)) * tremble * min(1., t / .02, (seconds - t) / .12))
    return out


SOUNDS = {'whoosh': (whoosh, .17), 'pop': (pop, .28), 'click': (click, .12), 'ring': (ring, .16)}


def add_effects(voice, out, events):
    """Mix events [(seconds, 'whoosh' | 'pop')] into a 16-bit mono WAV voice track and write it to out."""
    with wave.open(str(voice)) as f:
        rate, width, channels = f.getframerate(), f.getsampwidth(), f.getnchannels()
        frames = f.getnframes()
        samples = array.array('h', f.readframes(frames))
    if width != 2 or channels != 1 or rate != RATE:
        raise ValueError('Expected 48 kHz 16-bit mono narration')
    cache = {}
    for at, kind in events:
        make, gain = SOUNDS[kind]
        sound = cache.setdefault(kind, make())
        start = int(max(0., at) * RATE)
        for j, value in enumerate(sound):
            k = start + j
            if k >= len(samples): break
            samples[k] = max(-32768, min(32767, samples[k] + int(value * gain * 32767)))
    with wave.open(str(out), 'wb') as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(RATE)
        f.writeframes(samples.tobytes())
