#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 cdsferreira (FEEDBACK 69)
"""M-PYRE: the tape-replay flute (the MELLOTRON preset): three flute notes for the sound pack.

  tools/prep_mtron.py [OUT_DIR]        (default build/mpyre; needs numpy and scipy) -> OUT_DIR/flute.json

Source: assets/samples-cc0/FLUTE, VSCO-2 Community Edition, flute sustain with vibrato, C4 C5 C6 (CC0 1.0).
Each note as tools/prep_mpyre.py cuts its own (prep_mpyre.note: tuned, KEEP s with a loop of LOOP s at its end,
crossfaded), but not flattened (the player's vibrato is the point), loudness-matched and stored pre-emphasised.
mpyre_slots.py puts them in USR3 after the palm mutes, flagged SMP_ALT: the SET FLUTE plays them, PALM does not.
The tape (wow, flutter, each key a little off, the 8 s tape) is eng_sample.c's TAPE, not in the samples.
"""
import base64
import json
import sys
from pathlib import Path

import numpy as np
from scipy.signal import lfilter

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC / "tools"))
import prep_mpyre  # noqa: E402
from prep_mpyre import PE, TR, k_loud, note  # noqa: E402
from sampleio import key_split, read_any_wav  # noqa: E402

NOTES = [("C4", 60, "00_LDFlute_susvib_C4_v1_1.wav"), ("C5", 72, "01_LDFlute_susvib_C5_v1_1.wav"),
         ("C6", 84, "02_LDFlute_susvib_C6_v1_1.wav")]
KEEP, LOOP_LO, LOOP_HI = 0.95, 0.38, 0.62


def mean_hz(x, sr, target):
    """the note's mean pitch (the vibrato averaged out): the power-weighted frequency of the fundamental's peak over
    1.15 s (prep_mpyre's yin, frame by frame, read these notes 17 .. 38 cents sharp)"""
    seg = x[int(0.25 * sr):int(1.4 * sr)]
    n = 1 << 19
    s = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), n)) ** 2
    f = np.fft.rfftfreq(n, 1 / sr)
    b = (f > target * 0.94) & (f < target * 1.06)
    return float((f[b] * s[b]).sum() / s[b].sum())


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else SRC / "build" / "mpyre"
    out.mkdir(parents=True, exist_ok=True)
    zones = []
    for name, root, fn in NOTES:
        sr, x = read_any_wav(SRC / "assets" / "samples-cc0" / "FLUTE" / fn)
        x = np.asarray(x, dtype=np.float64)
        hz = mean_hz(x, sr, 440 * 2 ** ((root - 69) / 12))
        prep_mpyre.yin = lambda *a, **k: hz           # (note() tunes to what yin says: here the mean)
        z, ls, le = note(x, sr, 0, len(x), root, KEEP, LOOP_LO, LOOP_HI, flatten=False, pitch_at=(0.25, 1.2),
                         onset=0.10)
        zones.append(dict(name=name, root=root, x=z, loop=[ls, le]))
    ref = np.mean([k_loud(z["x"], TR) for z in zones])
    for z in zones:
        z["x"] *= 10 ** ((ref - k_loud(z["x"], TR)) / 20)
    pes = [lfilter([1, -PE], [1], z["x"]) / (1 - PE) for z in zones]
    g = 30000 / max(np.abs(p).max() for p in pes)
    js = []
    for z, p, (lo, hi) in zip(zones, pes, key_split([z["root"] for z in zones])):
        pcm = np.clip(np.round(p * g), -32768, 32767).astype("<i2")
        js.append(dict(name=z["name"], root=z["root"], lo=lo, hi=hi, loop=[int(v) for v in z["loop"]], deemph=True,
                       alt=True, pcm=base64.b64encode(pcm.tobytes()).decode()))
    n = sum(len(base64.b64decode(z["pcm"])) // 2 for z in js)
    print(f"mtron: FLUTE {len(js)} zones, {n / TR:4.2f} s, {n / 2 / 1024:5.1f} KiB ADPCM")
    (out / "flute.json").write_text(json.dumps(js))


if __name__ == "__main__":
    main()
