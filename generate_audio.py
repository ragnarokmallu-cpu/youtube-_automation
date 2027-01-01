import asyncio
import os
import sys
from pathlib import Path
import edge_tts

async def generate_voiceover(text: str, output_path: str, voice: str = "en-US-AriaNeural"):
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_path)

if __name__ == "__main__":
    print("Audio generator ready") — Uses edge-tts (pip install edge-tts google-genai). Automatically:
Alternates male and female voices for conversational scripts, and uses only a male voice for single-narrator scripts.
Detects emotional cues (e.g. \[happy\], \[sad\], \[excited\], \[angry\], \[calm\], \[serious\] or context keywords) and adjusts rate and pitch prosody in Edge-TTS.
import asyncio
import json
import os
import re
import edge_tts
from google import genai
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
SPEAKER_LINE_RE = re.compile(r"^\\s\(\[A-Za-z\]\[A-Za-z0-9 _\]{0,20}):\\s\(.+)$")
EMOTION_TAG_RE = re.compile(r"\[\\\[\\(\](happy|excited|sad|angry|calm|serious|neutral)\[\\\]\\)\]\\s\*", re.IGNORECASE)
def detect_emotion(line: str):
"""Extracts an explicit emotion tag (and strips it) or infers tone from keywords."""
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
def parse_script_turns(script: str):
"""Detects conversational scripts and returns (is_conversational, list_of_lines)."""
lines = \[ln.strip() for ln in script.splitlines() if ln.strip()\]
speakers = set()
dialogue_lines = \[\]
for line in lines:
match = SPEAKER_LINE_RE.match(line)
if match:
speakers.add(match.group(1).strip().lower())
dialogue_lines.append(match.group(2).strip())
if len(speakers) >= 2 and len(dialogue_lines) >= 2:
return True, dialogue_lines
return False, lines if lines else \[script.strip()\]
def translate_script(script: str, target_language_name: str) -> str:
client = genai.Client(api_key=os.environ\["GEMINI_API_KEY"\])
response = client.models.generate_content(
model="gemini-2.5-flash",
contents=(
f"Translate the following YouTube script into natural, spoken "
f"{target_language_name}. Preserve speaker labels like 'Host:' / 'Guest:' "
f"and emotion tags like \[happy\], \[sad\], \[excited\] if present. "
f"Return only the translated script:\\n\\n{script}"
),
)
return response.text.strip()
async def synthesize_track(text: str, lang_code: str, output_path: str):
is_conversational, lines = parse_script_turns(text)
voices = VOICE_MAP\[lang_cod
