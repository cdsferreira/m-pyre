# Jam songs

Six backing tracks, drums and bass, in late-sixties styles. The parts are original: no riff, bass line or title of a
record is used. Each is a whole form (four sections and their order) that goes round until you stop it.

The drums play the **60S KIT** and the bass is **60S BASS** (both need this firmware: an older one has no 60S KIT and
plays its last kit, SYN4, instead).

| File | Style | Key | Tempo | Play with | Guitar loaded on track 1 |
| --- | --- | --- | --- | --- | --- |
| [SLOW BURN](01-SLOW-BURN.sloopsong) | Slow 12/8 blues | A | 62 | A minor pentatonic / A blues | PLEXI GTR |
| [THREE ON FIRE](02-THREE-ON-FIRE.sloopsong) | Fast 3/4 with a jazz triplet feel | D | 148 | D minor pentatonic | FUZZ GTR |
| [VELVET ROOM](03-VELVET-ROOM.sloopsong) | Slow soul ballad | E | 70 | E major pentatonic | CLEAN GTR with VIBE |
| [DUST ROAD](04-DUST-ROAD.sloopsong) | Mid-tempo folk rock | E minor | 84 | E minor pentatonic | PLEXI GTR |
| [IRON BOOTS](05-IRON-BOOTS.sloopsong) | Heavy stomp | E | 104 | E minor pentatonic | FUZZ GTR |
| [ONE CHORD MILE](06-ONE-CHORD-MILE.sloopsong) | One-chord funk | D minor | 96 | D minor pentatonic / D Dorian | FUZZ GTR with OCTFZ |

## Load and play

Loading a song replaces the four sections A to D and the loop on the FM-1. Make a backup in the editor first.

1. Stop the FM-1 and open the editor. On **Song & sections**, press **Load a song file** and pick a jam.
2. On the FM-1, hold **SAVE** and press white key **13** until it says **SONG MODE**.
3. Press **PLAY**, and play on track 1. Track 2 has a clean sound for chords.

Tracks 1 and 2 are yours: the song has no notes there, so it leaves their sound alone. Switch pedals or turn knobs while
it plays; nothing is reset when the next section comes, and a note you hold rings on. (This needs a firmware with the jam
songs; an older one reloads the sounds at every section.)

## Practising

- **Slower or faster:** turn **SELECT** (the tempo), before PLAY or while the song plays. The key stays the same, and
  the tempo stays as you set it through every section.
- **One part over and over:** while the song plays, hold **SAVE** and press key **15**: the section playing repeats
  (*HOLD A*). Press it again and the song goes on (*SONG GOES ON*). Or hold **SAVE** and press key **1** to **4**: the
  song goes to that section on the next bar and holds it there.
- **Without the bass or the drums:** hold **GLO** and press key **3** (bass) or **4** (drums). The mute stays through
  every section until you stop the song.
- **A count-in:** menu (hold GLO) > SEQ > **COUNT-IN ON**: PLAY clicks one bar first, then the song starts. PLAY
  again during the clicks calls it off.

## The forms

- **SLOW BURN:** A = A7 D7 A7 A7; B = D7 D7 A7 A7; C = E7 D7 A7 E7; D = A7 D7 A7 A7. Order: A B C D B C.
- **THREE ON FIRE:** A = D7 (4 bars, twice); B = G7 G7 F C (twice); C = A7 (4 bars, twice); D = drum break on D. Order: A B A C D.
- **VELVET ROOM:** A = E G#m A Am; B = C#m B A D; C = F#m A E B; D = E G#m A Am. Order: A B D C.
- **DUST ROAD:** A = Em G D A; B = C D Em Em; C = Em G D A (driving); D = C Bm Am B7 (stops). Order: A B C D.
- **IRON BOOTS:** A = E7#9 riff; B = A C G B; C = E7#9 vamp for solos; D = stops and drum fills on E. Order: A B C D.
- **ONE CHORD MILE:** A = Dm7; B = Dm7; C = Dm7, busier; D = Dm7, breakdown. Order: A B C D.

Made by `tools/jam_songs.py` and `tests/jam_songs.c`: change the notes there and run the commands at its top.
