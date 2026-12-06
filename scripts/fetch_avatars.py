#!/usr/bin/env python3
"""
Fetch authentic, NON-AI-generated anime-lover and hacker-styled avatars:
  1. Anime avatars: Official anime/manga character portraits via AniList GraphQL API
     (s4.anilist.co/file/anilistcdn/character/large/...).
  2. Hacker avatars: Real non-AI hacker, terminal, anonymous, cyberpunk, glitch, and
     retro-tech images via Wikimedia Commons API.

Saves local .jpg/.png files into:
  telegram_cli/data/avatars/anime/
  telegram_cli/data/avatars/hacker/
And writes a curated manifest at:
  telegram_cli/data/avatars_manifest.json
"""

import json
import re
import socket
import time
from pathlib import Path
from typing import Dict, List, Set

import requests
import urllib3.util.connection as urllib3_cn

# Force IPv4 so unreachable IPv6 routes don't stall connections
urllib3_cn.allowed_gai_family = lambda: socket.AF_INET

ROOT_DIR = Path(__file__).resolve().parent.parent
AVATARS_DIR = ROOT_DIR / "telegram_cli" / "data" / "avatars"
ANIME_DIR = AVATARS_DIR / "anime"
HACKER_DIR = AVATARS_DIR / "hacker"
MANIFEST_PATH = ROOT_DIR / "telegram_cli" / "data" / "avatars_manifest.json"

HEADERS = {
    "User-Agent": "TelegramSessionSuite/0.1 (non-AI avatar curator; +https://github.com)",
}

ANILIST_TOP_QUERY = """
query ($page: Int, $perPage: Int) {
  Page(page: $page, perPage: $perPage) {
    characters(sort: FAVOURITES_DESC) {
      id
      name { full }
      image { large }
    }
  }
}
"""

ANILIST_SEARCH_QUERY = """
query ($search: String) {
  Page(page: 1, perPage: 5) {
    characters(search: $search, sort: FAVOURITES_DESC) {
      id
      name { full }
      image { large }
    }
  }
}
"""


def safe_slug(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", text).strip("_").lower()
    return slug[:40] or "avatar"


def download_file(session: requests.Session, url: str, dest: Path) -> bool:
    try:
        resp = session.get(url, timeout=15)
        if resp.status_code != 200:
            return False
        content = resp.content
        if not (content.startswith(b"\xff\xd8\xff") or content.startswith(b"\x89PNG\r\n\x1a\n")):
            return False
        if len(content) < 4096:
            return False
        dest.write_bytes(content)
        return True
    except Exception:
        return False


def fetch_anilist_anime_avatars(session: requests.Session, target_local: int = 80) -> List[Dict[str, str]]:
    """Fetch official non-AI anime character portraits via AniList GraphQL API."""
    ANIME_DIR.mkdir(parents=True, exist_ok=True)
    records: List[Dict[str, str]] = []
    seen_urls: Set[str] = set()
    downloaded = 0

    def process_items(items: List[Dict]) -> None:
        nonlocal downloaded
        for item in items:
            img_url = (item.get("image") or {}).get("large") or ""
            if not img_url or img_url in seen_urls or "default.jpg" in img_url:
                continue
            seen_urls.add(img_url)
            name = (item.get("name") or {}).get("full") or f"char_{item.get('id', len(records))}"
            cid = item.get("id", len(records))
            ext = "png" if img_url.lower().endswith(".png") else "jpg"

            local_rel = ""
            if downloaded < target_local:
                fname = f"{cid}_{safe_slug(name)}.{ext}"
                dest = ANIME_DIR / fname
                if dest.exists() or download_file(session, img_url, dest):
                    local_rel = f"avatars/anime/{fname}"
                    downloaded += 1

            records.append({
                "style": "anime",
                "title": name,
                "source": "AniList (official anime/manga character art)",
                "url": img_url,
                "local_path": local_rel,
            })

    # 1. Iconic cyber/dark anime characters first
    cyber_favorites = [
        "Lain Iwakura", "Motoko Kusanagi", "Spike Spiegel", "Lelouch Lamperouge",
        "Killua Zoldyck", "Ken Kaneki", "Gojo Satoru", "Makima", "Kurisu Makise",
        "Shinya Kogami", "Shougo Makishima", "Rei Ayanami", "Guts", "Alucard",
        "Levi Ackerman", "Itachi Uchiha", "Roronoa Zoro", "Kiyotaka Ayanokoji",
    ]
    for hero in cyber_favorites:
        try:
            resp = session.post(
                "https://graphql.anilist.co",
                json={"query": ANILIST_SEARCH_QUERY, "variables": {"search": hero}},
                timeout=15,
            )
            if resp.status_code == 200:
                items = ((resp.json().get("data") or {}).get("Page") or {}).get("characters") or []
                process_items(items[:1])
        except Exception as e:
            print(f"AniList search warning ({hero}): {e}")
        time.sleep(0.25)

    # 2. Top popular characters pages
    for page in range(1, 5):
        try:
            resp = session.post(
                "https://graphql.anilist.co",
                json={"query": ANILIST_TOP_QUERY, "variables": {"page": page, "perPage": 25}},
                timeout=15,
            )
            if resp.status_code == 429:
                time.sleep(3.0)
                continue
            if resp.status_code == 200:
                items = ((resp.json().get("data") or {}).get("Page") or {}).get("characters") or []
                process_items(items)
        except Exception as e:
            print(f"AniList page warning ({page}): {e}")
        time.sleep(0.35)

    return records


def fetch_wikimedia_hacker_avatars(session: requests.Session, target_local: int = 60) -> List[Dict[str, str]]:
    """Fetch real non-AI hacker/cyberpunk/terminal/retro-tech images from Wikimedia Commons."""
    HACKER_DIR.mkdir(parents=True, exist_ok=True)
    records: List[Dict[str, str]] = []
    seen_titles: Set[str] = set()

    search_terms = [
        "neofetch linux terminal",
        "htop linux terminal",
        "Kali Linux desktop",
        "Arch Linux desktop",
        "Matrix digital rain code",
        "Shinjuku neon night",
        "Akihabara night neon",
        "hacker glider emblem",
        "Guy Fawkes mask dark",
        "dark silhouette hoodie",
        "retro pixel art sci-fi",
        "oscilloscope green crt",
    ]

    ai_blocklist = (
        "ai-generated", "ai generated", "sd1.5", "sdxl", "stable diffusion",
        "midjourney", "dall-e", "dalle", "flux", "1910", "protest", "festival",
        "montreal", "minneapolis", "argentina", "karlovac", "peterborough",
        "samuel adams", "mdt ", "anode cap", "chromium",
    )

    downloaded = len(list(HACKER_DIR.glob("*")))
    existing_names = {p.name for p in HACKER_DIR.glob("*")}
    for term in search_terms:
        if downloaded >= target_local:
            break
        params = {
            "action": "query",
            "generator": "search",
            "gsrnamespace": 6,
            "gsrsearch": term,
            "gsrlimit": 12,
            "prop": "imageinfo",
            "iiprop": "url|mime|size",
            "iiurlwidth": 640,
            "format": "json",
        }
        try:
            resp = session.get("https://commons.wikimedia.org/w/api.php", params=params, timeout=15)
            if resp.status_code != 200:
                continue
            pages = (resp.json().get("query") or {}).get("pages") or {}
            for page in pages.values():
                if downloaded >= target_local:
                    break
                title = page.get("title") or ""
                if title in seen_titles:
                    continue
                seen_titles.add(title)
                if any(bad in title.lower() for bad in ai_blocklist):
                    continue
                infos = page.get("imageinfo") or []
                if not infos:
                    continue
                info = infos[0]
                mime = info.get("mime", "")
                if mime not in ("image/jpeg", "image/png"):
                    continue
                width = info.get("width") or 0
                height = info.get("height") or 0
                if width < 200 or height < 200:
                    continue
                img_url = info.get("thumburl") or info.get("url") or ""
                if not img_url:
                    continue

                ext = "png" if mime == "image/png" or img_url.lower().endswith(".png") else "jpg"
                clean_name = title.replace("File:", "").rsplit(".", 1)[0]
                slug = safe_slug(clean_name)
                if any(slug in ex for ex in existing_names):
                    continue
                fname = f"wiki_{downloaded + 1:03d}_{slug}.{ext}"
                dest = HACKER_DIR / fname
                if dest.exists() or download_file(session, img_url, dest):
                    downloaded += 1
                    existing_names.add(fname)
                    records.append({
                        "style": "hacker",
                        "title": clean_name,
                        "source": "Wikimedia Commons",
                        "url": img_url,
                        "local_path": f"avatars/hacker/{fname}",
                    })
                    time.sleep(0.15)
        except Exception as e:
            print(f"Wikimedia warning ({term}): {e}")
        time.sleep(0.25)

    return records


def main() -> None:
    session = requests.Session()
    session.headers.update(HEADERS)

    print("Fetching official non-AI anime avatars via AniList GraphQL API...")
    anime_records = fetch_anilist_anime_avatars(session, target_local=80)
    print(f"Collected {len(anime_records)} anime avatar records ({sum(1 for r in anime_records if r['local_path'])} local files).")

    print("Fetching real non-AI hacker/cyberpunk avatars via Wikimedia Commons...")
    hacker_records = fetch_wikimedia_hacker_avatars(session, target_local=60)
    print(f"Collected {len(hacker_records)} hacker avatar records ({sum(1 for r in hacker_records if r['local_path'])} local files).")

    manifest = {
        "anime": anime_records,
        "hacker": hacker_records,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote avatar manifest -> {MANIFEST_PATH}")


if __name__ == "__main__":
    main()
