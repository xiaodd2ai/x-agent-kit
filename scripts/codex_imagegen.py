#!/usr/bin/env python3
"""Generate one image with the Codex CLI's built-in image_gen tool (your Codex login, no API key).

Standalone:
    python3 scripts/codex_imagegen.py --image out.png --prompt-file brief.md --aspect 5:2 [--ref ref.png]

Also a drop-in for baoyu-image-gen's `codex-cli` provider: point BAOYU_CODEX_IMAGEGEN_BIN at this
file. It accepts the same flags as baoyu's wrapper and prints the same last-line JSON:
    {"status": "ok", "path": ..., "bytes": ..., "width": ..., "height": ..., "elapsed_seconds": ...}
    {"status": "error", "error_kind": ..., "error": ...}   (exit 1)

Differences from baoyu's bundled wrapper, both measured on codex-cli 0.165.0:
- Pins `model_provider="openai"` for the call. image_gen only exists on Codex's built-in openai
  provider; with a relay as the config default the session has no image tool and writes nothing.
- Pins a model the ChatGPT account accepts (a relay's model name is rejected there): $CODEX_IMAGEGEN_MODEL,
  else the top listed model in $CODEX_HOME/models_cache.json, with low reasoning effort.
- Runs Codex read-only. Codex only has to call image_gen; this script copies the file out of
  $CODEX_HOME/generated_images/<thread_id>/ itself, so parallel runs never pick up each other's image.
"""
import argparse
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

CODEX_HOME = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
GENERATED = CODEX_HOME / "generated_images"
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}
RETRYABLE = {"codex_failed", "timeout", "no_image"}


class GenError(Exception):
    def __init__(self, kind, message):
        super().__init__(message)
        self.kind = kind


def parse_aspect(text):
    try:
        w, h = (float(x) for x in text.split(":"))
        if w <= 0 or h <= 0:
            raise ValueError
    except ValueError:
        raise GenError("bad_args", f"--aspect must look like 16:9, got {text!r}") from None
    ratio = w / h
    if not 1 / 3 <= ratio <= 3:
        raise GenError("bad_args", "image_gen supports aspect ratios between 1:3 and 3:1")
    return ratio


def target_size(ratio):
    """Size hint: long edge 2048 (2400 for very wide/tall), both edges multiples of 16."""
    long_edge = 2400 if max(ratio, 1 / ratio) >= 2 else 2048
    if ratio >= 1:
        w, h = long_edge, long_edge / ratio
    else:
        w, h = long_edge * ratio, long_edge
    snap = lambda v: max(16, int(round(v / 16)) * 16)
    return snap(w), snap(h)


def instruction(brief, aspect, size, refs):
    ref_note = ""
    if refs:
        ref_note = "Attached reference images, in order:\n" + "\n".join(f"  - {Path(r).name}" for r in refs) + "\n\n"
    return (
        "Call the built-in image_gen tool exactly once to produce exactly one image.\n"
        f"Aspect ratio {aspect}; generate at {size[0]}x{size[1]} or the closest size the tool supports.\n"
        "Do not run shell commands, do not move, copy or edit any file, and do not ask questions.\n\n"
        f"{ref_note}IMAGE BRIEF (follow it literally):\n{brief}\n\n"
        "After the image is generated, reply with the single word DONE."
    )


def image_size(path):
    try:
        out = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(path)],
                             capture_output=True, text=True)
    except FileNotFoundError:  # sips is macOS only; the size is informational
        return 0, 0
    dims = {}
    for line in out.stdout.splitlines():
        key, _, value = line.strip().partition(": ")
        if key in ("pixelWidth", "pixelHeight"):
            dims[key] = int(value)
    return dims.get("pixelWidth", 0), dims.get("pixelHeight", 0)


def is_image(path):
    head = Path(path).read_bytes()[:12]
    return (head.startswith(b"\x89PNG\r\n\x1a\n") or head.startswith(b"\xff\xd8\xff")
            or (head[:4] == b"RIFF" and head[8:12] == b"WEBP"))


def events(stdout):
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            yield event


def thread_id_from(stdout):
    return next((e["thread_id"] for e in events(stdout) if e.get("type") == "thread.started" and e.get("thread_id")), None)


def pick_model():
    if os.environ.get("CODEX_IMAGEGEN_MODEL"):
        return os.environ["CODEX_IMAGEGEN_MODEL"]
    try:
        models = json.loads((CODEX_HOME / "models_cache.json").read_text()).get("models", [])
    except (OSError, ValueError):
        return None
    listed = sorted((m for m in models if m.get("visibility") == "list" and m.get("slug")),
                    key=lambda m: m.get("priority", 99))
    return listed[0]["slug"] if listed else None


def run_codex(prompt, refs, timeout_s, log):
    cmd = ["codex", "exec", "--json", "--ephemeral", "--skip-git-repo-check", "-s", "read-only",
           "-c", 'model_provider="openai"', "-c", 'model_reasoning_effort="low"']
    model = pick_model()
    if model:
        cmd += ["-c", f'model="{model}"']
    for ref in refs:
        cmd += ["-i", str(ref)]
    cmd += ["--", prompt]   # -i is variadic: fence the prompt off
    started = time.time()
    with tempfile.TemporaryDirectory(prefix="codex-imagegen-") as cwd:
        try:
            proc = subprocess.run(cmd, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True,
                                  text=True, timeout=timeout_s)
        except subprocess.TimeoutExpired:
            raise GenError("timeout", f"codex exec exceeded {timeout_s}s") from None
    log("codex_exit", code=proc.returncode, model=model, seconds=round(time.time() - started, 1))
    if proc.returncode != 0:
        failures = [e.get("message") or (e.get("error") or {}).get("message") for e in events(proc.stdout)
                    if e.get("type") in ("error", "turn.failed")]
        detail = next((f for f in failures if f), (proc.stderr or proc.stdout).strip()[-300:])
        raise GenError("codex_failed", f"codex exec exited {proc.returncode} (model {model}): {detail}")
    thread = thread_id_from(proc.stdout)
    folder = GENERATED / thread if thread else None
    found = []
    if folder and folder.is_dir():
        found = [p for p in folder.rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES]
    if not found:
        raise GenError("no_image", f"image_gen produced no file (thread {thread or 'unknown'}); "
                                   "check that `codex login` uses a ChatGPT plan with image generation")
    return max(found, key=lambda p: p.stat().st_mtime), thread


def cache_key(brief, aspect, refs):
    digest = hashlib.sha256()
    digest.update(brief.encode("utf-8"))
    digest.update(aspect.encode("utf-8"))
    for ref in refs:
        digest.update(hashlib.sha256(Path(ref).read_bytes()).digest())
    return digest.hexdigest()[:32]


def save_png(source, out):
    out.parent.mkdir(parents=True, exist_ok=True)
    if source.suffix.lower() == ".png":
        shutil.copy2(source, out)
    else:
        subprocess.run(["sips", "-s", "format", "png", str(source), "--out", str(out)],
                       check=True, capture_output=True)


def main():
    ap = argparse.ArgumentParser(description="Generate one image via Codex image_gen.")
    ap.add_argument("--image", required=True, help="output PNG path")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--prompt")
    src.add_argument("--prompt-file")
    ap.add_argument("--aspect", default="1:1")
    ap.add_argument("--ref", action="append", default=[])
    ap.add_argument("--timeout", type=int, default=600000, help="ms per attempt")
    ap.add_argument("--retries", type=int, default=1)
    ap.add_argument("--retry-delay", type=int, default=3000, help="ms, doubled per retry")
    ap.add_argument("--cache-dir")
    ap.add_argument("--log-file")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args()

    def log(event, **fields):
        entry = {"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "event": event, **fields}
        if args.log_file:
            with open(args.log_file, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
        if args.verbose:
            print(json.dumps(entry, ensure_ascii=False), file=sys.stderr)

    started = time.time()
    out = Path(args.image).resolve()
    try:
        brief = args.prompt if args.prompt is not None else Path(args.prompt_file).read_text(encoding="utf-8")
        brief = brief.strip()
        if not brief:
            raise GenError("bad_args", "empty prompt")
        refs = [Path(r).resolve() for r in args.ref]
        missing = [str(r) for r in refs if not r.is_file()]
        if missing:
            raise GenError("bad_args", f"reference not found: {', '.join(missing)}")
        size = target_size(parse_aspect(args.aspect))

        cached = None
        if args.cache_dir:
            cached = Path(args.cache_dir) / f"{cache_key(brief, args.aspect, refs)}.png"
            if cached.is_file():
                save_png(cached, out)
                log("cache_hit", path=str(cached))
                thread = "cache"
            else:
                cached_miss = cached
                cached = None
        if not cached:
            attempt, thread = 0, None
            while True:
                try:
                    generated, thread = run_codex(instruction(brief, args.aspect, size, refs), refs,
                                                  args.timeout / 1000, log)
                    break
                except GenError as exc:
                    log("attempt_failed", attempt=attempt, kind=exc.kind, error=str(exc))
                    if exc.kind not in RETRYABLE or attempt >= args.retries:
                        raise
                    time.sleep(args.retry_delay / 1000 * (2 ** attempt))
                    attempt += 1
            save_png(generated, out)
            if args.cache_dir:
                cached_miss.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(out, cached_miss)
        if not is_image(out):
            raise GenError("invalid_image", f"{out} is not a PNG/JPEG/WebP file")
        width, height = image_size(out)
        result = {"status": "ok", "path": str(out), "bytes": out.stat().st_size, "width": width,
                  "height": height, "elapsed_seconds": round(time.time() - started), "thread_id": thread}
        log("ok", **result)
        print(json.dumps(result, ensure_ascii=False))
    except GenError as exc:
        log("error", kind=exc.kind, error=str(exc))
        print(json.dumps({"status": "error", "error_kind": exc.kind, "error": str(exc)}, ensure_ascii=False))
        sys.exit(1)


if __name__ == "__main__":
    main()
