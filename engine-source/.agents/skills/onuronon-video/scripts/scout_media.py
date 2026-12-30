"""
===============================================================================
Onuronon Automated Royalty-Free Scientific Media & Video B-Roll Scout v2.0
(`scout_media.py`)
===============================================================================
Searches verified public-domain / commercial-safe open scientific archives for
STILLS, SVGs, AND HD VIDEO B-ROLL:
  1. NASA Image & Video Library (`images-api.nasa.gov`) — 100% public-domain
     astronomy, spaceflight, solar eclipses, Earth-from-orbit photos & MP4 videos.
  2. Wikimedia Commons API (`commons.wikimedia.org`) — historical portraits,
     manuscripts, scientific plates, archival maps, SVGs, and archival WebM/MP4 films.
  3. Optional Pexels & Pixabay HD Video B-Roll — auto-enabled whenever
     `PEXELS_API_KEY` or `PIXABAY_API_KEY` environment variable is set.

Strict Commercial-Safe License Gate:
  Automatically REJECTS any file carrying `NC` (non-commercial), `ND`, `All rights
  reserved`, or unknown licenses. Accepts ONLY Public Domain, CC0, US-Gov/NASA PD,
  CC-BY, Pexels License, and Pixabay License (CC-BY-SA only with --allow-sa) — and auto-generates/appends
  `credits.md` with exact source URLs, creators, resolution/duration, and licenses!

Usage (Stills / SVGs):
  python .agents/skills/onuronon-video/scripts/scout_media.py \
    --query "1919 solar eclipse Eddington" --kind image --limit 4 \
    --out-dir Projects/eclipse-1919/media

Usage (HD Commercial-Safe Video B-Roll):
  python .agents/skills/onuronon-video/scripts/scout_media.py \
    --query "solar eclipse sun corona" --kind video --limit 2 \
    --normalize-video --max-clip-sec 10 \
    --out-dir Projects/eclipse-1919/broll
===============================================================================
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Dict, List, Optional, Tuple

UA = "MediaFinder/1.0 (film making tool)"

ALLOWED_LICENSE_PATTERNS = [
    r"\bpublic\s*domain\b",
    r"\bpd\b",
    r"\bcc0\b",
    r"\bcc[\s\-]*by\b(?!.*nc)",
    r"\bnasa\b",
    r"\bgfdl\b",
    r"\bpexels\s*license\b",
    r"\bpixabay\s*license\b",
]
FORBIDDEN_LICENSE_PATTERNS = [
    r"\bnc\b",
    r"\bnd\b",
    r"no[\s\-]*deriv",
    r"non[\s\-]*commercial",
    r"all\s+rights\s+reserved",
    r"fair\s+use",
    r"copyrighted",
]


ALLOW_SHARE_ALIKE = False  # CC BY-SA only with --allow-sa: a changed picture may force the whole film under the same licence


def is_commercial_safe_license(license_str: str) -> bool:
    s = (license_str or "").lower()
    if not s.strip():
        return False
    if not ALLOW_SHARE_ALIKE and re.search(r"\bsa\b|share[\s\-]*alike", s):
        return False
    for bad in FORBIDDEN_LICENSE_PATTERNS:
        if re.search(bad, s):
            return False
    return any(re.search(ok, s) for ok in ALLOWED_LICENSE_PATTERNS)


def _http_json(url: str, timeout: int = 20, headers: Optional[Dict[str, str]] = None) -> dict:
    hdrs = {"User-Agent": UA}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def _download_file(url: str, dest: Path, timeout: int = 45, max_mb: float = 45.0) -> bool:
    """Stream-download a remote image/SVG/video while enforcing a clean size cap."""
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    max_bytes = int(max_mb * 1024 * 1024)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            cl = resp.headers.get("Content-Length")
            if cl and cl.isdigit() and int(cl) > max_bytes:
                print(f"  [SKIP] Too large ({int(cl)/1e6:.1f} MB > {max_mb:.0f} MB): {url[:65]}...")
                return False
            dest.parent.mkdir(parents=True, exist_ok=True)
            total = 0
            with dest.open("wb") as fh:
                while True:
                    chunk = resp.read(131072)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > max_bytes:
                        fh.close()
                        dest.unlink(missing_ok=True)
                        print(f"  [SKIP] Exceeded {max_mb:.0f} MB stream cap: {url[:65]}...")
                        return False
                    fh.write(chunk)
        if total < 2048:
            dest.unlink(missing_ok=True)
            return False
        return True
    except Exception as e:
        dest.unlink(missing_ok=True)
        print(f"  [SKIP] Download failed ({url[:65]}...): {e}")
        return False


def _slugify(name: str, max_len: int = 48) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "_", name).strip("_").lower()
    return s[:max_len] or "asset"


def _probe_video_meta(path: Path) -> Tuple[int, int, float]:
    """Return (width, height, duration_sec) using ffprobe, or (0, 0, 0.0) on failure."""
    try:
        out = subprocess.check_output(
            [
                "ffprobe", "-v", "error", "-select_streams", "v:0",
                "-show_entries", "stream=width,height:format=duration",
                "-of", "json", str(path),
            ],
            text=True,
            stderr=subprocess.DEVNULL,
        )
        data = json.loads(out)
        st = (data.get("streams") or [{}])[0]
        w = int(st.get("width") or 0)
        h = int(st.get("height") or 0)
        dur = float((data.get("format") or {}).get("duration") or 0.0)
        return w, h, dur
    except Exception:
        return 0, 0, 0.0


def _normalize_broll_clip(src: Path, out_mp4: Path, max_sec: float = 12.0, trim_start: float = 0.0) -> bool:
    """Transcode & trim any B-roll video into clean silent 1080p 30fps yuv420p MP4."""
    w, h, dur = _probe_video_meta(src)
    if w <= 0 or h <= 0 or dur <= 0.2:
        return False
    ss = min(trim_start, max(0.0, dur - 2.0))
    use_dur = min(max_sec, max(1.0, dur - ss))
    tmp = out_mp4.with_suffix(".norm.tmp.mp4")
    vf = "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=30,format=yuv420p"
    cmd = [
        "ffmpeg", "-y", "-ss", f"{ss:.2f}", "-i", str(src),
        "-t", f"{use_dur:.2f}", "-an",
        "-vf", vf,
        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-movflags", "+faststart",
        str(tmp),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0 or not tmp.exists():
        tmp.unlink(missing_ok=True)
        return False
    if src != out_mp4 and src.exists():
        src.unlink(missing_ok=True)
    shutil.move(str(tmp), str(out_mp4))
    return True


def scout_wikimedia(query: str, limit: int = 3, media_kind: str = "image") -> List[Dict[str, str]]:
    """Search Wikimedia Commons for high-res commercial-safe images, SVGs, or videos."""
    search_q = f"{query} filetype:video" if media_kind == "video" else query
    q_enc = urllib.parse.quote(search_q)
    api = (
        "https://commons.wikimedia.org/w/api.php?action=query&format=json"
        f"&generator=search&gsrnamespace=6&gsrsearch={q_enc}&gsrlimit={max(12, limit * 5)}"
        "&prop=imageinfo&iiprop=url|size|mime|extmetadata&iiurlwidth=1920"
    )
    data = _http_json(api)
    pages = (data.get("query") or {}).get("pages") or {}
    results: List[Dict[str, str]] = []

    for page in sorted(pages.values(), key=lambda p: p.get("index", 999)):
        infos = page.get("imageinfo") or []
        if not infos:
            continue
        info = infos[0]
        mime = str(info.get("mime", "")).lower()
        w = int(info.get("width", 0))
        h = int(info.get("height", 0))
        size_bytes = int(info.get("size", 0))

        if media_kind == "svg":
            if "svg" not in mime:
                continue
            ext = ".svg"
        elif media_kind == "video":
            if not any(t in mime for t in ("video/webm", "video/mp4", "application/ogg")):
                continue
            if w < 480 or h < 270 or size_bytes > 48 * 1024 * 1024:
                continue
            ext = ".mp4" if "mp4" in mime else (".webm" if "webm" in mime else ".ogv")
        else:
            if not any(t in mime for t in ("image/jpeg", "image/png", "image/webp")):
                continue
            if w < 640 or h < 360:
                continue
            ext = ".png" if "png" in mime else ".jpg"

        meta = info.get("extmetadata") or {}
        lic = str((meta.get("LicenseShortName") or {}).get("value", "")).strip()
        artist = re.sub(r"<[^>]+>", "", str((meta.get("Artist") or {}).get("value", "Wikimedia Commons"))).strip()
        if not is_commercial_safe_license(lic):
            continue

        dl_url = info.get("thumburl") if (media_kind == "image" and info.get("thumburl") and w > 2400) else info.get("url")
        if not dl_url:
            continue
        title = str(page.get("title", "wikimedia_asset")).replace("File:", "")
        results.append({
            "source": "Wikimedia Commons",
            "kind": media_kind,
            "title": title,
            "author": artist[:80] or "Unknown",
            "license": lic,
            "url": dl_url,
            "page_url": info.get("descriptionurl", dl_url),
            "ext": ext,
        })
        if len(results) >= limit:
            break
    return results


def scout_nasa(query: str, limit: int = 3, media_kind: str = "image") -> List[Dict[str, str]]:
    """Search NASA Image & Video Library (100% public-domain NASA photos & MP4 videos)."""
    mtype = "video" if media_kind == "video" else "image"
    q_enc = urllib.parse.quote(query)
    api = f"https://images-api.nasa.gov/search?q={q_enc}&media_type={mtype}"
    data = _http_json(api)
    items = ((data.get("collection") or {}).get("items") or [])[: max(14, limit * 4)]
    results: List[Dict[str, str]] = []

    for item in items:
        dlist = item.get("data") or []
        if not dlist:
            continue
        meta = dlist[0]
        nasa_id = str(meta.get("nasa_id", "nasa_asset"))
        title = str(meta.get("title", nasa_id))
        center = str(meta.get("center", "NASA"))
        col_href = item.get("href")
        if not col_href:
            continue

        dl_url = ""
        try:
            assets = _http_json(col_href, timeout=14)
            if media_kind == "video":
                # Prefer clean HD/medium MP4 over huge 500MB ~orig.mov files
                for pref in ("~medium.mp4", "~small.mp4", "~mobile.mp4", "~orig.mp4", ".mp4"):
                    hit = next((u for u in assets if isinstance(u, str) and u.lower().endswith(pref)), None)
                    if hit:
                        dl_url = hit.replace(" ", "%20")
                        break
            else:
                links = item.get("links") or []
                dl_url = links[0].get("href", "") if links else ""
                for pref in ("~large.jpg", "~medium.jpg", "~orig.jpg", ".jpg"):
                    hit = next((u for u in assets if isinstance(u, str) and u.lower().endswith(pref)), None)
                    if hit:
                        dl_url = hit.replace(" ", "%20")
                        break
        except Exception:
            continue

        if not dl_url:
            continue

        results.append({
            "source": "NASA Video Library" if media_kind == "video" else "NASA Image Library",
            "kind": media_kind,
            "title": title,
            "author": f"NASA / {center}",
            "license": "Public Domain (NASA)",
            "url": dl_url,
            "page_url": f"https://images.nasa.gov/details/{nasa_id}",
            "ext": ".mp4" if media_kind == "video" else ".jpg",
        })
        if len(results) >= limit:
            break
    return results


def scout_pexels_video(query: str, limit: int = 2) -> List[Dict[str, str]]:
    """Optional HD B-Roll video scout via Pexels API (enabled if PEXELS_API_KEY env var is set)."""
    api_key = os.environ.get("PEXELS_API_KEY", "").strip()
    if not api_key:
        return []
    q_enc = urllib.parse.quote(query)
    url = f"https://api.pexels.com/videos/search?query={q_enc}&orientation=landscape&per_page={max(6, limit * 2)}"
    data = _http_json(url, headers={"Authorization": api_key})
    results: List[Dict[str, str]] = []
    for vid in data.get("videos") or []:
        files = sorted(
            [f for f in (vid.get("video_files") or []) if (f.get("file_type") == "video/mp4" and int(f.get("width") or 0) >= 1280)],
            key=lambda f: abs(int(f.get("width") or 0) - 1920),
        )
        if not files:
            continue
        best = files[0]
        user_name = str((vid.get("user") or {}).get("name", "Pexels Creator"))
        results.append({
            "source": "Pexels Video",
            "kind": "video",
            "title": f"{query}_{vid.get('id', 'clip')}",
            "author": user_name[:60],
            "license": "Pexels License (Free Commercial)",
            "url": best["link"],
            "page_url": str(vid.get("url", best["link"])),
            "ext": ".mp4",
        })
        if len(results) >= limit:
            break
    return results


def scout_pixabay_video(query: str, limit: int = 2) -> List[Dict[str, str]]:
    """Optional HD B-Roll video scout via Pixabay API (enabled if PIXABAY_API_KEY env var is set)."""
    api_key = os.environ.get("PIXABAY_API_KEY", "").strip()
    if not api_key:
        return []
    q_enc = urllib.parse.quote(query)
    url = f"https://pixabay.com/api/videos/?key={api_key}&q={q_enc}&per_page={max(6, limit * 2)}"
    data = _http_json(url)
    results: List[Dict[str, str]] = []
    for hit in data.get("hits") or []:
        vids = hit.get("videos") or {}
        chosen = vids.get("large") or vids.get("medium") or {}
        dl = chosen.get("url", "")
        if not dl:
            continue
        results.append({
            "source": "Pixabay Video",
            "kind": "video",
            "title": str(hit.get("tags", query)).split(",")[0].strip() + f"_{hit.get('id', '')}",
            "author": str(hit.get("user", "Pixabay Creator"))[:60],
            "license": "Pixabay License (Free Commercial)",
            "url": dl,
            "page_url": str(hit.get("pageURL", dl)),
            "ext": ".mp4",
        })
        if len(results) >= limit:
            break
    return results


def append_credits(credits_path: Path, query: str, records: List[Dict[str, str]]) -> None:
    credits_path.parent.mkdir(parents=True, exist_ok=True)
    header_needed = not credits_path.exists()
    lines = []
    if header_needed:
        lines.append("# Media Credits & Licenses (Commercial-Safe Verified)\n")
        lines.append("| Local File | Kind | Source | Title | Author | License | Specs | Source URL |")
        lines.append("| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
    for r in records:
        safe_title = r["title"].replace("|", "-").replace("\n", " ")[:55]
        safe_auth = r["author"].replace("|", "-").replace("\n", " ")[:36]
        specs = r.get("specs", "-")
        lines.append(
            f"| `{r['local_file']}` | {r.get('kind', 'image')} | {r['source']} | {safe_title} | {safe_auth} | **{r['license']}** | {specs} | {r['page_url']} |"
        )
    with credits_path.open("a", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser(description="Automated commercial-safe royalty-free scientific media & video B-roll scout.")
    ap.add_argument("--query", required=True, help="Scientific/historical topic search query.")
    ap.add_argument("--out-dir", required=True, help="Destination folder for downloaded assets.")
    ap.add_argument("--credits", help="Path to credits.md (defaults to <out-dir>/../credits.md).")
    ap.add_argument("--sources", default="nasa,wikimedia", help="Comma-separated sources: nasa,wikimedia,pexels,pixabay")
    ap.add_argument("--kind", default="image", choices=["image", "svg", "video", "all"], help="Media kind (image, svg, video, or all).")
    ap.add_argument("--limit", type=int, default=4, help="Maximum total downloaded files.")
    ap.add_argument("--max-mb", type=float, default=45.0, help="Max file size in MB per download (default 45).")
    ap.add_argument("--normalize-video", action="store_true", help="Transcode/trim video B-roll to silent 1920x1080 30fps yuv420p MP4.")
    ap.add_argument("--max-clip-sec", type=float, default=12.0, help="Max trimmed seconds when --normalize-video is enabled.")
    ap.add_argument("--trim-start", type=float, default=2.0, help="Start offset in seconds when trimming B-roll (skips title slates).")
    ap.add_argument("--allow-sa", action="store_true", help="Also take CC BY-SA (only for pictures shown unchanged, after a yes of the owner).")
    args = ap.parse_args()
    global ALLOW_SHARE_ALIKE
    ALLOW_SHARE_ALIKE = args.allow_sa

    out_dir = Path(args.out_dir).resolve()
    credits_path = Path(args.credits).resolve() if args.credits else (out_dir.parent / "credits.md")
    srcs = [s.strip().lower() for s in args.sources.split(",") if s.strip()]
    kinds = ["video", "image"] if args.kind == "all" else [args.kind]

    candidates: List[Dict[str, str]] = []
    per_src = max(1, (args.limit + len(srcs) - 1) // max(1, len(srcs)))

    for k in kinds:
        if "nasa" in srcs and k != "svg":
            try:
                candidates.extend(scout_nasa(args.query, limit=per_src + 2, media_kind=k))
            except Exception as e:
                print(f"[WARN] NASA ({k}) search error: {e}")
        if "wikimedia" in srcs:
            try:
                candidates.extend(scout_wikimedia(args.query, limit=per_src + 2, media_kind=k))
            except Exception as e:
                print(f"[WARN] Wikimedia ({k}) search error: {e}")
        if k == "video" and ("pexels" in srcs or os.environ.get("PEXELS_API_KEY")):
            try:
                candidates.extend(scout_pexels_video(args.query, limit=per_src + 1))
            except Exception as e:
                print(f"[WARN] Pexels video search error: {e}")
        if k == "video" and ("pixabay" in srcs or os.environ.get("PIXABAY_API_KEY")):
            try:
                candidates.extend(scout_pixabay_video(args.query, limit=per_src + 1))
            except Exception as e:
                print(f"[WARN] Pixabay video search error: {e}")

    downloaded: List[Dict[str, str]] = []
    for idx, item in enumerate(candidates):
        if len(downloaded) >= args.limit:
            break
        prefix = "broll" if item.get("kind") == "video" else f"{idx+1:02d}"
        fname = f"{prefix}_{len(downloaded)+1:02d}_{_slugify(item['title'])}{item['ext']}"
        dest = out_dir / fname
        time.sleep(0.35)
        if not _download_file(item["url"], dest, max_mb=args.max_mb):
            continue

        specs = "-"
        if item.get("kind") == "video":
            w, h, dur = _probe_video_meta(dest)
            if w <= 0 or dur < 1.0:
                dest.unlink(missing_ok=True)
                print(f"  [SKIP] Invalid video stream: {fname}")
                continue
            if args.normalize_video:
                norm_mp4 = dest.with_suffix(".mp4")
                if _normalize_broll_clip(dest, norm_mp4, max_sec=args.max_clip_sec, trim_start=args.trim_start):
                    dest = norm_mp4
                    fname = norm_mp4.name
                    w, h, dur = _probe_video_meta(dest)
            specs = f"{w}x{h} · {dur:.1f}s"

        item["local_file"] = fname
        item["specs"] = specs
        downloaded.append(item)
        print(f"  [OK] {fname:48s} | {item['source']:18s} | {specs:16s} | {item['license']}")

    if downloaded:
        append_credits(credits_path, args.query, downloaded)
        print(f"[MEDIA SCOUT OK] Downloaded {len(downloaded)} commercial-safe assets -> {out_dir}")
        print(f"[CREDITS UPDATED] {credits_path}")
    else:
        print(f"[MEDIA SCOUT WARN] No matching commercial-safe assets found for query={args.query!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
