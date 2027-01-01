import argparse import os import subprocess import sys from pathlib import Path
def apply_watermark(input_video: str, logo_image: str, output_video: str) -> str: if not os.path.exists(input_video): raise FileNotFoundError(f"Input video not found: {input_video}") if not os.path.exists(logo_image): raise FileNotFoundError(f"Logo image not found: {logo_image}")
cmd = [ "ffmpeg", "-i", input_video, "-i", logo_image, "-filter_complex", "[1:v]scale=150:-1,format=rgba,colorchannelmixer=aa=0.8[logo];[0:v][logo]overlay=W-w-20:H-h-20", "-c:a", "copy", "-y", output_video ]
print(f"Running FFmpeg watermarking on {input_video}...") result = subprocess.run(cmd, capture_output=True, text=True) if result.returncode != 0: raise RuntimeError(f"FFmpeg watermarking failed: {result.stderr}")
print(f"Successfully created watermarked video: {output_video}") return output_video
def main(): parser = argparse.ArgumentParser(description="Apply channel watermark to YouTube Shorts master video.") parser.add_argument("--input", required=True, help="Path to input master .mp4 video") parser.add_argument("--logo", required=True, help="Path to channel logo image (.png)") parser.add_argument("--output", default="watermarked_output.mp4", help="Path to output watermarked video") args = parser.parse_args()
apply_watermark(args.input, args.logo, args.output)
if name == "main": main()
