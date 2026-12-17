<p align="center"><img src="assets/feedback69/splash.png" alt="FEEDBACK 69, the boot screen" width="240"></p>

<p align="center"><b>FEEDBACK 69</b><br>
A firmware for the M-VAVE FM-1 for late-sixties guitar: fuzz, valve amps, a photocell vibe, keys of the era, and
original jam songs to play along with.<br>
Free and open source (GPL-3.0), based on <a href="https://github.com/HistoryOfSky/m-pyre">M-PYRE</a> by History Of
Sky, which is based on <a href="https://github.com/isod89/sloop-fm1">SLOOP</a> and
<a href="https://github.com/hugelton/Felucca">Felucca</a>.</p>

<p align="center">
<a href="MANUAL.md">Manual</a> ·
<a href="jams/README.md">Jam songs</a> ·
<a href="CHANGELOG.md">What's new</a>
</p>

---

FEEDBACK 69 keeps everything M-PYRE does (real guitar and bass samples through amp models, a pedalboard, the step
sequencer, the LIVE view for bends, vibrato and palm mutes) and points it at the late sixties: the amps, pedals, drums,
bass and keyboards of that sound, and six play-along jams in the styles of the era. All of it is original: no riffs,
bass lines or titles of records are used, and no names of players or makers.

> **Status:** 1.0, not yet tried on a real FM-1. Custom firmware: install it at your own risk. Your FM-1 can go back
> to the official firmware at any time (see [Going back](#going-back)).

## What's in it

- **Amps:** PLEXI, the CLEAN amp's tone pushed into a warm breakup that cleans up with a soft touch or the volume;
  CLEAN, HIGH, LEAD and BASS as in M-PYRE.
- **Pedals:** ROUND, a two-transistor fuzz that cleans up with VOL; OCTFZ, an octave-up fuzz; VIBE, a photocell
  modulator, and VIBR, its vibrato. Plus M-PYRE's boost, drives, fuzz, octaver, phaser, flanger, chorus, tremolo,
  delay, reverbs, wah and whammy.
- **Keys of the era:** a plucked-string harpsichord (HARPSICHRD, 8FT, 4FT, LUTE STOP, BAROQUE PL), a tape-replay
  flute Mellotron with wow, flutter and its 8-second tape, and M-PYRE's organs.
- **60S KIT and 60S BASS:** the drums tuned and darkened as a sixties kit with a tape top end; a round, thumping
  flatwound-style bass.
- **Six jam songs** ([jams/](jams/README.md)): drum and bass backing tracks, from a slow 12/8 blues to a one-chord
  funk, each a whole form that goes round until you stop it.
- **Practising:** HOLD a section, jump to one, mutes that stay through the song, a count-in, any tempo without a
  change of key ([manual](MANUAL.md#12-practising-with-a-song)).

## Install

There is no hosted installer for FEEDBACK 69 yet. Build it ([BUILDING.md](BUILDING.md)), then:

1. **Back up first:** with the editor (`web/editor.html` in Chrome or Edge), save a backup of your projects and
   samples.
2. Install the firmware: `python3 tools/fm1_install.py build/felucca.fwsc` (needs `pip install mido python-rtmidi`;
   a USB **data** cable, plugged in directly).
3. Install the sound pack: in the editor, **Connect** → **samples** → **Install sound pack** with
   `build/mpyre/soundpack.bin`. It fills the four user sample slots (USR1 to USR4).

The package has M-PYRE's identity, so the FM-1 takes it as an update over M-PYRE, and M-PYRE's installer can put
M-PYRE back.

### Going back

To return to the official firmware, use M-VAVE's own updater, **M-UPGRADE** (m-vave.com → Downloads → PC Software),
with the official firmware (PC Firmware → FM-1 V15). If it does not find the FM-1, close every other app and browser
tab that uses MIDI.

### Rescue

- **The FM-1 no longer starts:** hold **OCT−** alone while switching it on (*FEEDBACK 69 USB RESCUE*), then install
  again.
- **An install was cut off:** the FM-1 stays in update mode; run the install again and it finishes.
- If an FM-1 no longer starts at all, recovery needs
  [FM-1-transporter](https://github.com/kurogedelic/FM-1-transporter).

## Your first riff

1. Switch the FM-1 on. Track 1 is a rhythm guitar (HI-GAIN), track 2 the lead, track 3 the bass, track 4 the drums.
2. Press **ALGORITHM** to pick a track and **PRESETS** to change its sound.
3. On track 4, press **REC** and play a beat on the keys. Press **REC** again on the "1" after your last bar: the
   loop closes, its length sets the tempo, and it plays.
4. Go to track 1, press **REC** and play a riff over it.
5. Tap **SEQ** for the NOTES page: **KNOB 1** picks a note, **KNOB 4** (FORCE) set to **PALM** palm-mutes it.
6. Tap **HOME** for the LIVE view and play over the loop: chords, bend, vibrato and palm mutes are on the four knobs.

The [manual](MANUAL.md) explains the amp view, the pedals, the LIVE view and the drum editor.

## Compatibility

| | |
| --- | --- |
| Device | M-VAVE FM-1 (the official firmware can be put back at any time) |
| Installer and editor | **Chrome or Edge** on Windows, macOS or Linux (Web MIDI with SysEx) |
| Cable | a USB **data** cable, plugged directly (no hub) |
| USB audio | any computer that takes a class-compliant USB audio input (no driver) |
| On a computer | the FM-1 shows up as **FEEDBACK 69** (MIDI and audio) |

## Documentation

- [MANUAL.md](MANUAL.md): how to use FEEDBACK 69
- [jams/README.md](jams/README.md): the jam songs and how to practise with them
- [CHANGELOG.md](CHANGELOG.md): what changed from M-PYRE and SLOOP 2.8.1
- [BUILDING.md](BUILDING.md): build the firmware, run the tests
- [LICENSING.md](LICENSING.md): licences and credits
- [reference/sloop/](reference/sloop/): SLOOP's own manual and guide. The sequencer, song mode, MIDI, USB audio and
  the menu work as described there.

## Credits

- **FEEDBACK 69:** cdsferreira, with Claude (Anthropic) on the code. The boot screen is drawn by
  `tools/gen_fb69_art.py`.
- **[M-PYRE](https://github.com/HistoryOfSky/m-pyre):** History Of Sky (samples, cabinet IRs, artwork, sound design, the video and its music), with Claude
  (Anthropic) on the code.
- **[SLOOP](https://github.com/isod89/sloop-fm1)** by **isod89**: the groovebox M-PYRE is built on, with its
  contributors (see [reference/sloop/README-SLOOP.md](reference/sloop/README-SLOOP.md#credits-and-thanks)).
- **[Felucca](https://github.com/hugelton/Felucca)** by **Leo Kuroshita** (@kurogedelic) / **Hügelton Instruments**:
  the engines, the sequencer, the editor and the installer SLOOP is built on.
- **Clipper** by **3dSam**: the HYBRID voice (GPL-3.0).
- Piano, vibes, strings and the Mellotron's flute: Versilian Studios VSCO-2 CE and VCSL (CC0). Fonts: Barlow Condensed on the FM-1,
  Terminus in the editor, and Black Ops One, Damion, Pacifico, Racing Sans One and Russo One for the amp names (all
  SIL OFL 1.1). Icons: Fukiai (MIT, Hügelton Instruments). PHASE after CrispyZebra (GPL); FM6: msfa from Dexed
  (Apache-2.0).

## Licence

Code: GPL-3.0-only (see [LICENSE](LICENSE)). History Of Sky's guitar and bass samples, cabinet IRs and artwork: CC BY 4.0; the
drum samples: CC0 (see [LICENSING.md](LICENSING.md)). No
warranty. M-VAVE and FM-1 are trademarks of their owners; FEEDBACK 69 and M-PYRE are not affiliated with M-VAVE.
