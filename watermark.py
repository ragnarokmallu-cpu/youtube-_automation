#!/usr/bin/env python3
"""Apply a semi-transparent channel logo watermark to a video using FFmpeg."""

import argparse
import os
import shutil
import subprocess
import sys


def apply_watermark(
    input_video: str,
    logo_image: str,
    output_video: str,
    padding_px: int = 20,
    opacity: float = 0.85,
    logo_width: int = 150,
) -> str:
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg is not installed or not found on PATH.")

    filter_complex = (
        f"[1:v]scale={logo_width}:-1,format=rgba,colorchannelmixer=aa={opacity}[logo];"
        f"[0:v][logo]overlay=W-w-{padding_px}:H-h-{padding_px}"
    )

    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        input_video,
        "-i",
        logo_image,
        "-filter_complex",
        filter_complex,
        "-codec:a",
        "copy",
        output_video,
    ]

    print(f"Running FFmpeg watermarking on {input_video}...")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg watermarking failed:\n{result.stderr}")

    print(f"Successfully created watermarked video: {output_video}")
    return output_video


def main():
    parser = argparse.ArgumentParser(description="Apply channel watermark to a master .mp4 video.")
    parser.add_argument("--input", default="raw_video.mp4", help="Path to input master .mp4 video")
    parser.add_argument("--logo", default="channel_logo.png", help="Path to channel logo (.png)")
    parser.add_argument("--output", default="final_watermarked.mp4", help="Path to output video")
    parser.add_argument("--padding", type=int, default=20, help="Corner padding in pixels")
    parser.add_argument("--opacity", type=float, default=0.85, help="Watermark opacity (0.0 - 1.0)")
    parser.add_argument("--logo-width", type=int, default=150, help="Scaled logo width in pixels")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit with error instead of skipping if input video or logo is missing",
    )
    args = parser.parse_args()

    missing = []
    if not os.path.exists(args.input):
        missing.append(f"input video '{args.input}'")
    if not os.path.exists(args.logo):
        missing.append(f"logo image '{args.logo}'")

    if missing:
        msg = f"Skipping watermark step: missing {', '.join(missing)}."
        if args.strict:
            print(f"Error: {msg}", file=sys.stderr)
            sys.exit(1)
        print(msg)
        return

    apply_watermark(
        input_video=args.input,
        logo_image=args.logo,
        output_video=args.output,
        padding_px=args.padding,
        opacity=args.opacity,
        logo_width=args.logo_width,
    )


if __name__ == "__main__":
    main()
