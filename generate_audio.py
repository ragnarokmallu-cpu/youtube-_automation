#!/usr/bin/env python3
"""Generate localized, emotion-aware MP3 voiceovers using Gemini + Edge-TTS.

Features:
- Uses alternating male/female voices for conversational scripts, and a male voice
  for single-narrator scripts.
- Detects explicit emotion tags ([happy], [sad], [excited], [angry], [calm], [serious],
  [neutral]) or keyword cues and applies Edge-TTS rate/pitch prosody adjustments.
"""

import argparse
import asyncio
import json
import os
import re
import sys
import edge_tts
from google import genai

DEFAULT_MODEL = "gemini-3.5-flash-lite"

TARGET_LANGUAGES = {
    "en": "English",
    "ml": "Malayalam",
    "hi": "Hindi",
    "ta": "Tamil",
    "es": "Spanish",
}

VOICE_MAP = {
    "en": {"male": "en-IN-PrabhatNeural", "female": "en-IN-NeerjaNeural"},
    "ml": {"male": "ml-IN-MidhunNeural", "female": "ml-IN-SobhanaNeural"},
    "hi": {"male": "hi-IN-MadhurNeural", "female": "hi-IN-SwaraNeural"},
    "ta": {"male": "ta-IN-ValluvarNeural", "female": "ta-IN-PallaviNeural"},
    "es": {"male": "es-ES-AlvaroNeural", "female": "es-ES-ElviraNeural"},
}

EMOTION_PROSODY = {
    "happy": {"rate": "+8%", "pitch": "+5Hz"},
    "excited": {"rate": "+12%", "pitch": "+8Hz"},
    "sad": {"rate": "-12%", "pitch": "-6Hz"},
    "angry": {"rate": "+6%", "pitch": "-4Hz"},
    "calm": {"rate": "-6%", "pitch": "-2Hz"},
    "serious": {"rate": "-5%", "pitch": "-3Hz"},
    "neutral": {"rate": "+0%", "pitch": "+0Hz"},
}

# Supports ASCII and Indic/Unicode speaker labels (e.g. "Host:", "Guest:", "ഹോസ്റ്റ്:")
SPEAKER_LINE_RE = re.compile(r"^\s*([^\s:,\.\?!;/]{1,20}(?:\s[^\s:,\.\?!;/]{1,12})?):\s+(.+)$")
EMOTION_TAG_RE = re.compile(
    r"[\[\(](happy|excited|sad|angry|calm|serious|neutral)[\]\)]\s*",
    re.IGNORECASE,
)


def detect_emotion(line: str):
    """Extract an explicit emotion tag (and strip it) or infer tone from keywords."""
    tag_match = EMOTION_TAG_RE.search(line)
    if tag_match:
        emotion = tag_match.group(1).lower()
        clean_line = EMOTION_TAG_RE.sub("", line).strip()
        return emotion, clean_line

    lower = line.lower()
    if any(w in lower for w in ("sad", "tragic", "unfortunately", "heartbreaking", "loss", "sorry")):
        return "sad", line
    if any(w in lower for w in ("excited", "unbelievable", "breakthrough", "insane", "amazing")):
        return "excited", line
    if any(w in lower for w in ("happy", "great", "wonderful", "glad", "awesome", "welcome")):
        return "happy", line
    if any(w in lower for w in ("warning", "danger", "angry", "furious", "critical")):
        return "angry", line
    if any(w in lower for w in ("calm", "relax", "peaceful", "slowly")):
        return "calm", line
    return "neutral", line


def _has_spoken_text(line: str) -> bool:
    """Return True if the line contains at least one letter or digit."""
    return any(ch.isalnum() for ch in line)


def parse_script_turns(script: str):
    """Detect conversational scripts and return (is_conversational, list_of_lines)."""
    lines = [ln.strip() for ln in script.splitlines() if ln.strip()]
    speakers = set()
    dialogue_lines = []

    for line in lines:
        match = SPEAKER_LINE_RE.match(line)
        if match:
            label = match.group(1).strip().lower()
            content = match.group(2).strip()
            if label and not label.isdigit() and content:
                speakers.add(label)
                dialogue_lines.append(content)

    if len(speakers) >= 2 and len(dialogue_lines) >= 2:
        return True, dialogue_lines

    return False, lines if lines else [script.strip()]


def translate_script(script: str, target_language_name: str, model: str = DEFAULT_MODEL) -> str:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY environment variable is required to translate non-English tracks."
        )

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=model,
        contents=(
            f"Translate the following YouTube script into natural, spoken "
            f"{target_language_name}. Preserve speaker labels like 'Host:' / 'Guest:' "
            f"and emotion tags like [happy], [sad], [excited] if present. "
            f"Return only the translated script:\n\n{script}"
        ),
    )
    if not response.text:
        raise RuntimeError(f"Gemini returned an empty translation for {target_language_name}.")
    return response.text.strip()


async def synthesize_track(text: str, lang_code: str, output_path: str):
    is_conversational, lines = parse_script_turns(text)
    voices = VOICE_MAP[lang_code]
    bytes_written = 0

    with open(output_path, "wb") as out_file:
        for idx, line in enumerate(lines):
            emotion, clean_line = detect_emotion(line)
            if not clean_line or not _has_spoken_text(clean_line):
                continue

            prosody = EMOTION_PROSODY.get(emotion, EMOTION_PROSODY["neutral"])
            voice = (
                voices["male"]
                if (not is_conversational or idx % 2 == 0)
                else voices["female"]
            )

            communicate = edge_tts.Communicate(
                text=clean_line,
                voice=voice,
                rate=prosody["rate"],
                pitch=prosody["pitch"],
            )
            try:
                async for chunk in communicate.stream():
                    if chunk["type"] == "audio":
                        out_file.write(chunk["data"])
                        bytes_written += len(chunk["data"])
            except Exception as exc:
                if exc.__class__.__name__ == "NoAudioReceived":
                    print(
                        f"Warning: skipping line with no TTS audio ({lang_code}): {clean_line!r}",
                        file=sys.stderr,
                    )
                    continue
                raise

    if bytes_written == 0:
        raise RuntimeError(f"No audio bytes generated for language '{lang_code}'.")

    mode = (
        "conversational (male/female alternating)"
        if is_conversational
        else "single narrator (male only)"
    )
    print(f"Created {lang_code} audio track [{mode}, emotion-aware]: {output_path} ({bytes_written} bytes)")


async def generate_multilang_audio(
    script: str,
    languages,
    output_dir: str = "audio_tracks",
    model: str = DEFAULT_MODEL,
):
    os.makedirs(output_dir, exist_ok=True)
    generated_files = {}

    for lang_code in languages:
        if lang_code not in TARGET_LANGUAGES:
            print(f"Skipping unsupported language code: {lang_code}", file=sys.stderr)
            continue
        lang_name = TARGET_LANGUAGES[lang_code]
        text = script if lang_code == "en" else translate_script(script, lang_name, model=model)
        output_path = os.path.join(output_dir, f"narration_{lang_code}.mp3")
        await synthesize_track(text, lang_code, output_path)
        generated_files[lang_code] = output_path

    return generated_files


def main():
    parser = argparse.ArgumentParser(description="Generate multilingual emotional audio tracks.")
    parser.add_argument("--package-file", default="video_package.json", help="Path to video_package.json")
    parser.add_argument(
        "--languages",
        default="en,ml",
        help="Comma-separated language codes (supported: en,ml,hi,ta,es)",
    )
    parser.add_argument("--output-dir", default="audio_tracks", help="Output directory for MP3 files")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"Gemini model (default: {DEFAULT_MODEL})")
    args = parser.parse_args()

    if os.path.exists(args.package_file):
        with open(args.package_file, "r", encoding="utf-8") as f:
            sample_script = json.load(f).get("script", "").strip()
    else:
        sample_script = ""

    if not sample_script:
        sample_script = (
            "Host: [excited] Welcome back! Today we are exploring the biggest AI trends of 2027.\n"
            "Guest: [calm] Let us break down what actually matters for creators."
        )
        print(f"Note: {args.package_file} not found or empty; using sample dialogue script.")

    languages = [code.strip().lower() for code in args.languages.split(",") if code.strip()]
    if not languages:
        print("Error: No valid language codes provided.", file=sys.stderr)
        sys.exit(1)

    asyncio.run(
        generate_multilang_audio(
            script=sample_script,
            languages=languages,
            output_dir=args.output_dir,
            model=args.model,
        )
    )


if __name__ == "__main__":
    main()
