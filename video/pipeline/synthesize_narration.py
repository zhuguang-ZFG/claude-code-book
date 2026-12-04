"""Synthesize versioned narration with provider timestamps, never estimates."""

from __future__ import annotations

import argparse
import asyncio
import base64
import hashlib
import html
from http.client import HTTPSConnection
import json
import math
import os
from pathlib import Path
import subprocess
FISH_AUDIO_MODEL = "s2-pro"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def caption_cues(text: str, events: list[dict], duration: float) -> list[dict]:
    positions = [i for i, char in enumerate(text) if char.isalnum()]
    expected = "".join(text[i] for i in positions)
    words = [event for event in events if event["type"] == "WordBoundary"]
    actual = "".join(char for word in words for char in html.unescape(word["text"])
                     if char.isalnum())
    if not words or expected != actual:
        raise ValueError("Narration text does not match provider boundaries")
    cursor, tokens, previous = 0, [], 0.0
    for word in words:
        count = sum(char.isalnum() for char in html.unescape(word["text"]))
        if not count:
            continue
        start, end = word["offset"] / 1e7, (word["offset"] + word["duration"]) / 1e7
        if not all(math.isfinite(t) for t in (start, end)) or not (
                previous <= start < end <= duration + .08):
            raise ValueError("Invalid or overlapping provider timestamps")
        first = positions[cursor] if cursor else 0
        cursor += count
        last = positions[cursor] if cursor < len(positions) else len(text)
        tokens.append({"start": start, "end": end, "text": text[first:last]})
        previous = end
    cues, group = [], None
    for token in tokens:
        if group and (len(group["text"]) + len(token["text"]) > 29
                      or token["end"] - group["start"] > 4.8
                      or token["start"] - group["end"] > .6):
            cues.append(group)
            group = None
        if group is None:
            group = dict(token)
        else:
            group["text"] += token["text"]
            group["end"] = token["end"]
        if group["text"].endswith(tuple("。！？；")):
            cues.append(group)
            group = None
    if group:
        cues.append(group)
    return cues


def probe(path: Path, ffprobe: str) -> float:
    return float(subprocess.check_output([
        ffprobe, "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path),
    ]))


def fish_audio_events(response, audio) -> list[dict]:
    snapshots = {}
    data = []
    for raw in response:
        line = raw.rstrip(b"\r\n")
        if line.startswith(b"data:"):
            data.append(line[5:].lstrip(b" "))
        if line or not data:
            continue
        payload = b"\n".join(data)
        data.clear()
        if payload == b"[DONE]":
            break
        item = json.loads(payload)
        audio.write(base64.b64decode(item["audio_base64"], validate=True))
        if item["alignment"] is not None:
            snapshots[item["chunk_seq"]] = (
                item["chunk_audio_offset_sec"], item["alignment"]["segments"])
    if data:
        raise ValueError("Incomplete Fish Audio event stream")

    events = []
    for chunk in sorted(snapshots):
        offset, segments = snapshots[chunk]
        for segment in segments:
            start = round((offset + segment["start"]) * 1e7)
            end = round((offset + segment["end"]) * 1e7)
            events.append({"type": "WordBoundary", "text": segment["text"],
                           "offset": start, "duration": end - start})
    return events


def record_fish_audio(path: Path, speech: str, voice: str, model: str,
                      speed: float) -> list[dict]:
    key = os.environ.get("FISH_AUDIO_API_KEY")
    if not key:
        raise ValueError("Set FISH_AUDIO_API_KEY to synthesize with Fish Audio")
    # Keep the alignment text comparable to the written narration.
    payload = json.dumps({"text": speech, "reference_id": voice, "format": "mp3",
                          "normalize": False,
                          "prosody": {"speed": speed}}).encode("utf-8")
    conn = HTTPSConnection("api.fish.audio", timeout=120)
    try:
        conn.request("POST", "/v1/tts/stream/with-timestamp", body=payload,
                     headers={"Authorization": f"Bearer {key}",
                              "Content-Type": "application/json",
                              "Accept": "text/event-stream", "model": model})
        with conn.getresponse() as response:
            if response.status != 200:
                raise RuntimeError(f"Fish Audio request failed (HTTP {response.status})")
            with path.open("wb") as audio:
                return fish_audio_events(response, audio)
    finally:
        conn.close()


async def synthesize(bundle: Path, output: Path, count: int, voice: str,
                     rate: str, ffprobe: str, *, provider: str = "edge",
                     model: str = FISH_AUDIO_MODEL) -> dict:
    if provider == "fish-audio":
        speed = 1 + float(rate.removesuffix("%")) / 100
        if not rate.endswith("%") or not .5 <= speed <= 2:
            raise ValueError("Fish Audio rate must be a percentage from -50% to +100%")
        settings = {"voice": voice, "rate": rate, "engine": "fish-audio", "model": model}
        timing = "fish-audio-alignment"
    elif provider == "edge":
        import edge_tts

        settings = {"voice": voice, "rate": rate, "pitch": "+0Hz", "engine": "edge-tts",
                    "engine_version": edge_tts.__version__}
        timing = "provider-word-boundaries-not-forced-alignment"
    else:
        raise ValueError(f"Unknown narration provider: {provider}")

    manifest_path = bundle / "manifest.json"
    source = json.loads(manifest_path.read_text(encoding="utf-8"))
    selected = source["scenes"][:count]
    if count < 1 or len(selected) != count:
        raise ValueError("Requested scene count is not present in the bundle")
    output.mkdir(parents=True, exist_ok=True)
    records = []
    for scene in selected:
        path = bundle / scene["text_file"]
        if digest(path) != scene["text_sha256"]:
            raise ValueError(f"Text changed after preparation: {path}")
        speech = path.read_text(encoding="utf-8").strip()
        identity = {"text_sha256": scene["text_sha256"], **settings}
        audio_path = output / f"scene-{scene['id']:02d}.mp3"
        metadata_path = audio_path.with_suffix(".json")
        if metadata_path.exists():
            record = json.loads(metadata_path.read_text(encoding="utf-8"))
            if record["identity"] != identity or digest(audio_path) != record["audio_sha256"]:
                raise ValueError(f"Existing recording differs; choose a new output: {audio_path}")
            record["cues"] = caption_cues(record["text"], record["events"], record["duration"])
            metadata_path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n",
                                     encoding="utf-8")
        else:
            if audio_path.exists():
                raise FileExistsError(audio_path)
            temporary = audio_path.with_suffix(".partial")
            try:
                if provider == "fish-audio":
                    events = await asyncio.to_thread(
                        record_fish_audio, temporary, speech, voice, model, speed)
                else:
                    events = []
                    talk = edge_tts.Communicate(speech, voice, rate=rate, pitch="+0Hz",
                                               boundary="WordBoundary")
                    with temporary.open("wb") as stream:
                        async for event in talk.stream():
                            if event["type"] == "audio":
                                stream.write(event["data"])
                            else:
                                events.append(event)
                duration = probe(temporary, ffprobe)
                cues = caption_cues(speech, events, duration)
                record = {"id": scene["id"], "title": scene["title"], "identity": identity,
                          "audio_file": audio_path.name, "duration": duration,
                          "audio_sha256": digest(temporary), "text": speech,
                          "timing_method": timing, "events": events, "cues": cues}
                temporary.replace(audio_path)
            finally:
                temporary.unlink(missing_ok=True)
            metadata_path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n",
                                     encoding="utf-8")
        records.append(record)
        print(f"VOICE {scene['id']:02d}: {record['duration']:.2f}s, {len(record['cues'])} cues",
              flush=True)
    result = {"source_manifest_sha256": digest(manifest_path), "scenes": records}
    (output / "recordings.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--count", type=int, default=3)
    parser.add_argument("--provider", choices=("edge", "fish-audio"), default="edge")
    parser.add_argument("--voice", help="Edge voice name or Fish Audio reference ID")
    parser.add_argument("--model", help=f"Fish Audio generation model (default: {FISH_AUDIO_MODEL})")
    parser.add_argument("--rate", default="-3%")
    parser.add_argument("--ffprobe", default="ffprobe")
    args = parser.parse_args()
    if args.provider == "fish-audio" and not args.voice:
        parser.error("--provider fish-audio requires --voice with a Fish Audio reference ID")
    if args.provider == "edge" and args.model:
        parser.error("--model applies to --provider fish-audio")
    asyncio.run(synthesize(args.bundle, args.output, args.count,
                           args.voice or "zh-CN-YunxiNeural", args.rate, args.ffprobe,
                           provider=args.provider, model=args.model or FISH_AUDIO_MODEL))


if __name__ == "__main__":
    main()
