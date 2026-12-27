"""Check GitHub releases and download the SuperCC installer on request."""
import hashlib
import json
from pathlib import Path
import re
import tempfile
from urllib.parse import quote
from urllib.request import Request, urlopen

VERSION = "2.0.0"
RELEASE_API = "https://api.github.com/repos/wesleyhmartin/SuperCC/releases/latest"
RELEASE_BASE = "https://github.com/wesleyhmartin/SuperCC/releases/download/"
HEADERS = {"User-Agent": "SuperCC/" + VERSION, "Accept": "application/vnd.github+json"}


def version_parts(tag):
    match = re.fullmatch(r"v?(\d+)(?:\.(\d+))?(?:\.(\d+))?", tag.strip())
    if not match:
        raise ValueError("Unrecognized release version: " + tag)
    return tuple(int(part or 0) for part in match.groups())


def latest_release():
    request = Request(RELEASE_API, headers=HEADERS)
    with urlopen(request, timeout=15) as response:
        raw = response.read(1_048_577)
    if len(raw) > 1_048_576:
        raise ValueError("Release information is too large.")
    data = json.loads(raw)
    tag = data["tag_name"]
    if data.get("draft") or data.get("prerelease"):
        raise ValueError("The latest release is not a stable release.")
    version = version_parts(tag)
    asset = next((a for a in data.get("assets", []) if a.get("name") == "SuperCC-Setup.exe"), None)
    url = RELEASE_BASE + quote(tag, safe="") + "/SuperCC-Setup.exe"
    digest = asset.get("digest") if asset else None
    if digest and not re.fullmatch(r"sha256:[0-9a-fA-F]{64}", digest):
        raise ValueError("Unrecognized installer checksum.")
    return {"tag": tag, "version": version, "notes": str(data.get("body") or ""),
            "url": url if asset else None, "digest": digest, "size": int(asset.get("size", 0)) if asset else 0}


def download_installer(release, directory, cancelled, progress):
    """Download into a new temporary directory. Return the completed path."""
    if not release["url"] or not release["url"].startswith(RELEASE_BASE):
        raise ValueError("This release has no installer.")
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="update-", dir=directory))
    partial = folder / "installer.part"
    final = folder / "SuperCC-Setup.exe"
    checksum = hashlib.sha256()
    count = 0
    try:
        request = Request(release["url"], headers={"User-Agent": "SuperCC/" + VERSION})
        with urlopen(request, timeout=30) as response, partial.open("wb") as output:
            total = int(response.headers.get("Content-Length") or release["size"] or 0)
            while True:
                if cancelled.is_set():
                    raise InterruptedError("Download cancelled.")
                chunk = response.read(131072)
                if not chunk:
                    break
                output.write(chunk)
                checksum.update(chunk)
                count += len(chunk)
                progress(count, total)
        if cancelled.is_set():
            raise InterruptedError("Download cancelled.")
        if (total and count != total) or (release["size"] and count != release["size"]):
            raise ValueError("The installer download is incomplete.")
        if release["digest"] and checksum.hexdigest().lower() != release["digest"].split(":", 1)[1].lower():
            raise ValueError("The installer checksum does not match.")
        partial.replace(final)
        return final
    except BaseException:
        partial.unlink(missing_ok=True)
        folder.rmdir()
        raise
