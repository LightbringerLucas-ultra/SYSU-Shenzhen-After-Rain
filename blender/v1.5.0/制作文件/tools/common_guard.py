"""Shared Windows / Blender / FFmpeg / Chromium safety helpers for the campus winter project.

Zero external dependencies (Python stdlib only). Precipitated from v1.0.0-v1.5.0 retrospective
to prevent recurring platform, encoding, atomicity, power, and color-space regressions.
"""

from __future__ import annotations

import ctypes
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

WIN_ILLEGAL_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
WIN_RESERVED_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
PNG_IEND_TRAILER = b"\x00\x00\x00\x00IEND\xaeB`\x82"
EXR_MAGIC = b"\x76\x2f\x31\x01"
FLOAT16_MAX = 65504.0


def safe_filename(name: str, replacement: str = "_", max_len: int = 120) -> str:
    """Sanitize a Blender object name or title into a valid Windows/POSIX filename."""
    cleaned = WIN_ILLEGAL_CHARS.sub(replacement, name).strip(" .")
    if not cleaned:
        cleaned = "unnamed"
    stem = cleaned.split(".")[0].upper()
    if stem in WIN_RESERVED_NAMES:
        cleaned = f"_{cleaned}"
    return cleaned[:max_len]


def normalize_blend_rel(path_str: str) -> str:
    """Normalize Blender relative/absolute paths to forward slashes for cross-platform assertions."""
    return path_str.replace("\\", "/")


def pid_temp_path(target: Path, suffix_tag: str = "tmp") -> Path:
    """Return a PID-isolated temporary path in the same directory for atomic os.replace()."""
    return target.parent / f".{target.name}.{os.getpid()}.{suffix_tag}"


def atomic_write_bytes(target: Path | str, data: bytes) -> Path:
    """Atomically write bytes via PID-scoped temp file + os.replace (prevents WinError 32 & partial writes)."""
    dest = Path(target)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = pid_temp_path(dest)
    try:
        with tmp.open("wb") as fp:
            fp.write(data)
            fp.flush()
            os.fsync(fp.fileno())
        os.replace(tmp, dest)
    except Exception:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass
        raise
    return dest


def atomic_write_text(target: Path | str, text: str, *, lf_only: bool = True) -> Path:
    """Atomically write UTF-8 text (default LF-only to prevent CRLF breakage on SHA256/scripts)."""
    if lf_only:
        text = text.replace("\r\n", "\n").replace("\r", "\n")
    return atomic_write_bytes(target, text.encode("utf-8"))


def atomic_write_json(target: Path | str, obj: Any, *, indent: int = 2) -> Path:
    """Atomically write UTF-8 JSON with NumPy/Path fallback serializer."""
    def _default(val: Any) -> Any:
        if isinstance(val, Path):
            return val.as_posix()
        if hasattr(val, "item") and callable(val.item):
            return val.item()
        if hasattr(val, "tolist") and callable(val.tolist):
            return val.tolist()
        raise TypeError(f"Object of type {type(val).__name__} is not JSON serializable")

    payload = json.dumps(obj, ensure_ascii=False, indent=indent, default=_default) + "\n"
    return atomic_write_text(target, payload, lf_only=True)


def sha256_file(path: Path | str, chunk_size: int = 4 * 1024 * 1024) -> str:
    """Compute lowercase hex SHA-256 of a file using streaming reads."""
    h = hashlib.sha256()
    with Path(path).open("rb") as fp:
        while True:
            buf = fp.read(chunk_size)
            if not buf:
                break
            h.update(buf)
    return h.hexdigest()


def verify_image_file(path: Path | str) -> tuple[bool, str]:
    """Fast structural integrity check for rendered PNG / EXR frames (catches interrupted writes)."""
    p = Path(path)
    if not p.is_file():
        return False, "missing"
    size = p.stat().st_size
    if size < 32:
        return False, f"too_small:{size}"
    suffix = p.suffix.lower()
    with p.open("rb") as fp:
        head = fp.read(16)
        if suffix == ".png":
            if not head.startswith(PNG_SIGNATURE):
                return False, "bad_png_signature"
            fp.seek(max(0, size - 16))
            tail = fp.read(16)
            if PNG_IEND_TRAILER not in tail:
                return False, "truncated_png_no_iend"
            return True, "ok"
        if suffix == ".exr":
            if not head.startswith(EXR_MAGIC):
                return False, "bad_exr_magic"
            return True, "ok"
    return True, "ok"


class _SystemPowerStatus(ctypes.Structure):
    _fields_ = [
        ("ACLineStatus", ctypes.c_ubyte),
        ("BatteryFlag", ctypes.c_ubyte),
        ("BatteryLifePercent", ctypes.c_ubyte),
        ("SystemStatusFlag", ctypes.c_ubyte),
        ("BatteryLifeTime", ctypes.c_ulong),
        ("BatteryFullLifeTime", ctypes.c_ulong),
    ]


def get_power_status() -> dict[str, Any]:
    """Query AC power status on Windows (prevents 2.6x-8x GPU battery throttling)."""
    if sys.platform != "win32":
        return {"on_ac": True, "battery_percent": None, "status": "non_windows"}
    status = _SystemPowerStatus()
    ok = ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(status))
    if not ok:
        return {"on_ac": True, "battery_percent": None, "status": "query_failed"}
    # ACLineStatus: 0 = Offline (battery), 1 = Online (AC), 255 = Unknown
    on_ac = status.ACLineStatus != 0
    pct = None if status.BatteryLifePercent == 255 else int(status.BatteryLifePercent)
    return {
        "on_ac": on_ac,
        "ac_line_status": int(status.ACLineStatus),
        "battery_percent": pct,
        "status": "ac" if on_ac else "battery",
    }


def process_matches_cmdline(pid: int, expected_substring: str) -> bool:
    """Verify a PID is alive AND its command line matches expected_substring (avoids Windows PID reuse)."""
    if pid <= 0:
        return False
    if sys.platform != "win32":
        cmdline = Path(f"/proc/{pid}/cmdline")
        if not cmdline.is_file():
            return False
        raw = cmdline.read_bytes().replace(b"\x00", b" ").decode("utf-8", "replace")
        return expected_substring.lower() in raw.lower()
    ps_cmd = (
        f"$p = Get-CimInstance Win32_Process -Filter 'ProcessId={int(pid)}' -ErrorAction SilentlyContinue; "
        "if ($p -and $p.CommandLine) { [Console]::Out.Write($p.CommandLine) }"
    )
    res = subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps_cmd],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if res.returncode != 0 or not res.stdout:
        return False
    return expected_substring.lower() in res.stdout.lower()


def ffmpeg_bt709_in_args() -> list[str]:
    """Explicit BT.709 TV-range input flags to avoid FFmpeg color-matrix drift (MAE 3+ regression)."""
    return [
        "-color_primaries", "bt709",
        "-color_trc", "bt709",
        "-colorspace", "bt709",
        "-color_range", "tv",
    ]


def ffmpeg_bt709_vf_prefix() -> str:
    """Video filter prefix locking BT.709 TV-range tagging for consistent encode/decode."""
    return "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709"


def ffmpeg_bt709_out_args() -> list[str]:
    """Explicit BT.709 TV-range output flags for H.264 / HEVC deliverables."""
    return [
        "-color_primaries", "bt709",
        "-color_trc", "bt709",
        "-colorspace", "bt709",
        "-color_range", "tv",
    ]


def chromium_deterministic_gpu_args() -> list[str]:
    """Chromium flags locking discrete GPU on dual-GPU Windows hosts (prevents 10x pixel drift)."""
    return [
        "--force_high_performance_gpu",
        "--disable-background-timer-throttling",
        "--disable-renderer-backgrounding",
    ]


def clamp_depth_for_float16(value: float) -> float:
    """Clamp Z-depth values before float16 conversion to prevent overflow warnings/Inf."""
    if value < 0.0:
        return 0.0
    if value > FLOAT16_MAX:
        return FLOAT16_MAX
    return float(value)
