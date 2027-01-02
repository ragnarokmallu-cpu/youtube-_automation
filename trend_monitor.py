#!/usr/bin/env python3
"""Fetch trending YouTube videos and recent trailers using YouTube Data API v3."""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from googleapiclient.discovery import build


def get_youtube_client(api_key: str):
    return build("youtube", "v3", developerKey=api_key)


def fetch_trending_videos(youtube, region_code: str = "IN", max_results: int = 10):
    response = (
        youtube.videos()
        .list(
            part="snippet,statistics",
            chart="mostPopular",
            regionCode=region_code,
            maxResults=max_results,
        )
        .execute()
    )

    trends = []
    for item in response.get("items", []):
        snippet = item.get("snippet", {})
        stats = item.get("statistics", {})
        trends.append(
            {
                "video_id": item["id"],
                "title": snippet.get("title", ""),
                "channel": snippet.get("channelTitle", ""),
                "views": int(stats.get("viewCount", 0)),
                "published_at": snippet.get("publishedAt", ""),
            }
        )
    return trends


def search_new_trailers(youtube, query: str = "official trailer 2027", max_results: int = 5):
    response = (
        youtube.search()
        .list(
            part="snippet",
            q=query,
            type="video",
            order="date",
            maxResults=max_results,
        )
        .execute()
    )

    trailers = []
    for item in response.get("items", []):
        video_id = item.get("id", {}).get("videoId")
        if not video_id:
            continue
        snippet = item.get("snippet", {})
        trailers.append(
            {
                "video_id": video_id,
                "title": snippet.get("title", ""),
                "channel": snippet.get("channelTitle", ""),
                "published_at": snippet.get("publishedAt", ""),
            }
        )
    return trailers


def main():
    parser = argparse.ArgumentParser(description="Monitor YouTube trends and recent trailers.")
    parser.add_argument("--region", default="IN", help="ISO region code (default: IN)")
    parser.add_argument("--max-trends", type=int, default=10, help="Number of trending videos to fetch")
    parser.add_argument("--query", default="official trailer 2027", help="Search query for trailers")
    parser.add_argument("--max-trailers", type=int, default=5, help="Number of trailers to fetch")
    parser.add_argument("--output", default="trends.json", help="Output JSON file path")
    args = parser.parse_args()

    api_key = os.environ.get("YOUTUBE_API_KEY", "").strip()
    if not api_key:
        print("Error: YOUTUBE_API_KEY environment variable is not set.", file=sys.stderr)
        sys.exit(1)

    youtube = get_youtube_client(api_key)
    output = {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "region": args.region,
        "trending": fetch_trending_videos(youtube, region_code=args.region, max_results=args.max_trends),
        "trailers": search_new_trailers(youtube, query=args.query, max_results=args.max_trailers),
    }

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print(
        f"Saved {len(output['trending'])} trends and {len(output['trailers'])} trailers to {args.output}"
    )


if __name__ == "__main__":
    main()
