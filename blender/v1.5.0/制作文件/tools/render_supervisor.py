"""Unified short-batch resumable render supervisor for Blender / frame-based jobs.

Eliminates recurring failures seen across v1.0.0-v1.5.0:
- OptiX long-session frame-time degradation (enforces short batches with process recycle)
- Laptop battery unplug 2.6x-8x slowdown (checks AC power before/between batches)
- Mid-frame crash leaving truncated PNG/EXR files (structural verification + quarantine)
- Fragile ad-hoc PID files & resume scripts (atomic JSON state + exact frame accounting)

Usage:
  python -X utf8 -u tools/render_supervisor.py \\
    --state work/render_state.json \\
    --output-dir renders/shot01 \\
    --pattern "F_{frame:04d}.png" \\
    --start 1 --end 120 --batch-size 24 \\
    --cmd-template "blender -b scene.blend --python-expr ... -- {start} {end}"
"""

from __future__ import annotations

import argparse
import os
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common_guard import atomic_write_json, get_power_status, verify_image_file


def load_state(state_path: Path) -> dict[str, Any]:
    if state_path.is_file():
        import json
        return json.loads(state_path.read_text(encoding="utf-8"))
    return {
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "batches": [],
        "quarantined": [],
        "completed_frames": [],
        "avg_sec_per_frame_baseline": None,
    }


def scan_existing_frames(
    output_dir: Path,
    pattern: str,
    frames: list[int],
    quarantine_dir: Path,
) -> tuple[list[int], list[int], list[dict[str, str]]]:
    """Return (valid_frames, missing_frames, quarantined_records)."""
    valid: list[int] = []
    missing: list[int] = []
    quarantined: list[dict[str, str]] = []
    for f in frames:
        p = output_dir / pattern.format(frame=f)
        if not p.exists():
            missing.append(f)
            continue
        ok, reason = verify_image_file(p)
        if ok:
            valid.append(f)
        else:
            quarantine_dir.mkdir(parents=True, exist_ok=True)
            dst = quarantine_dir / f"{p.name}.broken.{int(time.time())}"
            shutil.move(str(p), str(dst))
            quarantined.append({"frame": str(f), "reason": reason, "moved_to": str(dst)})
            missing.append(f)
    return valid, missing, quarantined


def group_contiguous_batches(frames: list[int], batch_size: int) -> list[tuple[int, int]]:
    if not frames:
        return []
    batches: list[tuple[int, int]] = []
    run_start = frames[0]
    run_prev = frames[0]
    count = 1
    for f in frames[1:]:
        if f == run_prev + 1 and count < batch_size:
            run_prev = f
            count += 1
        else:
            batches.append((run_start, run_prev))
            run_start = f
            run_prev = f
            count = 1
    batches.append((run_start, run_prev))
    return batches


def wait_for_ac_power(poll_seconds: int, require_ac: bool) -> bool:
    if not require_ac:
        return True
    pwr = get_power_status()
    if pwr["on_ac"]:
        return True
    print(
        f"[POWER] On battery ({pwr.get('battery_percent')}%). Pausing before starting next batch...",
        flush=True,
    )
    while True:
        time.sleep(max(1, poll_seconds))
        pwr = get_power_status()
        if pwr["on_ac"]:
            print("[POWER] AC power restored. Resuming.", flush=True)
            return True


def run_supervisor(args: argparse.Namespace) -> int:
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    state_path = Path(args.state)
    quarantine_dir = output_dir / "_quarantine"

    all_frames = list(range(args.start, args.end + 1))
    if args.reverse:
        all_frames.reverse()

    state = load_state(state_path)
    state["config"] = {
        "output_dir": str(output_dir.resolve()),
        "pattern": args.pattern,
        "start": args.start,
        "end": args.end,
        "batch_size": args.batch_size,
        "require_ac": args.require_ac,
    }

    attempts = 0
    while True:
        valid, missing, q_items = scan_existing_frames(
            output_dir, args.pattern, sorted(all_frames), quarantine_dir
        )
        if q_items:
            state["quarantined"].extend(q_items)
            print(f"[VERIFY] Quarantined {len(q_items)} broken frame(s): {q_items}", flush=True)
        state["completed_frames"] = valid
        state["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        atomic_write_json(state_path, state)

        if not missing:
            print(f"[DONE] All {len(valid)}/{len(all_frames)} frames verified.", flush=True)
            return 0

        batches = group_contiguous_batches(missing, args.batch_size)
        if args.reverse:
            batches.reverse()
        b_start, b_end = batches[0]
        b_count = b_end - b_start + 1

        if args.dry_run:
            print(
                f"[DRY-RUN] Verified {len(valid)}/{len(all_frames)}. Remaining batches ({len(batches)}): {batches}",
                flush=True,
            )
            return 0

        wait_for_ac_power(args.power_poll_seconds, args.require_ac)

        cmd_str = args.cmd_template.format(
            start=b_start,
            end=b_end,
            output_dir=str(output_dir),
        )
        print(
            f"[BATCH] Frames {b_start}-{b_end} ({b_count}f) | Remaining {len(missing)}/{len(all_frames)} | cmd={cmd_str}",
            flush=True,
        )

        t0 = time.monotonic()
        env = os.environ.copy()
        env["PYTHONUTF8"] = "1"
        env["PYTHONUNBUFFERED"] = "1"
        if args.shell:
            proc = subprocess.run(cmd_str, shell=True, env=env)
        else:
            argv = [
                tok[1:-1] if len(tok) >= 2 and tok[0] == tok[-1] and tok[0] in ('"', "'") else tok
                for tok in shlex.split(cmd_str, posix=False)
            ]
            proc = subprocess.run(argv, env=env)
        elapsed = round(time.monotonic() - t0, 2)

        post_valid, post_missing, post_q = scan_existing_frames(
            output_dir, args.pattern, list(range(b_start, b_end + 1)), quarantine_dir
        )
        if post_q:
            state["quarantined"].extend(post_q)
        gained = len(post_valid)
        sec_per_frame = round(elapsed / gained, 2) if gained > 0 else None

        slowdown_flag = False
        baseline = state.get("avg_sec_per_frame_baseline")
        if sec_per_frame is not None:
            if baseline is None and gained >= 2:
                state["avg_sec_per_frame_baseline"] = sec_per_frame
            elif baseline is not None and sec_per_frame > baseline * args.slowdown_ratio:
                slowdown_flag = True
                print(
                    f"[WARN] Frame time regression detected: {sec_per_frame}s/f vs baseline {baseline}s/f (>{args.slowdown_ratio}x)",
                    flush=True,
                )

        batch_record = {
            "start": b_start,
            "end": b_end,
            "returncode": proc.returncode,
            "elapsed_sec": elapsed,
            "verified_in_batch": gained,
            "missing_in_batch": len(post_missing),
            "sec_per_frame": sec_per_frame,
            "slowdown_warning": slowdown_flag,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        }
        state["batches"].append(batch_record)
        atomic_write_json(state_path, state)

        if gained == 0:
            attempts += 1
            print(
                f"[ERROR] Batch {b_start}-{b_end} produced 0 valid frames (rc={proc.returncode}, consecutive_stalls={attempts}).",
                flush=True,
            )
            if attempts >= args.max_stalls:
                print("[ABORT] Exceeded max consecutive stalled batches.", flush=True)
                return 2
            time.sleep(args.retry_delay)
        else:
            attempts = 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Short-batch resumable render supervisor")
    p.add_argument("--state", required=True, help="Path to atomic JSON state manifest")
    p.add_argument("--output-dir", required=True, help="Directory holding rendered frames")
    p.add_argument("--pattern", default="F_{frame:04d}.png", help="Filename pattern with {frame}")
    p.add_argument("--start", type=int, required=True, help="First frame (inclusive)")
    p.add_argument("--end", type=int, required=True, help="Last frame (inclusive)")
    p.add_argument("--batch-size", type=int, default=24, help="Max frames per Blender process (default 24)")
    p.add_argument("--cmd-template", required=True, help="Command template with {start}, {end}, {output_dir}")
    p.add_argument("--shell", action="store_true", help="Execute cmd-template through shell")
    p.add_argument("--reverse", action="store_true", help="Render batches from end to start (meet-in-middle with cloud)")
    p.add_argument("--require-ac", action="store_true", help="Pause automatically when laptop is on battery")
    p.add_argument("--power-poll-seconds", type=int, default=30, help="AC power polling interval")
    p.add_argument("--slowdown-ratio", type=float, default=1.8, help="Warn if sec/frame exceeds ratio * baseline")
    p.add_argument("--max-stalls", type=int, default=3, help="Abort after N zero-progress batches")
    p.add_argument("--retry-delay", type=int, default=5, help="Seconds to wait before retrying a stalled batch")
    p.add_argument("--dry-run", action="store_true", help="Verify existing frames and print planned batches only")
    return p


if __name__ == "__main__":
    raise SystemExit(run_supervisor(build_parser().parse_args()))
