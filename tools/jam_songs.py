#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 cdsferreira (FEEDBACK 69)
"""Jam songs: drum and bass backing tracks in late-sixties styles, original parts (no riff, bass line or title of a
record is quoted). Written here as text, turned into build/jams/jams.h for tests/jam_songs.c, which builds the sections
as the firmware's own projects and plays them through its song mode.

  python3 tools/jam_songs.py header build/jams/jams.h
  cc -O2 -w '-Dsection(x)=' -Ibuild/gen -Ibuild/jams -Ifirmware/src -Ifirmware/hal -o build/host/jam_songs tests/jam_songs.c -lm
  build/host/jam_songs build/jams            (a .bin of sections and WAVs a jam)
  python3 tools/jam_songs.py pack build/jams jams   (jams/*.sloopsong: the editor's "Load a song file")

Tracks 1 and 2 are left empty, the same in every section: the song leaves them to the player (arranger_scene.c
song_free_parts). Track 3 the bass, track 4 the drums.

Bass, one token a step: 'E2' a note, '-' it goes on, '.' a rest; after the note '!' an accent, ',' softer, '/' it slides
into the next. Drums: a string a lane and bar: 'X' hard, 'x' normal, 's' soft, 'g' ghost, '.' none."""
import base64
import json
import random
import re
import struct
import sys
import zlib
from pathlib import Path

NOTE = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}
LANE = {"K": 0, "S": 1, "G": 2, "H": 3, "O": 4, "P": 5, "R": 6, "B": 7, "T1": 8, "T2": 9, "T3": 10, "C": 11, "C2": 12}
LEVEL = {"x": 0, "g": 1, "s": 2, "X": 3}            # core.h LV_*


def midi(n):
    m = re.fullmatch(r"([A-G]#?)(-?\d)", n)
    return 12 * (int(m.group(2)) + 1) + NOTE[m.group(1)]


def dr(**k):
    return k


def plus(a, **k):
    """a drum bar with some lanes replaced"""
    return dict(a, **k)


# ---- 1: a slow 12/8 blues in A, twelve bars, twice round with a busier second chorus
BL = dr(R="X.sx.sx.sx.s", K="x.....x....s", S="...X.....X..", G="..g..g..g..g", P="...x.....x..")
BL2 = plus(BL, K="x....sx.x...", G="..g.g...g.gg")
BLF = dr(R="X.sx.s......", K="x.....x..x..", S="...X..xgxX.x", G="..g..g......", T1="..........x.", P="...x........")
BLT = dr(R="X.sx.sx.....", K="x.....x..x.x", S="...X...xx...", T1=".........xx.", T3="...........X", P="...x........")
# ---- 2: fast three-four with a jazz triplet feel, in D
WA = dr(R="x..x.xx.x", K="x.....x..", S="...s.x..g", P="...x..x..")
WB = dr(R="x..x.xx.x", K="x..x....x", S=".g...xs..", P="...x..x..")
WC = dr(R="X..x.xX.x", K="x....x...", S="..gX..g.x", P="...x..x..")
WF = dr(R="x........", K="x..x..x..", S=".xxXgxxgx", T1="......x..", T2=".......x.", T3="........x")
WT = dr(K="x..x..x..", T1="Xxx......", T2="...Xxx...", T3="......Xxx", P="x..x..x..")
# ---- 3: a slow ballad in E
SA = dr(R="x.s.x.s.x.s.x.s.", K="x.....x.x.......", S="....X.......X...", G="..g....g.g....gg")
SB = plus(SA, K="x.....x...x.....", G=".g....g..g.g...g", B="........s.......")
SF = dr(R="x.s.x.s.........", K="x.....x.x...x...", S="....X....xgxX...", T1="...........x.x..", T3="..............xx")
SI = dr(H="x.s.x.s.x.s.x.s.", K="x.......x.x.....", S="....x.......x...", G=".......g.g......")
# ---- 4: mid-tempo folk rock in E minor
DA = dr(H="x.s.x.s.x.s.x.s.", K="x.....x.x.......", S="....X.......X...", G=".......g.......g")
DB = plus(DA, K="x..x..x.x.x.....", G=".......g.g.....g")
DC = dr(R="X.x.X.x.X.x.X.x.", K="x.x...x.x.x...x.", S="....X..g.g..X..g")
DF = dr(H="x.s.x.s.........", K="x.....x.x...x...", S="....X...xxgxX.xx", T1="............x...", T3="..............x.")
DS = dr(K="x.......x.......", S="x.......x.......", C="x...............", P="....x.......x...")
# ---- 5: a heavy stomp in E
HA = dr(H="X.x.X.x.X.x.X.x.", K="x..x..x...x.x...", S="....X.......X..g")
HB = plus(HA, K="x.....xx..x.....", G=".......g.g......")
HC = dr(R="X.x.X.x.X.x.X.x.", K="x.x...x.x.x...x.", S="....X..g.g..X...")
HF = dr(H="X.x.X...........", K="x..x..x.x.x.x.x.", S="....X.xxX.xxX...", T1=".............x..", T3="..............xX")
HT = dr(K="x...x...x...x...", S="XgxxXgxx........", T1="........Xxxx....", T3="............Xxxx")
# ---- 6: a one-chord funk in D minor
FA = dr(H="x.xsx.x.x.xsx.x.", K="x..x......x..x..", S="....X.......X...", G=".......g.g.....g")
FB = dr(H="x.xsx.x.x.x.x...", O="..............x.", K="x..x...x..x.....", S="....X.......X..s", G=".......g.g......")
FC = dr(R="x.x.x.x.x.x.x.x.", B="X...X...X...X...", K="x.x....x..x..x..", S="....X..g.g..X..g")
FF = dr(H="x.xsx...........", K="x..x..x...x...x.", S="....X.xgXxgxX.xx", T1=".........x......", T3="..............x.")


def bars(*b):
    return " ".join(b)


JAMS = [
    dict(name="SLOW BURN", style="Slow 12/8 blues", key="A", scale="A minor pentatonic / A blues", bpm=62, steps=12, div=4,
         guitar=("PLEXI GTR", {"P_AGAIN": 60, "P_REV": 26, "P_LEVEL": 118}), lay=3,
         order=[(0, 4), (1, 4), (2, 4), (3, 4), (1, 4), (2, 4)],
         chords=["A7  D7  A7  A7", "D7  D7  A7  A7", "E7  D7  A7  E7", "A7  D7  A7  A7"],
         bass=[bars("A1! - - C#2 - - E2 - - F#2 - E2,", "D2! - - F#2 - - A2 - F#2, D2 - C#2,",
                    "A1! - - E2 - - G2 - - E2 - C#2,", "A1! - - G2 - - E2 - C2,/ C#2 - -"),
               bars("D2! - - F#2 - - A2 - - C3 - A2,", "D2! - - C2 - - B1 - - A#1 - -",
                    "A1! - - C#2 - - E2 - - G2 - E2,", "A1! - - G1 - - F#1 - - F1 - -"),
               bars("E1! - - G#1 - - B1 - - D2 - B1,", "D2! - - C2 - - A1 - - F#1 - G1,",
                    "A1! - - C#2 - - D2 - - D#2 - -", "E2! - - B1 - G#1, E1! - - - . ."),
               bars("A1! - A1, C#2 - - E2 - E2, F#2 - G2,", "D2! - D2, F#2 - A2, C3 - A2, F#2 - E2,",
                    "A1! - E1, A1 - C#2, E2 - G2, F#2 - E2,", "A1! - - G2 - E2, C#2 - A1, C2/ - C#2,")],
         drums=[[plus(BL, C="x..........."), BL, BL2, BL], [BL, BL2, BL, BLF], [BL2, BL, BL, BLT],
                [plus(BL2, C="x..........."), BL2, BL, BLF]],
         lead="A4! - - - . C5, D5 - E5 - - D5, | C5/ - D5 C5 A4 - G4 - A4 - - - | . . . C5, D5 - E5! - G5 E5 - D5, | "
              "C5 - A4 G4 - A4 - - - - . ."),
    dict(name="THREE ON FIRE", style="Fast 3/4 with a jazz triplet feel", key="D", scale="D minor pentatonic", bpm=148,
         steps=9, div=4, guitar=("FUZZ GTR", {"P_REV": 18, "P_LEVEL": 92}), lay=1,
         order=[(0, 6), (1, 6), (0, 6), (2, 6), (3, 3)],
         chords=["D7 (4 bars, twice)", "G7  G7  F  C  (twice)", "A7 (4 bars, twice)", "drum break on D"],
         bass=[bars("D2! - - F2 - G2, A2 - -", "C3 - A2, G2 - - F2 - C2,", "D2! - - A1 - C2, D2 - F2,", "G2 - F2, C2 - A1, C2/ - C#2,"),
               bars("G1! - - B1 - D2, F2 - -", "E2 - D2, B1 - - G1 - -", "F1! - - A1 - C2, D2 - -", "C2! - G1, C2 - - C#2 - -"),
               bars("A1! - - E2 - A1, G1 - A1,", "C2 - - A1 - - G1 - G#1,", "A1! - - E2 - A1, C2 - C#2,", "E2 - - D2 - - C2 - -"),
               bars("D2! - - - - - - - -", "D2! - - - - - . . .", "D2! - - - - - . . .", "A1 - - C2 - - C#2 - -")],
         drums=[[plus(WA, C="x........"), WB, WA, WC], [WB, WA, WC, WF], [WC, WB, WA, WF],
                [plus(WT, C="X........"), WF, WT, dr(K="x..x..x..", S="XxxXxxXxx", C="X........")]],
         lead="D5! - - F5 - D5, C5 - A4 | C5 - D5 - - - . . . | A4 - C5 D5 - F5 G5! - F5, | D5 - C5 A4 - - . . . "),
    dict(name="VELVET ROOM", style="Slow soul ballad", key="E", scale="E major pentatonic", bpm=70, steps=16, div=2,
         guitar=("CLEAN GTR", {"P_ITYPE": 5, "P_IA": 45, "P_IB": 80, "P_IMIX": 110, "P_REV": 40, "P_LEVEL": 127}), lay=4,
         order=[(0, 4), (1, 4), (3, 4), (2, 8)],
         chords=["E  G#m  A  Am", "C#m  B  A  D", "F#m  A  E  B", "E  G#m  A  Am"],
         bass=[bars("E1! - - - - - B1, - E2 - - - D#2 - B1, -", "G#1! - - - - - D#2, - G#2 - - - F#2 - D#2, -",
                    "A1! - - - - - E2, - C#2 - - - B1 - A1, -", "A1! - - - - - E2, - C2 - - - A1 - F#1, -"),
               bars("C#2! - - - - - G#1, - C#2 - - - E2 - C#2, -", "B1! - - - - - F#1, - B1 - - - D#2 - B1, -",
                    "A1! - - - - - E1, - A1 - - - C#2 - E2, -", "D2! - - - A1, - D2 - A1 - - - C#2 - D#2, -"),
               bars("F#1! - - - - - C#2, - F#2 - - - E2 - C#2, -", "A1! - - - - - C#2, - E2 - - - C#2 - A1, -",
                    "E1! - - - - - G#1, - B1 - - - C#2 - B1, -", "B1! - - - - - F#2, - A2 - - - F#2 - D#2, -"),
               bars("E1! - - E1, - - B1 - E2 - - F#2, G#2 - E2, -", "G#1! - - G#1, - - D#2 - F#2 - - D#2, B1 - A1/ -",
                    "A1! - - A1, - - C#2 - E2 - - C#2, B1 - A1, -", "A1! - - A1, - - C2 - E2 - - C2, A1 - F#1, -")],
         drums=[[plus(SI, C="x..............."), SI, SI, SI], [SB, SA, SB, SF], [plus(SA, C="x..............."), SB, SA, SF],
                [plus(SA, C="x..............."), SB, SA, SF]],
         lead="G#4 - - B4, - - E5! - - - - - D#5 - B4, - | D#5 - - - B4 - G#4, - B4 - - - - - . . | "
              "C#5! - - - E5 - C#5, - B4 - - - A4 - - - | C5 - - - B4 - A4, - E4 - - - - - . ."),
    dict(name="DUST ROAD", style="Mid-tempo folk rock", key="E minor", scale="E minor pentatonic", bpm=84, steps=16, div=2,
         guitar=("PLEXI GTR", {"P_AGAIN": 52, "P_REV": 26, "P_LEVEL": 118}), lay=2,
         order=[(0, 8), (1, 4), (2, 8), (3, 4)],
         chords=["Em  G  D  A", "C  D  Em  Em", "Em  G  D  A (driving)", "C  Bm  Am  B7 (stops)"],
         bass=[bars("E1! - - - . . E1, - G1 - - - B1 - D2, -", "G1! - - - . . G1, - B1 - - - D2 - B1, -",
                    "D2! - - - . . D2, - A1 - - - F#1 - A1, -", "A1! - - - . . A1, - C#2 - - - B1 - G1, -"),
               bars("C2! - - - G1 - C2, - E2 - - - D2 - C2, -", "D2! - - - A1 - D2, - F#2 - - - E2 - D2, -",
                    "E2! - - - B1 - D2, - E2 - - - D2 - B1, -", "E1! - - - G1 - B1, - D2 - B1 - G1 - F#1, -"),
               bars("E1! - E1, - G1 - E1, - B1 - B1, - D2 - B1, -", "G1! - G1, - B1 - G1, - D2 - D2, - E2 - D2, -",
                    "D2! - D2, - F#2 - D2, - A1 - A1, - F#1 - A1, -", "A1! - A1, - C#2 - A1, - E2 - D2, - B1 - G1, -"),
               bars("C2! - - - . . . . C2! - - - . . . .", "B1! - - - . . . . B1! - - - . . . .",
                    "A1! - - - . . . . A1! - - - . . . .", "B1! - - - D#2 - F#2, - A2 - F#2, - D#2 - B1, -")],
         drums=[[plus(DA, C="x..............."), DA, DB, DA], [DB, DA, DB, DF], [plus(DC, C="x..............."), DC, DC, DF],
                [DS, DS, DS, dr(K="x...x...x...x...", S="xgxxXgxxxxxxX.X.", T3="..............xx")]],
         lead="B4! - - D5, E5 - - - D5 - B4, - A4 - G4 - | B4 - - - - - G4, - A4 - B4 - - - . . | "
              "D5! - - E5, D5 - B4 - A4 - - - F#4 - A4, - | E4 - G4, - A4 - - - - - - - . . . ."),
    dict(name="IRON BOOTS", style="Heavy stomp", key="E", scale="E minor pentatonic", bpm=104, steps=16, div=2,
         guitar=("FUZZ GTR", {"P_REV": 18, "P_LEVEL": 92}), lay=0,
         order=[(0, 8), (1, 4), (2, 8), (3, 4)],
         chords=["E7#9 riff", "A  C  G  B", "E7#9 vamp for solos", "stops and drum fills on E"],
         bass=[bars("E1! - . . E1 - G1! - . . B1 - D2 - B1, -", "E1! - . . E1 - G1! - . . A1 - F#1 - D1, -",
                    "E1! - . . E1 - G1! - . . B1 - D2 - B1, -", "E1! - . . D2 - B1! - . . A1 - G1 - F#1, -"),
               bars("A1! - A1, - A1 - G1, - A1 - - - E2 - G2, -", "C2! - C2, - C2 - B1, - C2 - - - G1 - A#1, -",
                    "G1! - G1, - G1 - F#1, - G1 - - - D2 - F2, -", "B1! - B1, - B1 - A1, - B1 - D#2, - F#2 - D#2, -"),
               bars("E1! - E1, - E1 - E1, - G1 - A1, - B1 - D2, -", "E2! - E2, - D2 - B1, - A1 - G1, - F#1 - D1, -",
                    "E1! - E1, - E1 - E1, - G1 - A1, - B1 - D2, -", "E2! - D2, - B1 - D2, - B1 - A1, - G1 - F#1, -"),
               bars("E1! - - - . . . . . . . . . . . .", "E1! - - - . . . . . . . . . . . .",
                    "E1! - - - . . . . . . . . . . . .", "E1! - G1! - A1! - B1! - D2! - B1! - A1! - F#1! -")],
         drums=[[plus(HA, C="x..............."), HB, HA, HF], [plus(HC, C="x..............."), HC, HC, HF],
                [plus(HC, C2="x..............."), HC, HC, HF],
                [dr(K="x...............", C="X...............", S=".......gXgxxX.xx"), dr(K="x...............", C2="X...............", S="....XxgxXxgx....", T1="............Xxxx"),
                 plus(HT, C="X..............."), plus(HF, C="X...............")]],
         lead="E5! - - - G5 - E5, - D5 - B4 - . . . . | D5 - E5, - D5 - B4 - A4 - - - . . . . | "
              "B4! - D5 - E5 - - - G5! - - - E5 - D5, - | B4 - A4 - G4 - E4! - - - - - . . . ."),
    dict(name="ONE CHORD MILE", style="One-chord funk", key="D minor", scale="D minor pentatonic / D Dorian", bpm=96, steps=16, div=2,
         swing=16, guitar=("FUZZ GTR", {"P_PEDAL": 7, "P_AGAIN": 60, "P_REV": 18, "P_LEVEL": 92}), lay=2,
         order=[(0, 8), (1, 8), (2, 8), (3, 4)],
         chords=["Dm7", "Dm7", "Dm7, busier", "Dm7, breakdown"],
         bass=[bars("D2! - . D2, . . F2 - . . G2 - A2 - F2, .", "D2! - . D2, . . C2 - . . A1 - C2 - C#2, .",
                    "D2! - . D2, . . F2 - . . G2 - A2 - C3, .", "A2 - . G2, . . F2 - . . D2 - C2 - A1, ."),
               bars("D2! - . . A1, . C2 - D2 - . . F2 . G2, .", "D2! - . . A1, . C2 - D2 - . . A1 . C2, .",
                    "D2! - . . A1, . C2 - D2 - . . F2 . G2, .", "A2! - . G2, F2 . D2 - C2 . A1 - G1 . A1, ."),
               bars("D2! . D2, . F2 . D2, D2, G2 . F2 . D2 . C2, .", "D2! . D2, . A1 . C2, C2, D2 . F2 . G2/ . A2, .",
                    "D2! . D2, . F2 . D2, D2, G2 . A2 . C3 . A2, .", "G2! . F2, . D2 . F2, F2, D2 . C2 . A1 . C2, ."),
               bars("D2! - - - . . . . . . . . . . . .", "D2! - - - . . . . . . . . A1 - C2, -",
                    "D2! - - - . . . . . . . . . . . .", "D2! - F2, - G2 - A2, - C3 - A2, - G2 - F2, -")],
         drums=[[plus(FA, C="x..............."), FB, FA, FB], [FB, FA, FB, FF], [plus(FC, C="x..............."), FC, FC, FF],
                [FA, FB, FA, FF]],
         lead="D5! - - F5, D5 - C5 - A4 - C5, - D5 - - - | . . . . A4, - C5 - D5! - F5 - D5 - C5, - | "
              "A4 - - C5, D5 - - - F5! - G5 - F5 - D5, - | C5 - A4 - G4 - A4 - - - - - . . . ."),
]


def steps(spec, n, what):
    toks = [t for t in spec.split() if t != "|"]
    assert len(toks) == n, (what, len(toks), n)
    out = []
    for t in toks:
        if t in "-.":
            out.append((1 if t == "-" else 2, 0, 0, 0))
            continue
        m = re.fullmatch(r"([A-G]#?\d)([!,/]*)", t)
        assert m, (what, t)
        out.append((0, midi(m[1]), 118 if "!" in m[2] else 78 if "," in m[2] else 100, int("/" in m[2])))
    return out


def micro(j, s, i, bass):
    """the feel, 1/64 of a step: the bass a little behind, the backbeat too, the rest loose by a hair; the first step
    of a section never early"""
    r = random.Random(f"{j['name']}{s}{i}{bass}")
    beat = 3 if j["div"] == 4 else 4
    m = j["lay"] + r.randint(-1, 1) if bass else (0 if i % beat == 0 else r.randint(-2, 2))
    if not bass and i % beat == 0 and (i // beat) % 2 == 1:
        m += j["lay"] // 2
    return max(0, m) if i == 0 else m


def header(out):
    L = ["/* generated by tools/jam_songs.py */",
         "typedef struct { uint8_t time, note, vel, slide; } jm_step_t;",
         "typedef struct { jm_step_t bass[64]; uint16_t on[64]; uint32_t lvl[64]; int8_t mb[64], md[64]; } jm_sec_t;",
         "typedef struct { const char *name, *guitar; uint8_t bpm, div, slen, swing, npar; int16_t par[8][2];"
         " uint8_t norder, order[16][2]; jm_sec_t s[4]; jm_step_t lead[64]; } jm_t;",
         f"#define JM_N {len(JAMS)}", "static const jm_t JAMS[JM_N] = {"]

    def arr(x):
        return "{" + ", ".join(str(v) if not isinstance(v, tuple) else "{%d, %d, %d, %d}" % v for v in x) + "}"
    for j in JAMS:
        n = j["steps"] * 4
        beats = n // (3 if j["div"] == 4 else 4)
        secs = []
        for _, b in j["order"]:
            assert b * 4 % beats == 0, (j["name"], "a section's bars are not whole loops")
        for s in range(4):
            on, lv = [0] * n, [0] * n
            assert len(j["drums"][s]) == 4
            for b, d in enumerate(j["drums"][s]):
                for lane, pat in d.items():
                    assert len(pat) == j["steps"], (j["name"], s, b, lane, len(pat))
                    for i, ch in enumerate(pat):
                        if ch != ".":
                            k = b * j["steps"] + i
                            on[k] |= 1 << LANE[lane]
                            lv[k] |= LEVEL[ch] << (2 * LANE[lane])
            secs.append("{" + ", ".join([arr(steps(j["bass"][s], n, (j["name"], s))), arr(on), arr([f"{v}u" for v in lv]),
                                         arr([micro(j, s, i, 1) for i in range(n)]), arr([micro(j, s, i, 0) for i in range(n)])]) + "}")
        par = ", ".join(f"{{{k}, {v}}}" for k, v in j["guitar"][1].items())
        od = ", ".join(f"{{{a}, {b}}}" for a, b in j["order"])
        L.append(f'    {{"{j["name"]}", "{j["guitar"][0]}", {j["bpm"]}, {j["div"]}, {n}, {j.get("swing", 0)}, {len(j["guitar"][1])}, '
                 f'{{{par}}}, {len(j["order"])}, {{{od}}},\n     {{{", ".join(secs)}}},\n     {arr(steps(j["lead"], n, j["name"] + " lead"))}}},')
    L.append("};")
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text("\n".join(L) + "\n")
    print(f"jams: {len(JAMS)} -> {out}")


def pack(src, dst):
    """NN.bin: four projects, one after the other -> the editor's song files"""
    Path(dst).mkdir(parents=True, exist_ok=True)
    for i, j in enumerate(JAMS):
        raw = (Path(src) / f"{i + 1:02d}.bin").read_bytes()
        assert len(raw) % 4 == 0
        z = len(raw) // 4
        sec = [raw[k * z:(k + 1) * z] for k in range(4)]
        order = struct.pack("<4B", len(j["order"]), 1, 0, 0) + b"".join(bytes(e) for e in j["order"])
        order += b"".join(bytes((k % 4, 4)) for k in range(len(j["order"]), 16))
        assert len(order) == 36
        obj = [dict(id=o, len=z, crc=zlib.crc32(d), data=base64.b64encode(d).decode())
               for o, d in ((0, sec[0]), (2, sec[0]), (3, sec[1]), (4, sec[2]), (5, sec[3]))]
        f = dict(format="sloop-song", version=1, name=j["name"], firmware="M-PYRE", order=base64.b64encode(order).decode(), objects=obj)
        p = Path(dst) / f"{i + 1:02d}-{j['name'].replace(' ', '-')}.sloopsong"
        p.write_text(json.dumps(f))
        print(p)


if __name__ == "__main__":
    if sys.argv[1:2] == ["pack"]:
        pack(*sys.argv[2:4])
    else:
        header(sys.argv[2] if len(sys.argv) > 2 else "build/jams/jams.h")
