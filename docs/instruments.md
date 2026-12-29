# Instrument tracks

![Studio Instruments tab](images/instruments.png)

Open [orchestra-synth.dreamer](../examples/orchestra-synth.dreamer) for compact playback or [orchestra.dreamer](../examples/orchestra.dreamer) for the same score using a local SoundFont. This 24-second study moves from strings, flute and harp to koto, kalimba, sitar and shakuhachi at 8 seconds, then guitar, synth bass and drums at 16 seconds.

In **Instruments** select a family and sound. Click **+ Track**, move the playhead and click **+ Note at playhead**. Double-click a cell to edit onset, duration, MIDI pitch or velocity. Add notes at the same beat to form chords. Select an existing track to change level, pan or sound. **Replace sound** keeps its notes. The original drums, bass and lead levels in **Mixer & notes** are independent of these tracks.

## Playback choices

- **synth** generates approximate electronic colours using shared harmonic, envelope and noise models. Many presets sound similar. Native players synthesize notes during playback.
- **soundfont** uses a local General MIDI SF2 bank through FluidSynth 2. Sound quality and available presets depend on the bank. WAV, Studio and MP4 use stereo playback. Native export embeds a compressed 8 kHz mono mix of these tracks and vocals, adding about 4250 bytes per occupied second. The recipient needs no SF2 bank. Use synth for tight size budgets.

The Docker build installs Debian's libfluidsynth3 and timgm6mb-soundfont packages. For desktop or CLI install FluidSynth 2 and a licensed General MIDI SF2 bank. On Debian or Ubuntu use `sudo apt install libfluidsynth3 timgm6mb-soundfont`. Set `DREAMER_SF2` to an absolute file path if the bank is not at /usr/share/sounds/sf2/default-GM.sf2. Set `DREAMER_FLUIDSYNTH` to the library file if automatic discovery fails. Restart Studio after changing environment variables.

Optional `DREAMER_SF2_MAP` names a local JSON file with zero-based bank and program pairs. For example, `{"oud":[2,17]}` uses bank 2 program 17 for the oud track if your chosen bank provides it. Mapped drum tracks use the written MIDI key. Local paths stay outside the project. Verify bank licensing before publishing. The repository contains no SoundFont files.

## Prompt and project format

```text
12 seconds 96 BPM aurora soundfont violin harp flute
8 seconds 120 BPM neon tunnel electric guitar synth bass kick snare
```

Keywords sketch up to 128 beats. They use basic repeating patterns. For a full arrangement ask a coding agent to write explicit parts. The default lead is muted when keywords generate tracks. For instrumental-only scores set vocal events to an empty list. Set drums, bass and lead levels to zero to hear only your tracks.

Inside score, add a bank and a list of tracks alongside the existing fields.

```json
{
  "bank": "synth",
  "tracks": [
    {"instrument": "harp", "level": 75, "pan": -30,
     "notes": [[0, 1, 60, 90], [0.5, 1, 64, 82], [1, 2, 67, 75]]}
  ]
}
```

Each note is [start beat, duration in beats, MIDI key, velocity]. Start at beat zero. Use up to 32 tracks and 4096 notes total. Drum kit entries use their designated key. In SoundFont mode, avoid overlapping the same key on a single track. The native synth uses 24 kHz and may sound different at high pitches.

## Catalogue

The 233 identifiers comprise the 128 General MIDI programs, 47 drum keys and 58 additional mappings. Additional mappings reuse the named standard preset unless a local override is configured. These approximations do not reproduce the performance techniques of the original instruments.

### Pianos

`grand_piano`, `bright_piano`, `electric_grand`, `honky_tonk`, `electric_piano`, `electric_piano_2`, `harpsichord`, `clavinet`

### Tuned percussion

`celesta`, `glockenspiel`, `music_box`, `vibraphone`, `marimba`, `xylophone`, `tubular_bells`, `dulcimer`

### Organs

`drawbar_organ`, `percussive_organ`, `rock_organ`, `church_organ`, `reed_organ`, `accordion`, `harmonica`, `bandoneon`

### Guitars

`nylon_guitar`, `steel_guitar`, `jazz_guitar`, `clean_guitar`, `muted_guitar`, `overdrive_guitar`, `distortion_guitar`, `guitar_harmonics`

### Basses

`acoustic_bass`, `electric_bass`, `pick_bass`, `fretless_bass`, `slap_bass`, `slap_bass_2`, `synth_bass`, `synth_bass_2`

### Strings

`violin`, `viola`, `cello`, `double_bass`, `tremolo_strings`, `pizzicato_strings`, `harp`, `timpani`

### Ensembles

`strings`, `slow_strings`, `synth_strings`, `synth_strings_2`, `choir_aahs`, `voice_oohs`, `synth_voice`, `orchestra_hit`

### Brass

`trumpet`, `trombone`, `tuba`, `muted_trumpet`, `french_horn`, `brass_section`, `synth_brass`, `synth_brass_2`

### Reeds

`soprano_sax`, `alto_sax`, `tenor_sax`, `baritone_sax`, `oboe`, `english_horn`, `bassoon`, `clarinet`

### Pipes

`piccolo`, `flute`, `recorder`, `pan_flute`, `bottle`, `shakuhachi`, `whistle`, `ocarina`

### Synth leads

`square_lead`, `saw_lead`, `calliope_lead`, `chiff_lead`, `charang_lead`, `voice_lead`, `fifths_lead`, `bass_lead`

### Synth pads

`new_age_pad`, `warm_pad`, `polysynth_pad`, `choir_pad`, `bowed_pad`, `metallic_pad`, `halo_pad`, `sweep_pad`

### Synth effects

`rain`, `soundtrack`, `crystal`, `atmosphere`, `brightness`, `goblins`, `echoes`, `sci_fi`

### Traditional

`sitar`, `banjo`, `shamisen`, `koto`, `kalimba`, `bagpipes`, `fiddle`, `shanai`

### Percussive

`tinkle_bell`, `agogo`, `steel_drums`, `woodblock`, `taiko`, `melodic_tom`, `synth_drum`, `reverse_cymbal`

### Sound effects

`guitar_noise`, `breath_noise`, `seashore`, `bird`, `telephone`, `helicopter`, `applause`, `gunshot`

### Drum kit

`acoustic_kick`, `kick`, `side_stick`, `snare`, `clap`, `electric_snare`, `low_floor_tom`, `closed_hat`, `high_floor_tom`, `pedal_hat`, `low_tom`, `open_hat`, `low_mid_tom`, `high_mid_tom`, `crash`, `high_tom`, `ride`, `china_cymbal`, `ride_bell`, `tambourine`, `splash`, `cowbell`, `crash_2`, `vibraslap`, `ride_2`, `high_bongo`, `low_bongo`, `mute_high_conga`, `open_high_conga`, `low_conga`, `high_timbale`, `low_timbale`, `high_agogo`, `low_agogo`, `cabasa`, `maracas`, `short_whistle`, `long_whistle`, `short_guiro`, `long_guiro`, `claves`, `high_woodblock`, `low_woodblock`, `mute_cuica`, `open_cuica`, `mute_triangle`, `triangle`

### Orchestral extensions

| Instrument | Default substitute |
| --- | --- |
| `bass_clarinet` | `clarinet` |
| `contrabassoon` | `bassoon` |
| `alto_flute` | `flute` |
| `bass_flute` | `flute` |
| `cor_anglais` | `english_horn` |
| `bass_trombone` | `trombone` |
| `cornet` | `trumpet` |
| `flugelhorn` | `french_horn` |
| `euphonium` | `tuba` |
| `wagner_tuba` | `french_horn` |
| `violin_section` | `strings` |
| `gong` | `china_cymbal` |
| `tam_tam` | `china_cymbal` |
| `concert_bass_drum` | `acoustic_kick` |
| `crotales` | `glockenspiel` |

### Regional strings

| Instrument | Default substitute |
| --- | --- |
| `oud` | `nylon_guitar` |
| `saz` | `shamisen` |
| `bouzouki` | `steel_guitar` |
| `mandolin` | `steel_guitar` |
| `charango` | `nylon_guitar` |
| `ukulele` | `nylon_guitar` |
| `erhu` | `fiddle` |
| `sarangi` | `fiddle` |
| `sarod` | `sitar` |
| `veena` | `sitar` |
| `pipa` | `shamisen` |
| `guzheng` | `koto` |
| `qanun` | `dulcimer` |
| `santur` | `dulcimer` |
| `kora` | `harp` |
| `balalaika` | `banjo` |
| `morin_khuur` | `cello` |

### Regional winds

| Instrument | Default substitute |
| --- | --- |
| `duduk` | `english_horn` |
| `ney` | `flute` |
| `bansuri` | `flute` |
| `dizi` | `piccolo` |
| `quena` | `pan_flute` |
| `zurna` | `shanai` |
| `didgeridoo` | `tuba` |
| `sheng` | `reed_organ` |

### Regional percussion

| Instrument | Default substitute |
| --- | --- |
| `tabla` | `high_bongo` |
| `djembe` | `low_conga` |
| `darbuka` | `open_high_conga` |
| `cajon` | `snare` |
| `bodhran` | `low_floor_tom` |
| `daf` | `tambourine` |
| `gamelan` | `vibraphone` |
| `balafon` | `marimba` |
| `handpan` | `steel_drums` |

### Modern

| Instrument | Default substitute |
| --- | --- |
| `sub_bass` | `synth_bass` |
| `acid_bass` | `synth_bass_2` |
| `supersaw` | `saw_lead` |
| `fm_keys` | `electric_piano_2` |
| `drum_machine` | `electric_snare` |
| `trap_hat` | `closed_hat` |
| `kick_808` | `kick` |
| `synth_pluck` | `muted_guitar` |
| `theremin` | `whistle` |
