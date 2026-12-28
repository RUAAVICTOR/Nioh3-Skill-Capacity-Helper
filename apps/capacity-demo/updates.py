"""Stable GitHub releases and consent-based Windows desktop updates."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit
import re
import threading
import time
from urllib.request import Request, urlopen

VERSION = "1.1.1"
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
    result = {"current": VERSION, "latest": latest, "available": newer, "url": RELEASE_URL}
    if newer:
        name = f"Nioh3-Skill-Capacity-Helper-{tag}.exe"
        url = f"{PROJECT_URL}/releases/download/{tag}/{name}"
        assets = [a for a in release.get("assets", []) if isinstance(a, dict) and a.get("name") == name]
        if len(assets) == 1:
            asset = assets[0]
            digest, size = asset.get("digest"), asset.get("size")
            if (asset.get("browser_download_url") == url and asset.get("state") == "uploaded"
                    and type(size) is int and 0 < size <= 200 * 1024 * 1024
                    and isinstance(digest, str) and re.fullmatch("sha256:[a-f0-9]{64}", digest)):
                result.update(download=url, sha256=digest[7:], size=size)
        result["notes"] = str(release.get("body") or "")[:3500]
    return result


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


_install_lock = threading.Lock()
_progress = {"phase": "idle", "bytes": 0}


def progress():
    return _progress.copy()


def download(info, path):
    global _progress
    digest = hashlib.sha256()
    count = 0
    request = Request(info["download"], headers={"User-Agent": f"Nioh3-Skill-Capacity-Helper/{VERSION}"})
    with urlopen(request, timeout=30) as response, path.open("xb") as out:
        final = urlsplit(response.url)
        if final.scheme != "https" or final.hostname not in {
            "github.com", "release-assets.githubusercontent.com", "objects.githubusercontent.com"
        }:
            raise ValueError("Invalid asset host")
        while chunk := response.read(128 * 1024):
            count += len(chunk)
            if count > info["size"]:
                raise ValueError("Oversize download")
            out.write(chunk)
            digest.update(chunk)
            _progress = {"phase": "download", "bytes": count}
        out.flush()
        os.fsync(out.fileno())
    if count != info["size"] or digest.hexdigest() != info["sha256"]:
        raise ValueError("Release digest mismatch")


# Static code only. Paths are passed as environment values, never interpolated.
_SWAP = r'''
$ErrorActionPreference = 'Stop'
$target = $env:N3_HELPER_TARGET
$staged = $env:N3_HELPER_STAGED
$backup = $staged + '.bak'
$ready = $staged + '.ready'
function FileDigest($path) {
    $stream = [IO.File]::OpenRead($path)
    try { return [BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($stream)).Replace('-', '') }
    finally { $stream.Dispose() }
}
$owner = [Diagnostics.Process]::GetProcessById([int]$env:N3_HELPER_OWNER)
if ((FileDigest $staged) -ne $env:N3_HELPER_HASH) { exit 2 }
[IO.File]::WriteAllText($ready, 'ready')
if (!$owner.WaitForExit(60000)) { exit 3 }
$installed = $false
try {
    if ((FileDigest $staged) -ne $env:N3_HELPER_HASH -or (FileDigest $target) -ne $env:N3_HELPER_OLD) { throw 'File changed' }
    for ($i=0; $i -lt 100; $i++) {
        try { [IO.File]::Replace($staged, $target, $backup); $installed = $true; break }
        catch [IO.IOException] { Start-Sleep -Milliseconds 200 }
        catch [UnauthorizedAccessException] { Start-Sleep -Milliseconds 200 }
    }
    if (!$installed -or (FileDigest $target) -ne $env:N3_HELPER_HASH) { throw 'Replace failed' }
    $app = [Diagnostics.Process]::Start($target)
    if ($app.WaitForExit(5000) -and $app.ExitCode -ne 0) { throw 'Startup failed' }
} catch {
    if ([IO.File]::Exists($backup)) {
        if ([IO.File]::Exists($target)) { [IO.File]::Replace($backup, $target, ($staged + '.failed')) }
        else { [IO.File]::Move($backup, $target) }
    }
    if ([IO.File]::Exists($target) -and (FileDigest $target) -eq $env:N3_HELPER_OLD) {
        [void][Diagnostics.Process]::Start($target)
    }
    [void][System.Reflection.Assembly]::LoadWithPartialName('System.Windows.Forms')
    [void][System.Windows.Forms.MessageBox]::Show('更新未完成，请关闭其他助手窗口并检查文件夹权限。','仁王3 技能容量查漏助手')
    exit 4
}
[IO.File]::Delete($backup)
[IO.File]::Delete($ready)
[IO.Directory]::Delete([IO.Path]::GetDirectoryName($staged), $false)
'''


def launch_worker(target, staged, digest):
    env = dict(os.environ, N3_HELPER_TARGET=str(target), N3_HELPER_STAGED=str(staged),
               N3_HELPER_OWNER=str(os.getpid()), N3_HELPER_HASH=digest,
               N3_HELPER_OLD=hashlib.sha256(target.read_bytes()).hexdigest(),
               PYINSTALLER_RESET_ENVIRONMENT="1")
    shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    proc = subprocess.Popen([str(shell), "-NoProfile", "-NonInteractive", "-Command", _SWAP],
                            env=env, creationflags=subprocess.CREATE_NO_WINDOW)
    for _ in range(200):
        if proc.poll() is not None:
            break
        if Path(str(staged) + ".ready").is_file():
            return
        time.sleep(0.1)
    if proc.poll() is None:
        proc.terminate()
        proc.wait()
    raise OSError("Update worker failed to initialize")


def install(version, shutdown):
    global _progress
    if not getattr(sys, "frozen", False) or not _install_lock.acquire(False):
        return "请在桌面版中操作，或等待当前更新完成。"
    folder = None
    handed_off = False
    try:
        _progress = {"phase": "download", "bytes": 0}
        info = check_update()
        if not info["available"] or info["latest"] != version or not info.get("sha256"):
            return "发布信息已变化或缺少校验值，请重新检查更新。"
        target = Path(sys.executable)
        if target.suffix.lower() != ".exe" or target.is_symlink():
            return "无法确认当前程序位置。"
        folder = Path(tempfile.mkdtemp(prefix=".nioh3-update-", dir=target.parent))
        staged = folder / "update.exe"
        download(info, staged)
        _progress = {"phase": "verify", "bytes": info["size"]}
        launch_worker(target, staged, info["sha256"])
        handed_off = True
        shutdown()
        return ""
    except PermissionError:
        return "无法写入程序目录，请将助手移到可写文件夹后重试。"
    except ValueError:
        return "更新文件校验失败，已保留原版本。"
    except Exception:
        return "下载或启动更新失败，请检查网络和系统权限后重试。"
    finally:
        if not handed_off:
            _progress = {"phase": "idle", "bytes": 0}
            _install_lock.release()
            if folder:
                try:
                    for name in ("update.exe", "update.exe.ready"):
                        (folder / name).unlink(missing_ok=True)
                    folder.rmdir()
                except OSError:
                    pass
