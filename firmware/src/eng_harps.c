/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 cdsferreira (FEEDBACK 69) */
/* HARPS: a plucked-string harpsichord (FEEDBACK 69). In FORMANT's engine slot (engines.c: M-PYRE leaves FORMANT out).
 *
 * Each note is one or two strings, each a waveguide loop (Karplus-Strong, extended): a delay line read at the
 * note's period, a one-pole low-pass (the string's losses grow with frequency), a loss gain, a first-order
 * all-pass for the fraction of a sample (the tuning). The 8' string and, a little brighter and plucked at
 * another point, the 4' string an octave up (the second choir of the instrument).
 *
 * The pluck: a quill lets go of the string near its end. The line starts with that release as a force at the
 * bridge: a narrow pulse (its width = the plucking point, PLUK), whose spectrum falls as 1/n with a notch at
 * every multiple of 1/point; a little noise (each quill is a bit different), smoothed once (a softer quill).
 * The key's release: the damper's felt lands (the loss jumps, the string darkens: DAMP) and the quill
 * brushes past the string on its way down (a soft tick: QUIL).
 * BODY: the soundboard, one resonance (~260 Hz) under the strings, and a gentle cut of the lowest end.
 *
 * No ADSR (ownenv: the strings decay by themselves; done() ends the voice once they are quiet).
 * Memory: HS_SLOTS strings slots shared by all parts (a voice claims one at its note-on, the oldest is taken
 * when all are busy). Two HARPS parts render on core 0 (fx.c units_split, as FORMANT's): the claims never race.
 * Lowest note: the 8' line is 512 samples (~86 Hz); a lower note plays an octave up. */
#define HS_SLOTS 6u
#define HS_LA 512u               /* the 8' line */
#define HS_LB 256u               /* the 4' line */
typedef struct {
    int16_t a[HS_LA], b[HS_LB];
    const voice_t *own;          /* the voice that plays this slot, 0 = free */
    uint32_t stamp;              /* claim order (the oldest is stolen) */
    uint32_t seed;               /* the quill's noise */
    uint16_t wa, wb;             /* write positions */
    int32_t lpa, lpb;            /* the loop low-passes */
    int32_t apxa, apya, apxb, apyb;   /* the all-passes' last input and output */
    int32_t bl, bb;              /* BODY: the resonance's state (SVF low, band) */
    int32_t hp;                  /* the low cut's state */
    int32_t peak;                /* the last block's peak (done) */
    int32_t tick;                /* release tick: samples left */
    uint8_t gate;                /* the key as the slot last saw it */
} hs_slot_t;
static hs_slot_t hs_slot[HS_SLOTS] __attribute__((section(".pool")));
static uint32_t hs_stamp;

static const char *const N_HS_STOP[] = {"8+4", "8FT", "4FT", "LUTE"};

/* a Q15 multiply rounded to nearest: a plain shift (towards -inf) leaves a DC offset in the loop (a thump when the
 * damper lands), towards zero adds a loss that kills the treble early. Rounding leaves a faint steady tone ~-55 dB
 * down at the end of a held note: done() ends the note there */
static inline int32_t hs_mul(int32_t a, int32_t b) { return (a * b + 16384) >> 15; }

static hs_slot_t *hs_of(const voice_t *v)
{
    uint32_t k = (uint32_t)v->s[0];
    return k && k <= HS_SLOTS && hs_slot[k - 1u].own == v ? &hs_slot[k - 1u] : 0;
}

static void harps_note_on(track_t *t, voice_t *v)
{
    hs_slot_t *s = hs_of(v);
    uint32_t k, best = 0, age = 0;
    (void)t;
    if (!s) {
        for (k = 0; k < HS_SLOTS; k++) {
            const voice_t *o = hs_slot[k].own;
            if (!o || !o->active || (uint32_t)o->s[0] != k + 1u) {
                best = k;
                break;
            }
            if (hs_stamp - hs_slot[k].stamp >= age)
                age = hs_stamp - hs_slot[k].stamp, best = k;
        }
        s = &hs_slot[best];
        s->own = v;
        v->s[0] = (int32_t)(best + 1u);
    }
    s->stamp = ++hs_stamp;
    s->seed = s->seed * 1664525u + 1013904223u + v->note * 2654435761u + hs_stamp;
    v->s[1] = 1;                 /* pluck at the first render (it needs the pitch) */
}

/* 2^32 / inc in Q8 (the period in samples), without a 64-bit divide */
static uint32_t hs_period_q8(uint32_t inc)
{
    uint32_t q = 0, r = 1u, i;   /* dividend 2^40: a 1 followed by 40 zero bits */
    if (inc < 2u)
        return 0xFFFFFFFFu;
    for (i = 0; i < 40u; i++) {
        uint32_t top = r >> 31;
        r <<= 1;
        q <<= 1;
        if (top || r >= inc)
            r -= inc, q |= 1u;
    }
    return q;
}

typedef struct {
    uint32_t n;                  /* integer delay */
    int32_t c;                   /* all-pass coefficient, Q15 */
} hs_tune_t;
/* the period d (Q8) less the low-pass' delay (lpd, Q8) as N whole samples and an all-pass of 0.1 .. 1.1 */
static hs_tune_t hs_tune(uint32_t d, uint32_t lpd, uint32_t nmax)
{
    hs_tune_t r;
    uint32_t f;
    d = d > lpd + 512u ? d - lpd : 512u;
    r.n = (d - 26u) >> 8;        /* leaves 0.1 .. 1.1 to the all-pass */
    if (r.n > nmax)
        r.n = nmax;
    if (r.n < 2u)
        r.n = 2u;
    f = d - (r.n << 8);          /* Q8, ~26 .. 282 */
    if (f > 512u)
        f = 512u;
    r.c = (int32_t)(((256 - (int32_t)f) << 15) / (256 + (int32_t)f));   /* (1 - f) / (1 + f) */
    return r;
}

/* fill N samples behind the write position with the quill's release: a pulse of width w (Q8 of N), noise, one
 * smoothing pass (sm: Q15, 0 = none) */
static void hs_pluck(int16_t *buf, uint32_t mask, uint32_t w0, uint32_t n, uint32_t wq8, int32_t amp, int32_t sm,
                     uint32_t *seed)
{
    uint32_t i, wd = (n * wq8) >> 8, pos;
    int32_t lo, y = 0, acc = 0, m;
    if (wd < 1u)
        wd = 1u;
    if (wd >= n)
        wd = n - 1u;
    lo = -(int32_t)((amp * (int32_t)wd) / (int32_t)(n - wd));
    for (i = 0; i < n; i++) {
        int32_t x = i < wd ? amp : lo;
        *seed = *seed * 1664525u + 1013904223u;
        x += (int32_t)(*seed >> 16) % (amp / 6 + 1) - amp / 12;
        y += mulq15(x - y, 32767 - sm);
        pos = (w0 - n + i) & mask;
        buf[pos] = (int16_t)clamp(y, -32767, 32767);
        acc += y;
    }
    m = acc / (int32_t)n;        /* no DC in the loop */
    for (i = 0; i < n; i++) {
        pos = (w0 - n + i) & mask;
        buf[pos] = (int16_t)clamp(buf[pos] - m, -32767, 32767);
    }
}

static void harps_render(track_t *t, voice_t *v, int32_t *out, uint32_t len, const vmod_t *m)
{
    const int16_t *p = t->p;
    hs_slot_t *s = hs_of(v);
    uint32_t stop = (uint32_t)p[P_E0] & 3u, i, da, db, inc = m->inc;
    int32_t pl = p[P_E1], dec = p[P_E2], lv4 = p[P_E3], damp = p[P_E4], quil = p[P_E5], body = p[P_E6];
    int32_t ga, gb, ca, cb, peak = 0, la, lb, bf, held;
    hs_tune_t ta, tb;
    if (!s) {                    /* the slot went to a newer note */
        v->active = 0;
        return;
    }
    while (inc < 0x00800000u * 1u && inc)   /* below the 8' line's reach (~86 Hz): an octave up */
        inc <<= 1;
    if (stop == 2u)              /* 4' alone: the 8' line plays the octave */
        inc <<= 1, lv4 = 0;
    if (stop == 1u || stop == 3u)
        lv4 = 0;
    held = v->gate;
    /* the loop filters: brighter in the treble (shorter strings, the same per pass), LUTE: a felt on the strings */
    ca = (stop == 3u ? 20500 : 29500) + (int32_t)(inc >> 21) * 25;               /* Q15 low-pass coefficient (1 = no loss): the same per pass, so
                                                    * the short treble strings lose their highs sooner, as real ones */
    ca = clamp(ca, 9000, 32000);
    cb = clamp(ca + 500, 9000, 32300);
    /* loss per pass: DCAY 0 .. 127 -> a short .. a long ring; the felt shortens it */
    /* loss per pass for a ring of ~12 s in the bass, ~8 s at C4, ~3 s at C6 (DCAY 80); DCAY 0 .. 127: x1.7 .. x0.6 */
    ga = (40 + (int32_t)(1100000000u / (inc | 1u))) * (200 - dec) / 120 + (stop == 3u ? 120 : 0);
    ga = 32767 - clamp(ga, 4, 600);
    gb = ga - 8;
    if (!held) {                 /* the damper */
        int32_t k = 800 + (127 - damp) * 40;
        ga -= k, gb -= k;
        ca = clamp(ca - 8000, 6000, 31500), cb = clamp(cb - 8000, 6000, 32000);
    }
    da = hs_period_q8(inc);
    db = hs_period_q8(inc << 1);
    db += (uint32_t)(((int64_t)db * (p[P_E7] + 2)) >> 15);   /* DTUN: the 4' choir a little off (flat: longer) */
    /* the low-pass' delay at low frequencies, (1 - a) / a samples, Q8 */
    ta = hs_tune(da, (uint32_t)(((32768 - ca) << 8) / ca), HS_LA - 1u);
    tb = hs_tune(db, (uint32_t)(((32768 - cb) << 8) / cb), HS_LB - 1u);
    if (v->s[1]) {               /* the pluck */
        uint32_t wq = 6u + (uint32_t)pl / 3u;      /* the plucking point: ~1/40 .. ~1/6 of the string */
        int32_t sm = 4000 + (127 - v->vel) * 60 + (int32_t)(inc >> 20) * 70 + (stop == 3u ? 12000 : 0);
        sm = clamp(sm, 0, 26000);
        v->s[1] = 0;
        memset(s->a, 0, sizeof s->a);
        memset(s->b, 0, sizeof s->b);
        s->lpa = s->lpb = s->apxa = s->apya = s->apxb = s->apyb = 0;
        s->bl = s->bb = s->hp = 0;
        s->tick = 0;
        hs_pluck(s->a, HS_LA - 1u, s->wa, ta.n, wq, 20000, sm, &s->seed);
        if (lv4)
            hs_pluck(s->b, HS_LB - 1u, s->wb, tb.n, wq + 9u, 20000, sm, &s->seed);
        s->gate = 1;
    }
    if (s->gate && !held)        /* the key comes up: the quill brushes the string */
        s->tick = 220;
    s->gate = (uint8_t)held;
    la = 30000 + (v->vel - 64) * 20;                /* the 8' level (a harpsichord barely follows the touch) */
    lb = (lv4 * la) >> 7;
    bf = body * 90;                                 /* BODY: the resonance's share, Q15 */
    for (i = 0; i < len; i++) {
        int32_t ra, rb, x, y, o, hi;
        ra = s->a[(s->wa - ta.n) & (HS_LA - 1u)];
        s->lpa += hs_mul(ra - s->lpa, ca);
        x = hs_mul(s->lpa, ga);
        if (s->tick) {
            s->seed = s->seed * 1664525u + 1013904223u;
            x += (((int32_t)(s->seed >> 20) - 2048) * quil * s->tick) >> 16;
            s->tick--;
        }
        y = hs_mul(ta.c, x - s->apya) + s->apxa;    /* y = c x + x1 - c y1 */
        s->apxa = x, s->apya = y;
        s->a[s->wa & (HS_LA - 1u)] = (int16_t)clamp(y, -32767, 32767);
        s->wa++;
        o = mulq15(ra, la);
        if (lb) {
            rb = s->b[(s->wb - tb.n) & (HS_LB - 1u)];
            s->lpb += hs_mul(rb - s->lpb, cb);
            x = hs_mul(s->lpb, gb);
            y = hs_mul(tb.c, x - s->apyb) + s->apxb;
            s->apxb = x, s->apyb = y;
            s->b[s->wb & (HS_LB - 1u)] = (int16_t)clamp(y, -32767, 32767);
            s->wb++;
            o += mulq15(rb, lb);
        }
        /* BODY: an SVF band-pass at ~260 Hz (f = 2 sin(pi 260 / 44100) ~ 0.037), Q ~1.4 */
        s->bl += mulq15(s->bb, 1216);
        hi = o - s->bl - mulq15(s->bb, 23170);
        s->bb += mulq15(hi, 1216);
        o += mulq15(s->bb, bf);
        s->hp += mulq15(o - s->hp, 640);            /* the lowest end out (~140 Hz, gently) */
        o -= mulq15(s->hp, body * 130);
        peak = o > peak ? o : -o > peak ? -o : peak;
        out[i] += voice_amp(o, m, i) << 2;   /* (as loud as the other keys) */
    }
    s->peak = peak;
}

static int harps_done(track_t *t, voice_t *v)
{
    hs_slot_t *s = hs_of(v);
    (void)t;
    if (!s)
        return 1;
    if (v->s[1])                 /* not plucked yet */
        return 0;
    if (s->peak > 48 || s->tick)
        return 0;
    s->own = 0;
    return 1;
}

static const preset_t HARPS_PRESETS[] = {
    /* name, {STOP, PLUK, DCAY, 4FT, DAMP, QUIL, BODY, DTUN}, {A D S R} (unused: ownenv), fenv, mono */
    {"HARPSICHRD", {0, 40, 80, 80, 70, 60, 60, 20}, {0, 0, 127, 0}, 0, 0, FX(0, 0, 0, 26)},
    {"HARPSI 8FT", {1, 34, 84, 0, 70, 55, 70, 0}, {0, 0, 127, 0}, 0, 0, FX(0, 0, 0, 24)},
    {"HARPSI 4FT", {2, 48, 74, 0, 74, 50, 40, 0}, {0, 0, 127, 0}, 0, 0, FX(0, 0, 0, 24)},
    {"LUTE STOP", {3, 30, 70, 0, 60, 30, 80, 0}, {0, 0, 127, 0}, 0, 0, FX(0, 0, 0, 30)},
    {"BAROQUE PL", {0, 52, 90, 100, 76, 70, 50, 40}, {0, 0, 127, 0}, 0, 0, FX(0, 18, 0, 34)},
};

static const engine_t ENG_HARPS = {
    "HARPS", {"STRING", "TOUCH"},
    {
        {"STOP", F_ENUM, 0, 3, 0, N_HS_STOP, 0},
        {"PLUK", F_PCT, 0, 127, 40, 0, 0},
        {"DCAY", F_PCT, 0, 127, 80, 0, 0},
        {"4FT", F_PCT, 0, 127, 80, 0, 0},
        {"DAMP", F_PCT, 0, 127, 70, 0, 0},
        {"QUIL", F_PCT, 0, 127, 60, 0, 0},
        {"BODY", F_PCT, 0, 127, 60, 0, 0},
        {"DTUN", F_PCT, 0, 127, 20, 0, 0},
    },
    HARPS_PRESETS, NELEM(HARPS_PRESETS), -1, harps_note_on, harps_render,
    0xC4A0, {P_E1, P_E2, P_E3, P_E6}, HS_SLOTS, 0, 0, 0,
    .ownenv = 1, .done = harps_done,
};
