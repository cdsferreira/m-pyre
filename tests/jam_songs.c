/* SPDX-License-Identifier: GPL-3.0-only */
/* Copyright (C) 2026 cdsferreira (FEEDBACK 69) */
/* The jam songs (tools/jam_songs.py -> build/jams/jams.h) built as projects on the host and played through the
 * firmware's song mode: OUTDIR/NN.bin (the sections A..D as project.c's bytes, for "jam_songs.py pack"), NN.wav (the
 * whole form once, drums and bass) and NN-lead.wav (its first bars twice, a phrase played on the player's track).
 * Checks each: every section plays in its turn, the player's track keeps its sound, nothing hangs after STOP.
 *   build/host/jam_songs OUTDIR */
#define FELUCCA_ARRANGER 1
#include <stdint.h>
static uint32_t host_slots[4u * 0x14000u / 4u];
#define SMP_USER_XIP(k) ((const uint8_t *)host_slots + (k) * SMP_USER_SIZE)
#define main hostsim_main
#include "hostsim.c"
#undef main
#include <assert.h>
#define PROJ_HOST 1
static uint32_t trk_def_engine(uint32_t i) { static const uint8_t E[NPART] = {4, 4, 4}; return i < NPART ? E[i] : 0u; }
#include "../firmware/src/project.c"
static struct { uint8_t force; } ui;
static uint8_t sync_reload;
#include "../firmware/src/arranger_scene.c"
#include "jams.h"

static void preset(track_t *t, const char *name)
{
    uint32_t i;
    for (i = 0; i < ENGINES[4]->npresets; i++)
        if (!strcmp(ENGINES[4]->presets[i].name, name)) {
            host_preset(t, 4, i);
            return;
        }
    fprintf(stderr, "no preset %s\n", name);
    exit(1);
}

static void build(const jm_t *j, uint32_t s)
{
    const jm_sec_t *c = &j->s[s];
    uint32_t i, k;
    host_tracks_init();
    song.g[G_BPM] = j->bpm;
    song.g[G_SWING] = j->swing;
    song.g[G_RTYPE] = 1, song.g[G_RSIZE] = 60, song.g[G_RDAMP] = 70;
    song.g[G_DRREV] = 14;
    song.g[G_DRLVL] = 102;
    for (k = 0; k < NTRK; k++) {
        steps_clear(&trk[k]);
        trk[k].p[P_SLEN] = j->slen;
        trk[k].p[P_SDIV] = j->div;
    }
    preset(&trk[0], j->guitar);                        /* the player's: the lead sound .. */
    for (i = 0; i < j->npar; i++)
        trk[0].p[j->par[i][0]] = j->par[i][1];
    preset(&trk[1], "CLEAN GTR");                      /* .. and a clean one for the chords */
    trk[1].p[P_REV] = 26;
    preset(&trk[2], "60S BASS");                       /* round, thumping: as old flatwounds through a valve amp */
    trk[2].p[P_SGATE] = 118;
    trk[2].p[P_LEVEL] = 106;
    for (k = 0; k < 3u; k++)
        trk[k].p[P_SLEN] = j->slen, trk[k].p[P_SDIV] = j->div;
    for (i = 0; i < j->slen; i++) {
        const jm_step_t *d = &c->bass[i];
        step_t *st = &trk[2].step[i];
        st->time = d->time == 0 ? ST_NOTE : d->time == 1 ? ST_TIE : ST_REST;
        trk[2].micro[i] = c->mb[i];
        if (d->time == 0) {
            st->note[0] = d->note;
            st->n = 1;
            st->vel = d->vel;
            st->flags = d->slide ? SF_SLIDE : 0;
        }
        TDRUM->micro[i] = c->md[i];
        for (k = 0; k < DRUM_LANES; k++)
            if ((c->on[i] >> k) & 1u)
                dstep_set(&TDRUM->dstep[i], k, (c->lvl[i] >> (2u * k)) & 3u, 0);
    }
    TDRUM->p[P_E0] = DRUM_60S;                         /* 60S KIT: smaller drums, darker cymbals, a tape top */
    for (k = 0; k < NTRK; k++)                         /* (MUTE=bits: stems, to set the mix) */
        trk[k].p[P_MUTE] = getenv("MUTE") ? (atoi(getenv("MUTE")) >> k) & 1 : 0;
    song.sel = 0;
    for (k = 0; k < NTRK; k++)
        trk[k].engine = trk[k].eng_req;
    proj_capture(&proj_slot[s]);
}

static FILE *wav;
static uint32_t nclip, seen, cut_bass;
static void run(uint64_t n)
{
    static int32_t o[CTL * 2];
    uint32_t i;
    for (; n >= CTL; n -= CTL) {
        mix_block(o, CTL);
        for (i = 0; i < CTL * 2u; i++) nclip += o[i] >= 32700 || o[i] <= -32700;
        if (song.playing) seen |= 1u << arrangement_clock.index;
        for (i = 0; wav && i < CTL; i++) wav_put(wav, o[i * 2u], o[i * 2u + 1u]);
    }
}

static void play(const jm_t *j, const char *path, int lead)
{
    uint32_t i, k, r, div = j->div == 4 ? 3u : 4u, bars = 0, reps = lead ? 2u : 1u;
    uint64_t step = (uint64_t)FS * 60u / div / j->bpm, total;
    double at = 0, len = (double)FS * 60.0 / div / j->bpm;
    proj_apply(&proj_slot[0], 1);
    for (k = 0; k < NTRK; k++) trk[k].engine = trk[k].eng_req;
    arr_defaults(&arrangement);
    arrangement.count = j->norder;
    arrangement.loop = 1;
    for (i = 0; i < j->norder; i++) {
        arrangement.entry[i] = (arr_entry_t){j->order[i][0], j->order[i][1]};
        bars += j->order[i][1];
    }
    assert(arr_valid(&arrangement, arrangement_ready()));
    arrangement_enabled = 1;
    total = (uint64_t)FS * 240u * bars / j->bpm;
    wav = 0;
    run(FS / 2u);
    wav = fopen(path, "wb");
    assert(wav);
    seen = nclip = 0;
    if (lead) {
        uint32_t frames = (uint32_t)(len * j->slen * reps) / CTL * CTL + FS * 2u / CTL * CTL;
        double done = 0;
        int note = 0;
        wav_hdr(wav, frames);
        transport_req = 1;
        for (r = 0; r < reps; r++)
            for (i = 0; i < j->slen; i++) {
                const jm_step_t *d = &j->lead[i];
                if (d->time != 1u && note) trk_note_off(&trk[0], note), note = 0;
                if (d->time == 0u) trk_note_on(&trk[0], note = d->note, d->vel);
                at += len;
                while (done + CTL <= at) run(CTL), done += CTL;
            }
        if (note) trk_note_off(&trk[0], note);
        transport_req = 2;
        while (done + CTL <= frames) run(CTL), done += CTL;
        assert(ftell(wav) == 44l + (long)frames * 4l);
    } else {
        trk[0].p[P_PEDAL] = 2;                         /* (a pedal switched before PLAY stays) */
        wav_hdr(wav, (uint32_t)(total / CTL * CTL + FS * 2u / CTL * CTL));
        transport_req = 1;
        run(total);
        assert(seen == (1u << j->norder) - 1u && song.playing);
        assert(trk[0].p[P_PEDAL] == 2);
        transport_req = 2;
        run(FS * 2u);
        assert(!song.playing && trk[0].p[P_PEDAL] == 2);
        for (i = 0; i < NPART; i++)
            for (k = 0; k < NVOICE; k++) assert(!trk[i].v[k].gate);
    }
    fclose(wav);
    wav = 0;
    printf("  %-28s %5.1f s  full-scale samples %u\n", path, (double)total / FS, nclip);
}

/* M-PYRE practice, on the last jam (its sections still in proj_slot): COUNT-IN on PLAY, a mute kept through the
 * song's sections, HOLD and a jump to a section */
static void practice(const jm_t *j)
{
    uint32_t i, bar = FS * 240u / j->bpm, bars = 0;
    arr_defaults(&arrangement);
    arrangement.count = j->norder;
    arrangement.loop = 1;
    for (i = 0; i < j->norder; i++) {
        arrangement.entry[i] = (arr_entry_t){j->order[i][0], j->order[i][1]};
        bars += j->order[i][1];
    }
    arrangement_enabled = 1;
    play_count = 1;                                  /* COUNT-IN: a bar of clicks, then the song */
    transport_req = 1;
    run(bar - 4u * CTL);
    assert(ci_on && !song.playing);
    run(8u * CTL);
    assert(!ci_on && song.playing && !song.rec);
    trk[2].p[P_MUTE] = 1;                            /* the bass muted (GLO + key 3) while the song plays .. */
    mute_kept |= 4u;
    for (i = 0; i < bars + 2u; i++) {                /* .. stays muted through every section */
        run(bar);
        assert(trk[2].p[P_MUTE] == 1 && trk[1].p[P_MUTE] == 0);
    }
    arrangement_clock.jump = 2;                      /* SAVE + the second step's section: there on the next bar, held */
    run(bar + CTL);
    assert(arrangement_clock.index == 1u && arrangement_clock.hold);
    run(bar * 3u * (j->order[1][1] + 1u));
    assert(arrangement_clock.index == 1u && song.playing);
    arrangement_clock.hold = 0;                      /* HOLD again: the song goes on */
    run(bar * (j->order[1][1] + 1u));
    assert(arrangement_clock.index != 1u);
    transport_req = 2;
    run(FS);
    assert(!song.playing && !mute_kept);
    transport_req = 1;                               /* PLAY during the count-in: called off */
    run(4u * CTL);
    assert(ci_on);
    transport_req = 1;
    run(bar * 2u);
    assert(!ci_on && !song.playing);
    play_count = 0;
    transport_req = 1;                               /* COUNT-IN OFF: at once */
    run(4u * CTL);
    assert(song.playing && !arrangement_clock.hold);
    transport_req = 2;
    run(FS);
    printf("practice: COUNT-IN, a mute kept through the song, HOLD and a jump PASS\n");
}

int main(int argc, char **argv)
{
    const char *dir = argc > 1 ? argv[1] : "build/jams";
    FILE *f = fopen("build/mpyre/soundpack.bin", "rb");
    uint32_t i, s;
    char path[512];
    if (f) { if (fread(host_slots, 1, sizeof host_slots, f)) {} fclose(f); }
    for (i = 0; i < SMP_USER_SLOTS; i++)
        smp_user_scan(i);
    for (i = 0; i < JM_N; i++) {
        const jm_t *j = &JAMS[i];
        printf("%02u %s, %u BPM\n", i + 1u, j->name, j->bpm);
        for (s = 0; s < 4u; s++)
            build(j, s);
        snprintf(path, sizeof path, "%s/%02u.bin", dir, i + 1u);
        if (!(f = fopen(path, "wb"))) return 1;
        fwrite(proj_slot, sizeof proj_slot[0], 4, f);
        fclose(f);
        snprintf(path, sizeof path, "%s/%02u.wav", dir, i + 1u);
        play(j, path, 0);
        snprintf(path, sizeof path, "%s/%02u-lead.wav", dir, i + 1u);
        play(j, path, 1);
    }
    practice(&JAMS[JM_N - 1u]);
    printf("jam songs: %u, every section in its turn, the player's track kept, nothing hangs PASS\n", JM_N);
    return 0;
}
