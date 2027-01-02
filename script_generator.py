#!/usr/bin/env python3
"""Generate an original YouTube script and SEO metadata package using Gemini."""

import argparse
import json
import os
import sys
from typing import List
from pydantic import BaseModel
from google import genai
from google.genai import types

DEFAULT_MODEL = "gemini-3.5-flash-lite"
DEFAULT_TOPIC = "Top AI Breakthroughs Shaping 2027"


class VideoPackage(BaseModel):
    topic: str
    title: str
    hook: str
    script: str
    description: str
    tags: List[str]
    keywords: List[str]


def pick_topic_from_trends(trends_file: str) -> str:
    if not os.path.exists(trends_file):
        return DEFAULT_TOPIC

    with open(trends_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    trending = data.get("trending", [])
    if trending:
        # Pick the highest-viewed trending item with a non-empty title
        ranked = sorted(
            [item for item in trending if item.get("title")],
            key=lambda x: x.get("views", 0),
            reverse=True,
        )
        if ranked:
            return ranked[0]["title"]

    trailers = data.get("trailers", [])
    for item in trailers:
        if item.get("title"):
            return item["title"]

    return DEFAULT_TOPIC


def generate_video_package(topic: str, model: str = DEFAULT_MODEL) -> VideoPackage:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("Error: GEMINI_API_KEY environment variable is not set.", file=sys.stderr)
        sys.exit(1)

    client = genai.Client(api_key=api_key)
    prompt = (
        f"Create an original, copyright-safe, engaging YouTube video package "
        f"inspired by the following topic: '{topic}'. "
        f"Do not copy copyrighted lyrics, quotes, or scripts. "
        f"Include a strong 10-second hook, a concise narrated script suitable "
        f"for 3D animated visuals, an SEO-optimized title, description, tags, "
        f"and keywords. Use optional emotion tags like [excited], [happy], [calm], "
        f"[serious], or [sad] at the start of lines where helpful. "
        f"If written as dialogue, use English speaker prefixes like 'Host:' and 'Guest:'. "
        f"At the end of the script, explicitly include a call-to-action asking viewers "
        f"to like, share, and subscribe."
    )

    response = client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=VideoPackage,
        ),
    )
    if not response.text:
        raise RuntimeError("Gemini returned an empty response.")

    return VideoPackage.model_validate_json(response.text)


def main():
    parser = argparse.ArgumentParser(description="Generate YouTube script and SEO metadata with Gemini.")
    parser.add_argument("--topic", default="", help="Explicit topic override")
    parser.add_argument("--trends-file", default="trends.json", help="Path to trends.json")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"Gemini model (default: {DEFAULT_MODEL})")
    parser.add_argument("--output", default="video_package.json", help="Output JSON file path")
    args = parser.parse_args()

    topic = args.topic.strip() or pick_topic_from_trends(args.trends_file)
    print(f"Generating video package for topic: {topic}")

    package = generate_video_package(topic, model=args.model)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(package.model_dump_json(indent=2))

    print(f"Saved video package '{package.title}' to {args.output}")


if __name__ == "__main__":
    main()
