import json
import os
from typing import List
from pydantic import BaseModel
from google import genai
from google.genai import types

class VideoPackage(BaseModel):
    title: str
    hook: str
    script: str
    description: str
    tags: List[str]
    keywords: List[str]

def generate_video_package(topic: str) -> VideoPackage:
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

    prompt = (
        f"Create an original, copyright-safe, engaging YouTube video package "
        f"about the following topic: '{topic}'. "
        f"Include a strong 10-second hook, a concise narrated script suitable "
        f"for 3D animated visuals, an SEO-optimized title, description, tags, "
        f"and keywords. At the end of the script, explicitly include an engaging call-to-action asking viewers to subscribe to the channel, like the video, and share it with others."
    )

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=VideoPackage,
        ),
    )
    return VideoPackage.model_validate_json(response.text)

if __name__ == "__main__":
    sample_topic = "Top AI Breakthroughs Shaping 2027"
    package = generate_video_package(sample_topic)
    with open("video_package.json", "w", encoding="utf-8") as f:
        f.write(package.model_dump_json(indent=2))
    print(f"Generated video package: {package.title}")
---Quick Copy: Trend Monitoring
import json
import os
from datetime import datetime, timezone
from googleapiclient.discovery import build

YOUTUBE_API_KEY = os.environ["YOUTUBE_API_KEY"]

def get_youtube_client():
    return build("youtube", "v3", developerKey=YOUTUBE_API_KEY)

def fetch_trending_videos(region_code: str = "IN", max_results: int = 10):
    youtube = get_youtube_client()
    response = youtube.videos().list(
        part="snippet,statistics",
        chart="mostPopular",
        regionCode=region_code,
        maxResults=max_results,
    ).execute()

    trends = []
    for item in response.get("items", []):
        trends.append({
            "video_id": item["id"],
            "title": item["snippet"]["title"],
            "channel": item["snippet"]["channelTitle"],
            "views": int(item.get("statistics", {}).get("viewCount", 0)),
            "published_at": item["snippet"]["publishedAt"],
        })
    return trends

def search_new_trailers(query: str = "official trailer 2027", max_results: int = 5):
    youtube = get_youtube_client()
    response = youtube.search().list(
        part="snippet",
        q=query,
        type="video",
        order="date",
        maxResults=max_results,
    ).execute()

    trailers = []
    for item in response.get("items", []):
        trailers.append({
            "video_id": item["id"]["videoId"],
            "title": item["snippet"]["title"],
            "channel": item["snippet"]["channelTitle"],
            "published_at": item["snippet"]["publishedAt"],
        })
    return trailers

if __name__ == "__main__":
    output = {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "trending": fetch_trending_videos(region_code="IN", max_results=10),
        "trailers": search_new_trailers(query="official trailer 2027", max_results=5),
    }
    with open("trends.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    print(f"Saved {len(output['trending'])} trends and {len(output['trailers'])} trailers to trends.json")
    
