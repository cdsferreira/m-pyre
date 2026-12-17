/* SPDX-License-Identifier: GPL-3.0-only */
/* Modified for FEEDBACK 69 by cdsferreira, 2026 (CHANGELOG.md) */
/* Shared scene application for firmware and host audio integration tests. */
static uint32_t arrangement_ready(void)
{
    uint32_t i, ready = 0;
    for (i = 0; i < ARR_SCENES; i++)
        if (proj_ok(&proj_slot[i])) ready |= 1u << i;
    return ready;
}

/* the bars a section's loop takes (its longest pattern: ceil(LEN x step / bar), at least 1): the quick
 * chain (seq.c chain_*) plays each of its sections this long */
static uint32_t section_bars(uint32_t s)
{
    const project_t *p = &proj_slot[s & 3u];
    uint32_t k, bars = 1;
    if (!proj_ok(p))
        return 1;
    for (k = 0; k < NTRK; k++) {
        uint32_t len = (uint32_t)clamp(p->t[k].p[P_SLEN], 1, NSTEP), u = div_units((uint32_t)p->t[k].p[P_SDIV] % NDIV_STEP);
        uint32_t b = (len * u + 4u * BEAT_U - 1u) / (4u * BEAT_U);   /* (64 x 8 beats fits 32 bits) */
        if (b > bars)
            bars = b;
    }
    return bars > 64u ? 64u : bars;
}

/* the parts the song leaves to the player, a bit each: no notes on the part now, and none in any section, all of them
 * holding the same part. A section change (and the song's start and end) then keeps its sound as it is - the pedals and
 * knobs turned while jamming - and the notes held on it. (At least two sections; the magic only, no hash: audio ISR) */
static uint32_t song_free_parts(void)
{
    uint32_t k, i, j, m = 0;
    for (k = 0; k < NPART; k++) {
        const proj_trk_t *a = 0;
        uint32_t n = 0, ok = 1;
        for (j = 0; j < NSTEP; j++)
            ok &= trk[k].step[j].time != ST_NOTE || !trk[k].step[j].n;
        for (i = 0; i < ARR_SCENES && ok; i++) {
            const proj_trk_t *s = &proj_slot[i].t[k];
            if (proj_slot[i].magic != PROJ_MAGIC)
                continue;
            if (!a)
                for (a = s, j = 0; j < NSTEP; j++)
                    ok &= s->step[j].time != ST_NOTE || !s->step[j].n;
            else
                ok = !memcmp(a, s, sizeof *s);
            n++;
        }
        m |= (ok && n > 1u) << k;
    }
    return m;
}

/* Called only at an audio-block boundary, after validation of all slots at
 * start. The song keeps one tempo and global FX across every section (only the drum
 * level and reverb come from it). */
static void arrangement_apply(uint32_t scene)
{
    uint32_t k;
    int16_t mute[NTRK];
    for (k = 0; k < NTRK; k++)
        mute[k] = trk[k].p[P_MUTE];
    proj_leave = song_free_parts();
    for (k = 0; k < NTRK; k++) {
        track_t *t = &trk[k];
        if ((proj_leave >> k) & 1u)
            continue;
        seq_release(t);
        kh_release(t);                            /* (2.7: KBD HOLD's notes, and their MIDI note-offs) */
        trk_all_off(t);
        t->nheld = t->arp_phys = t->arp_note = t->rh_n = t->rskip_n = 0;
        t->arp_ch[0] = t->arp_ch[1] = t->arp_ch[2] = 0;
        t->rskip_lanes = 0;
    }
    proj_apply(&proj_slot[scene], 0);
    proj_leave = 0;
    for (k = 0; k < NTRK; k++)
        if ((mute_kept >> k) & 1u)
            trk[k].p[P_MUTE] = mute[k];
    sync_reload = 1;
    ui.force = 1;
}

/* ---- song mode keeps the loop you made: PLAY in song mode puts it aside (each section then plays
 * over the tracks), STOP (or the song's end) brings it back */
static project_t song_keep __attribute__((section(".pool")));
static uint8_t song_kept;
static void song_backup(void)                  /* (audio ISR: seq_start) */
{
    proj_capture(&song_keep);
    song_kept = 1;
    mute_kept = 0;
}
static void song_restore(void)                 /* (audio ISR: seq_stop) */
{
    uint32_t i;
    if (!song_kept)
        return;
    song_kept = 0;
    mute_kept = 0;
    proj_leave = song_free_parts();
    for (i = 0; i < NTRK; i++) {
        if ((proj_leave >> i) & 1u)
            continue;
        kh_release(&trk[i]);                      /* (2.7: KBD HOLD's notes, and their MIDI note-offs) */
        trk_all_off(&trk[i]);
        trk[i].nheld = trk[i].arp_phys = trk[i].arp_note = 0;
        trk[i].arp_ch[0] = trk[i].arp_ch[1] = trk[i].arp_ch[2] = 0;
    }
    proj_apply(&song_keep, 1);
    proj_leave = 0;
    song.sel = (uint8_t)(song_keep.sel < NTRK ? song_keep.sel : 0u);
    sync_reload = 1;
    ui.force = 1;
}
