"""Read public release metadata only. Never install or execute downloads."""

import json
import re
import threading
import time
from urllib.request import Request, urlopen

VERSION = "1.0.0"
REPOSITORY = "RUAAVICTOR/Nioh3-Skill-Capacity-Helper"
PROJECT_URL = f"https://github.com/{REPOSITORY}"
RELEASE_URL = f"{PROJECT_URL}/releases/latest"
_lock = threading.Lock()
_cache = None
_expires = 0.0


def release_status(release):
    tag = release.get("tag_name")
    if (not isinstance(tag, str) or not re.fullmatch(r"v[0-9]{1,6}(?:\.[0-9]{1,6}){2}", tag)
            or release.get("draft") or release.get("prerelease")):
        raise ValueError("Invalid stable release")
    latest = tag[1:]
    newer = tuple(map(int, latest.split("."))) > tuple(map(int, VERSION.split(".")))
    return {"current": VERSION, "latest": latest, "available": newer, "url": RELEASE_URL}


def check_update():
    global _cache, _expires
    with _lock:
        if _cache and time.monotonic() < _expires:
            return _cache
        request = Request(f"https://api.github.com/repos/{REPOSITORY}/releases/latest",
                          headers={"User-Agent": f"Nioh3-Skill-Capacity-Helper/{VERSION}",
                                   "Accept": "application/vnd.github+json"})
        with urlopen(request, timeout=6) as response:
            release = json.loads(response.read(512 * 1024))
        if not isinstance(release, dict):
            raise ValueError("Invalid release metadata")
        _cache = release_status(release)
        _expires = time.monotonic() + 60
        return _cache
