"""Original soft electronic score, cue-driven ducking and restrained transition SFX."""

import json
import math
from pathlib import Path
import subprocess
import wave

import numpy as np

from .synthesize_narration import digest
from .visual_showcase import executable

RATE = 48000
BPM = 74
BEAT = 60 / BPM
BAR = 4 * BEAT
CHORDS = ((50, 57, 60, 64), (46, 53, 57, 60), (53, 60, 64, 67), (48, 55, 62, 64))
MELODY = (74, 69, 72, 76, 69, 72, 77, 74, 76, 72, 69, 67, 74, 72, 69, 72)


def frequency(midi):
    return 440 * 2 ** ((midi - 69) / 12)


def score_segment(start, samples, rate=RATE):
    """Render by absolute time so scene joins retain pad phase and note tails."""
    t = start + np.arange(samples, dtype=np.float64) / rate
    result = np.zeros(samples, dtype=np.float64)
    chord_length = 4 * BAR
    for index in range(max(0, math.floor((start - 2) / chord_length)), math.floor(t[-1] / chord_length) + 1):
        age = t - index * chord_length
        env = np.clip(age / 1.8, 0, 1) * np.clip((chord_length + 1.8 - age) / 1.8, 0, 1)
        for note in CHORDS[index % len(CHORDS)]:
            f = frequency(note)
            pad = np.sin(2 * np.pi * f * t) + .16 * np.sin(2 * np.pi * f * 2 * t + .2)
            pad *= 1 + .06 * np.sin(2 * np.pi * .15 * t)
            result += .008 * env * pad
    # Sparse, low-passed synth plucks; the sequence is composed here, not sampled.
    for index in range(max(0, math.floor((start - 5) / (2 * BEAT))), math.floor(t[-1] / (2 * BEAT)) + 1):
        event = index * 2 * BEAT
        left, right = max(0, round((event - start) * rate)), min(samples, round((event + 5 - start) * rate))
        if left >= right:
            continue
        age = t[left:right] - event
        f = frequency(MELODY[index % len(MELODY)])
        env = np.minimum(1, age / .015) * np.exp(-age / .7)
        result[left:right] += .018 * env * (np.sin(2 * np.pi * f * age) + .12 * np.sin(4 * np.pi * f * age))
    # A soft pulse on every other beat; no bright hats under speech.
    for index in range(max(0, math.floor((start - .6) / (2 * BEAT))), math.floor(t[-1] / (2 * BEAT)) + 1):
        event = index * 2 * BEAT
        left, right = max(0, round((event - start) * rate)), min(samples, round((event + .6 - start) * rate))
        if left >= right:
            continue
        age = t[left:right] - event
        env = np.minimum(1, age / .008) * np.exp(-age / .11)
        result[left:right] += .018 * env * np.sin(2 * np.pi * (62 * age + 2 * (1 - np.exp(-age * 20))))
    return result.astype(np.float32)


def duck_envelope(scene, samples, rate=RATE):
    grid = np.arange(math.ceil(samples / rate * 100) + 1) / 100
    control = np.zeros(len(grid))
    for cue in scene["cues"]:
        rise = np.clip((grid - (cue["start"] - .22)) / .18, 0, 1)
        fall = np.clip((cue["end"] + .65 - grid) / .55, 0, 1)
        control = np.maximum(control, np.minimum(rise, fall))
    gain = 1 - .68 * control
    return np.interp(np.arange(samples) / rate, grid, gain).astype(np.float32)


def effect_segment(scene, samples, rate=RATE):
    track = np.zeros(samples, dtype=np.float32)
    events = [(0, "transition")]
    if scene["id"] in (5, 6, 7, 8, 10):
        target = {5: "returned", 6: "deny", 7: "boundary", 8: "lost", 10: "unknown"}[scene["id"]]
        events += [(beat["start"], "fault") for beat in scene["beats"] if beat["key"] == target]
    for start, kind in events:
        length = .52 if kind == "transition" else .34
        offset = round(start * rate)
        count = min(round(length * rate), samples - offset)
        if count <= 0:
            continue
        age = np.arange(count) / rate
        env = np.sin(np.pi * age / length) ** 2
        if kind == "transition":
            signal = .007 * env * (np.sin(2 * np.pi * (180 * age + 150 * age * age)) + .2 * np.sin(2 * np.pi * 360 * age))
        else:
            signal = .010 * env * np.sin(2 * np.pi * (380 * age - 100 * age * age))
        track[offset:offset + count] += signal.astype(np.float32)
    return track


def open_wave(path):
    handle = wave.open(str(path), "wb")
    handle.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
    return handle


def pcm(values):
    return np.rint(np.clip(values, -1, 1) * 32767).astype("<i2").tobytes()


def build_mix(output, data, *, dry_source):
    """Keep the exact dry narration and verify that music stays below active speech."""
    dry_source = Path(dry_source)
    dry = output / "narration-voice.wav"
    dry.write_bytes(dry_source.read_bytes())
    reports = []
    with wave.open(str(dry)) as source, open_wave(output / "music-bed.wav") as raw_music, \
            open_wave(output / "music-ducked.wav") as ducked_music, \
            open_wave(output / "effects.wav") as effects, open_wave(output / "mix-pre.wav") as mixed:
        if source.getframerate() != RATE or source.getnchannels() != 1 or source.getnframes() != data["frames"] * 1600:
            raise ValueError("Dry narration format or length mismatch")
        for scene in data["scenes"]:
            count = scene["frames"] * 1600
            start = scene["start_frame"] / data["fps"]
            voice = np.frombuffer(source.readframes(count), dtype="<i2").astype(np.float32) / 32768
            music = score_segment(start, count) * 2.5
            absolute = start + np.arange(count) / RATE
            edge = np.minimum(np.clip(absolute / 3, 0, 1), np.clip((data["duration"] - absolute) / 4, 0, 1))
            music *= edge.astype(np.float32)
            gain = duck_envelope(scene, count)
            bed = music * gain
            sfx = effect_segment(scene, count)
            mask = np.zeros(count, dtype=bool)
            for cue in scene["cues"]:
                mask[round(cue["start"] * RATE):round(cue["end"] * RATE)] = True
            voice_rms = float(np.sqrt(np.mean(voice[mask] ** 2)))
            bed_rms = float(np.sqrt(np.mean(bed[mask] ** 2)))
            # Require >= 20 dB separation on active narration for this scene.
            safety = min(1., voice_rms / max(bed_rms, 1e-9) / 10)
            bed *= safety
            gap = 20 * math.log10(voice_rms / max(bed_rms * safety, 1e-9))
            total = voice + bed + sfx
            if float(np.max(np.abs(total))) >= .995:
                raise ValueError("Pre-normalized mix would clip")
            raw_music.writeframes(pcm(music))
            ducked_music.writeframes(pcm(bed))
            effects.writeframes(pcm(sfx))
            mixed.writeframes(pcm(total))
            reports.append({"scene": scene["id"], "speech_music_gap_db": gap,
                            "music_safety_gain": safety, "duck_min": float(gain.min()),
                            "duck_max": float(gain.max()), "peak": float(np.max(np.abs(total)))})
    ffmpeg = executable("ffmpeg")
    result = subprocess.run([ffmpeg, "-hide_banner", "-i", str(output / "mix-pre.wav"),
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=9:print_format=json", "-f", "null", "-"], capture_output=True, text=True, check=True)
    values, _ = json.JSONDecoder().raw_decode(result.stderr[result.stderr.rfind("{"):])
    filters = "loudnorm=I=-16:TP=-1.5:LRA=9:linear=true:" + ":".join(
        f"{key}={values[value]}" for key, value in [("measured_I", "input_i"), ("measured_TP", "input_tp"),
        ("measured_LRA", "input_lra"), ("measured_thresh", "input_thresh"), ("offset", "target_offset")])
    subprocess.run([ffmpeg, "-n", "-v", "error", "-i", str(output / "mix-pre.wav"), "-af", filters,
                    "-ar", str(RATE), "-c:a", "pcm_s16le", str(output / "narration.wav")], check=True)
    report = {"style": "soft electronic ambient", "bpm": BPM,
              "provenance": "Original local oscillator score and SFX; no downloaded music or sampled recordings",
              "voice_unchanged": digest(dry) == digest(dry_source), "voice_sha256": digest(dry),
              "ducking": "cue-driven, gain 0.32 during speech; 0.18 s attack, 0.55 s release",
              "music": "music-ducked.wav", "sfx": "effects.wav", "scenes": reports,
              "stems": {name: digest(output / name) for name in ("narration-voice.wav", "music-bed.wav", "music-ducked.wav", "effects.wav", "mix-pre.wav", "narration.wav")},
              "passed": all(row["speech_music_gap_db"] >= 19.99 for row in reports),
              "subjective_listening": "pending"}
    (output / "soundtrack-validation.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    data["audio_design"] = report
    print(f"MIXED: minimum speech/music gap {min(row['speech_music_gap_db'] for row in reports):.1f} dB", flush=True)
    return report
