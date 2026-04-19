#!/usr/bin/env python3
"""
Roman Urdu SRT Generator
Usage: python roman_urdu_srt.py <video_or_audio_file>
Requires: GROQ_API_KEY env variable or .env file
"""

import os
import sys
import subprocess
from pathlib import Path
from groq import Groq

# ── CONFIG ─────────────────────────────────────────────────────────────────────
WHISPER_MODEL = "whisper-large-v3-turbo"
LLM_MODEL     = "llama-3.3-70b-versatile"
AUDIO_TMP     = "/tmp/extracted_audio.mp3"
# ───────────────────────────────────────────────────────────────────────────────


def extract_audio(video_path: str) -> str:
    print(f"[1/3] Extracting audio from: {video_path}")
    result = subprocess.run(
        ["ffmpeg", "-y", "-i", video_path, "-vn", "-ar", "16000", "-ac", "1", "-f", "mp3", AUDIO_TMP],
        capture_output=True, text=True
    )
    if result.returncode != 0:
        print("ffmpeg error:", result.stderr)
        sys.exit(1)
    print(f"    Audio saved to {AUDIO_TMP}")
    return AUDIO_TMP


def transcribe(audio_path: str, client: Groq) -> list:
    print("[1/2] Transcribing with Groq Whisper...")
    with open(audio_path, "rb") as f:
        response = client.audio.transcriptions.create(
            file=(Path(audio_path).name, f),
            model=WHISPER_MODEL,
            response_format="verbose_json",
            timestamp_granularities=["segment"],
            language="ur",
        )

    # Normalize — Groq returns dicts, not objects
    segments = []
    for seg in response.segments:
        if isinstance(seg, dict):
            segments.append(seg)
        else:
            segments.append({"text": seg.text, "start": seg.start, "end": seg.end})

    print(f"    Got {len(segments)} segments")
    return segments


def to_roman_urdu_batch(segments: list, client: Groq) -> list[str]:
    print("[2/2] Converting to Roman Urdu via LLM...")

    numbered = "\n".join(
        f"{i+1}. {seg['text'].strip()}" for i, seg in enumerate(segments)
    )

    prompt = f"""You are a Roman Urdu transliterator. Convert the following Urdu/Hindi subtitle lines to natural Roman Urdu (as spoken/written casually in Pakistan).

Rules:
- Keep the same meaning, do NOT translate to English
- One output line per input line, same numbering
- No extra commentary, just the numbered lines

Input:
{numbered}"""

    response = client.chat.completions.create(
        model=LLM_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
    )

    raw = response.choices[0].message.content.strip()

    lines = {}
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        if ". " in line:
            num_str, _, text = line.partition(". ")
            try:
                lines[int(num_str)] = text.strip()
            except ValueError:
                pass

    return [lines.get(i + 1, seg['text'].strip()) for i, seg in enumerate(segments)]


def seconds_to_srt_time(seconds: float) -> str:
    hours   = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs    = int(seconds % 60)
    millis  = int(round((seconds - int(seconds)) * 1000))
    return f"{hours:02}:{minutes:02}:{secs:02},{millis:03}"


def build_srt(segments: list, roman_lines: list[str]) -> str:
    blocks = []
    for i, (seg, text) in enumerate(zip(segments, roman_lines)):
        start = seconds_to_srt_time(seg['start'])
        end   = seconds_to_srt_time(seg['end'])
        blocks.append(f"{i+1}\n{start} --> {end}\n{text}\n")
    return "\n".join(blocks)


def main():
    if len(sys.argv) < 2:
        print("Usage: python roman_urdu_srt.py <video_or_audio_file>")
        sys.exit(1)

    input_path = sys.argv[1]
    if not os.path.exists(input_path):
        print(f"File not found: {input_path}")
        sys.exit(1)

    # Load API key
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        env_file = Path(".env")
        if env_file.exists():
            for line in env_file.read_text().splitlines():
                if line.startswith("GROQ_API_KEY="):
                    api_key = line.split("=", 1)[1].strip().strip('"')
        if not api_key:
            print("Error: GROQ_API_KEY not found. Set it as env variable or in .env file.")
            sys.exit(1)

    client = Groq(api_key=api_key)

    # Audio or video?
    audio_extensions = {".mp3", ".wav", ".m4a", ".flac", ".ogg", ".aac"}
    ext = Path(input_path).suffix.lower()
    audio_path = input_path if ext in audio_extensions else extract_audio(input_path)

    segments = transcribe(audio_path, client)
    if not segments:
        print("No speech detected.")
        sys.exit(1)

    roman_lines = to_roman_urdu_batch(segments, client)

    srt_content = build_srt(segments, roman_lines)
    output_path = Path(input_path).stem + "_roman_urdu.srt"
    Path(output_path).write_text(srt_content, encoding="utf-8")

    print(f"\n✅ Done! SRT saved to: {output_path}")
    print(f"   Total subtitles: {len(segments)}")


if __name__ == "__main__":
    main()