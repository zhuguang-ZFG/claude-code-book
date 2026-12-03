"""Create a local Qwen3-TTS audition with measured sentence-level timings."""

from __future__ import annotations

import argparse
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import re
import time
import wave


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def split_sentences(text: str) -> list[str]:
    sentences = re.findall(r"[^。！？\n]+[。！？]?", text)
    sentences = [s.strip() for s in sentences if s.strip()]
    if not sentences:
        raise ValueError("Narration text is empty")
    if any(len(s) > 180 for s in sentences):
        raise ValueError("Split long narration into sentences of at most 180 characters")
    return sentences


def checked_audio(samples):
    import numpy as np

    samples = np.asarray(samples, dtype=np.float32)
    if samples.ndim != 1 or samples.size == 0 or not np.isfinite(samples).all():
        raise ValueError("Generated audio is empty, non-finite or not mono")
    peak = float(np.abs(samples).max())
    rms = float(np.sqrt(np.mean(samples.astype(np.float64) ** 2)))
    if rms < 1e-5:
        raise ValueError("Generated audio is silent")
    # Reduce amplitude only if needed; preserve the original float waveform too.
    gain = min(1., .95 / peak)
    pcm = np.rint(samples * gain * 32767).astype("<i2")
    return pcm, {"raw_peak": peak, "raw_rms": rms, "pcm_gain": gain}


def synthesize(args):
    import numpy as np
    import soundfile as sf
    import torch
    from qwen_tts import Qwen3TTSModel

    # All model and reference inputs are local: no remote inference or uploads.
    for path in (args.model, args.reference, args.reference_text, args.text):
        if not path.exists():
            raise FileNotFoundError(path)
    sentences = split_sentences(args.text.read_text(encoding="utf-8"))
    ref_text = args.reference_text.read_text(encoding="utf-8").strip()
    if not ref_text:
        raise ValueError("Reference transcript is empty")
    reference, ref_rate = sf.read(args.reference, dtype="float32")
    if reference.ndim == 2:
        reference = reference.mean(axis=1)
    checked_audio(reference)
    if not 2 <= len(reference) / ref_rate <= 30:
        raise ValueError("Use a clean reference clip between 2 and 30 seconds")
    args.output.mkdir(parents=True, exist_ok=False)
    model_files = {str(p.relative_to(args.model)): digest(p)
                   for p in sorted(args.model.rglob("*")) if p.is_file()}
    torch.set_num_threads(args.threads)
    torch.manual_seed(args.seed)
    started = time.perf_counter()
    print("Loading local Qwen3-TTS on CPU", flush=True)
    model = Qwen3TTSModel.from_pretrained(
        str(args.model.resolve()), device_map="cpu", dtype=torch.float32,
        attn_implementation="eager", local_files_only=True,
    )
    model_load_seconds = time.perf_counter() - started
    print("Extracting the official reference voice", flush=True)
    prompt_started = time.perf_counter()
    prompt = model.create_voice_clone_prompt(
        ref_audio=(reference, ref_rate), ref_text=ref_text, x_vector_only_mode=False,
    )
    prompt_seconds = time.perf_counter() - prompt_started
    records, pieces, cursor, sample_rate = [], [], 0, None
    for number, sentence in enumerate(sentences, 1):
        start = time.perf_counter()
        print(f"SENTENCE {number}/{len(sentences)}: {sentence}", flush=True)
        wavs, rate = model.generate_voice_clone(
            text=sentence, language="Chinese", voice_clone_prompt=prompt,
            max_new_tokens=args.max_tokens, do_sample=True, top_k=50, top_p=1.,
            temperature=.9, repetition_penalty=1.05,
            subtalker_dosample=True, subtalker_top_k=50,
            subtalker_top_p=1., subtalker_temperature=.9,
        )
        if len(wavs) != 1 or (sample_rate is not None and rate != sample_rate):
            raise ValueError("Unexpected voice output count or sample rate")
        sample_rate = rate
        pcm, metrics = checked_audio(wavs[0])
        duration = len(pcm) / rate
        if duration >= args.max_tokens / 12 - .25:
            raise ValueError("Generation may have reached its token limit; increase max-tokens")
        raw_path = args.output / f"sentence-{number:02d}-raw.wav"
        sf.write(raw_path, wavs[0], rate, subtype="FLOAT")
        record = {"id": number, "text": sentence, "start_sample": cursor,
                  "end_sample": cursor + len(pcm), "start": cursor / rate,
                  "end": (cursor + len(pcm)) / rate, "duration": duration,
                  "inference_seconds": time.perf_counter() - start,
                  "raw_file": raw_path.name, "raw_sha256": digest(raw_path), **metrics}
        records.append(record)
        pieces.append(pcm)
        cursor += len(pcm)
        if number < len(sentences):
            pause = round(args.pause * rate)
            pieces.append(np.zeros(pause, dtype="<i2"))
            cursor += pause
        (args.output / "progress.json").write_text(
            json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"DONE {duration:.2f}s audio in {record['inference_seconds']:.1f}s", flush=True)
    target = args.output / "audition-voice.wav"
    with wave.open(str(target), "wb") as stream:
        stream.setparams((1, 2, sample_rate, 0, "NONE", "not compressed"))
        for pcm in pieces:
            stream.writeframes(pcm.tobytes())
    report = {"engine": "qwen-tts", "engine_version": version("qwen-tts"),
              "torch_version": torch.__version__, "device": "cpu", "dtype": "float32",
              "model": str(args.model.resolve()), "model_revision": args.model_revision,
              "model_files": model_files, "renderer_sha256": digest(Path(__file__)),
              "reference": str(args.reference.resolve()), "reference_sha256": digest(args.reference),
              "reference_text": ref_text, "text_sha256": digest(args.text),
              "seed": args.seed, "max_tokens": args.max_tokens, "threads": args.threads,
              "sample_rate": sample_rate, "samples": cursor, "duration": cursor / sample_rate,
              "model_load_seconds": model_load_seconds, "prompt_seconds": prompt_seconds,
              "elapsed_seconds": time.perf_counter() - started,
              "audio_file": target.name, "audio_sha256": digest(target), "sentences": records,
              "timing_method": "measured individual sentence waveforms; not word alignment",
              "subjective_listening": "pending", "transcript_verification": "pending",
              "status": "audition_only_not_production_narration"}
    (args.output / "manifest.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"AUDITION {target}: {report['duration']:.2f}s", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--model-revision", required=True)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--reference-text", type=Path, required=True)
    parser.add_argument("--text", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--seed", type=int, default=20261201)
    parser.add_argument("--max-tokens", type=int, default=384)
    parser.add_argument("--pause", type=float, default=.3)
    args = parser.parse_args()
    if args.threads < 1 or args.max_tokens < 32 or not 0 <= args.pause <= 2:
        parser.error("Invalid threads, token limit or sentence pause")
    synthesize(args)


if __name__ == "__main__":
    main()
