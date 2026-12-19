"""Shot-based music-video remaster: split a finished video into shots, fix each shot, rebuild.

The picture is the only thing that changes. The soundtrack is stream-copied from the source
untouched, and every shot keeps its exact frame count, so the rebuilt video stays in sync.

Per shot, from measured stats (not guesses):
- tone: lifted blacks pulled back to video black, contrast stretched toward a target, with a
  soft highlight knee and hard caps so night scenes stay night scenes;
- saturation: a small lift for washed-out shots, none for monochrome ones;
- flash frames: shots of 1-4 frames that are near-white get dimmed to a soft flash;
- strobes: runs of very short shots (photosensitive risk) are temporally averaged and capped;
- pillarbox: shots whose picture is narrower than the frame get a blurred fill;
- clean-up: light denoise, deband, Lanczos upscale to the delivery size, gentle CAS sharpen.

Pure planning functions are importable without FFmpeg; `render` shells out to FFmpeg.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from dataclasses import asdict, dataclass, field
from itertools import pairwise
from pathlib import Path
from statistics import median

FLASH_MAX_FRAMES = 4
FLASH_Y = 175.0
STROBE_SHOT_S = 0.4
STROBE_MIN_SHOTS = 4
PILLAR_FRAC = 0.92
GAIN_MAX = 1.6
LIFT_TARGET_HIGH = 170.0


@dataclass
class Shot:
    index: int
    start: int  # first frame (inclusive)
    end: int  # last frame (exclusive)
    y_low: float = 16.0
    y_high: float = 200.0
    y_avg: float = 100.0
    sat: float = 20.0
    content_w: int | None = None
    kind: str = "normal"  # normal | flash | strobe
    tone: dict = field(default_factory=dict)
    out_start: int | None = None  # output range after beat snapping (defaults to start/end)
    out_end: int | None = None

    @property
    def frames(self) -> int:
        return self.end - self.start

    @property
    def out_frames(self) -> int:
        return (self.out_end if self.out_end is not None else self.end) - (
            self.out_start if self.out_start is not None else self.start)

    def source_span(self) -> tuple[int, int, int, int]:
        """(first, end, hold_before, hold_after): which source frames fill the output range.

        Frames inside both ranges play at their own time, so burned-in lyrics stay on the
        sung word. Where a cut moved earlier or later onto the beat, the first or last
        frame is held for the gap instead of retiming the shot. A short flash or
        transition moves whole, so it is never cut down to a held frame.
        """
        oa = self.start if self.out_start is None else self.out_start
        ob = self.end if self.out_end is None else self.out_end
        if ob - oa == self.frames and self.frames <= FLASH_MAX_FRAMES:
            return self.start, self.end, 0, 0
        a, b = max(self.start, oa), min(self.end, ob)
        if b <= a:  # no overlap left: hold the nearest source frame
            a = b = self.start if ob <= self.start else self.end - 1
            b = a + 1
            return a, b, 0, ob - oa - 1
        return a, b, a - oa, ob - b


def shots_from_cuts(cuts_s: list[float], fps: float, total_frames: int) -> list[Shot]:
    """Cut times (seconds) to contiguous frame ranges covering every frame exactly once."""
    edges = sorted({round(t * fps) for t in cuts_s if 0 < round(t * fps) < total_frames})
    bounds = [0, *edges, total_frames]
    return [Shot(i, a, b) for i, (a, b) in enumerate(pairwise(bounds)) if b > a]


def attach_stats(shots: list[Shot], samples: list[dict], fps: float) -> None:
    """Median per-shot luma/sat from time samples; shots with no sample use the nearest one."""
    for s in shots:
        t0, t1 = s.start / fps, s.end / fps
        inside = [x for x in samples if t0 <= x["t"] < t1]
        if not inside and samples:
            mid = (t0 + t1) / 2
            inside = [min(samples, key=lambda x: abs(x["t"] - mid))]
        if inside:
            s.y_low = median(x["YLOW"] for x in inside)
            s.y_high = median(x["YHIGH"] for x in inside)
            s.y_avg = median(x["YAVG"] for x in inside)
            s.sat = median(x["SATAVG"] for x in inside)


def classify(shots: list[Shot], fps: float) -> None:
    """Mark flash frames and strobe runs."""
    short = [s.frames / fps < STROBE_SHOT_S for s in shots]
    i = 0
    while i < len(shots):
        j = i
        while j < len(shots) and short[j]:
            j += 1
        if j - i >= STROBE_MIN_SHOTS:
            for k in range(i, j):
                shots[k].kind = "strobe"
            i = j
        else:
            i += 1
    for i, s in enumerate(shots):
        if s.kind != "normal" or s.frames > FLASH_MAX_FRAMES:
            continue
        nb = [shots[k].y_avg for k in (i - 1, i + 1) if 0 <= k < len(shots)]
        if s.y_avg >= FLASH_Y or (nb and s.y_avg >= 1.6 * max(nb) and s.y_avg >= 90):
            s.kind = "flash"


def tone_for(s: Shot, mono: bool = False) -> dict:
    """Black point, gain and saturation for one shot. Conservative by construction."""
    black = max(16.0, min(s.y_low * 0.8, 40.0))  # pull lifted blacks down, never below video black
    span = max(s.y_high - black, 8.0)
    want = min(max(s.y_high * 1.2, 60.0), LIFT_TARGET_HIGH)
    gain = max(1.0, min(GAIN_MAX, (want - 16.0) / span))
    sat = 1.0 if mono or s.sat < 2.0 else max(1.0, min(1.25, 1.0 + (14.0 - s.sat) / 40.0))
    return {"black": round(black, 2), "gain": round(gain, 3), "sat": round(sat, 3)}


def inherit_short_tone(shots: list[Shot], fps: float) -> None:
    """Shots shorter than STROBE_SHOT_S keep the previous shot's grade.

    Grading a transition or a fast-cut run shot by shot can brighten a bright frame while
    its neighbours are darkened, so the jumps get bigger than in the source. Carrying the
    previous grade through keeps the source's relative brightness.
    """
    for i, s in enumerate(shots):
        if i and s.kind == "normal" and s.frames / fps < STROBE_SHOT_S:
            s.tone = dict(shots[i - 1].tone)


def snap_to_beats(shots: list[Shot], beats_s: list[float], fps: float, *, max_frac: float = 0.45,
                  min_frames: int = 6, pair_gap: int = 5) -> int:
    """Move cuts onto the nearest beat. Total length is unchanged: one side of each moved cut is
    trimmed, the other held slightly longer. Cuts a few frames apart (flash sandwiches) move together.
    Strobe runs are left alone. Returns the number of cuts moved."""
    if len(beats_s) < 2 or len(shots) < 2:
        return 0
    beat_f = sorted(round(b * fps) for b in beats_s)
    period = (beat_f[-1] - beat_f[0]) / (len(beat_f) - 1)
    bounds = [s.start for s in shots] + [shots[-1].end]
    new = list(bounds)
    moved, last_delta, last_orig = 0, 0, -10**9
    for i in range(1, len(bounds) - 1):
        a, b = shots[i - 1], shots[i]
        e = bounds[i]
        if a.kind == "strobe" or b.kind == "strobe":
            last_orig = e
            last_delta = 0
            continue
        if e - last_orig <= pair_gap:
            delta = last_delta
        else:
            nearest = min(beat_f, key=lambda f: abs(f - e))
            delta = nearest - e if abs(nearest - e) <= max_frac * period else 0
        cand = e + delta
        left = cand - new[i - 1]
        right_len = bounds[i + 1] - cand
        if delta and (left < min(min_frames, a.frames) or right_len < min(min_frames, b.frames)
                      or left < 0.5 * a.frames or right_len < 0.5 * b.frames):
            delta, cand = 0, e
        new[i] = cand
        moved += delta != 0
        last_delta, last_orig = delta, e
    for k, s in enumerate(shots):
        s.out_start, s.out_end = new[k], new[k + 1]
    return moved


def merge_runs(shots: list[Shot]) -> list[Shot]:
    """Contiguous strobe shots render as one segment (temporal averaging needs neighbours)."""
    out: list[Shot] = []
    for s in shots:
        if out and s.kind == "strobe" and out[-1].kind == "strobe":
            out[-1].end = s.end
        else:
            out.append(Shot(**{**asdict(s), "tone": dict(s.tone)}))
    for i, s in enumerate(out):
        s.index = i
    return out


def tone_expr(t: dict) -> str:
    b, g = t["black"], t["gain"]
    o = f"(16+(val-{b})*{g})"
    knee = f"if(lt({o},205),{o},205+({o}-205)/(1+({o}-205)/30))"
    # Above the knee a pixel never ends up brighter than in the source, so a white-out or
    # flash inside a lifted shot is not made harsher than the original edit.
    return f"clip(if(lt({o},205),{o},min({knee},max(val,205))),16,235)"


def chroma_expr(t: dict) -> str:
    return f"clip(128+(val-128)*{t['sat']},16,240)"


def shot_filter(s: Shot, src_w: int, src_h: int, out_w: int, out_h: int, *, upscale: bool) -> str:
    """FFmpeg filtergraph (single in, single out) for one shot."""
    t = s.tone
    pre = ["hqdn3d=1.5:1.5:3:3"] if upscale else []
    pre.append(f"lutyuv=y='{tone_expr(t)}':u='{chroma_expr(t)}':v='{chroma_expr(t)}'")
    if s.kind == "flash":
        pre.append("lutyuv=y='16+(val-16)*0.55':u='128+(val-128)*0.8':v='128+(val-128)*0.8'")  # full-white flash -> soft flash
    if s.kind == "strobe":
        pre += ["tmix=frames=5", "lutyuv=y='if(lt(val,170),val,170+(val-170)*0.3)'"]
    pre.append("deband=1thr=0.015:2thr=0.015:3thr=0.015:range=16:blur=1")
    chain = ",".join(pre)
    post = f"cas=strength={0.45 if upscale else 0.25},format=yuv420p"
    if s.content_w and s.content_w < PILLAR_FRAC * src_w:
        x = (src_w - s.content_w) // 2
        return (f"{chain},crop={s.content_w}:{src_h}:{x}:0,split[f][b];"
                f"[b]scale={out_w}:{out_h}:force_original_aspect_ratio=increase,crop={out_w}:{out_h},"
                f"gblur=sigma=40,lutyuv=y='16+(val-16)*0.45'[bg];"
                f"[f]scale=-2:{out_h}:flags=lanczos[fg];[bg][fg]overlay=(W-w)/2:0,{post}")
    return f"{chain},scale={out_w}:{out_h}:flags=lanczos,{post}"


def plan(diag: dict, fps: float, total_frames: int, mono: bool = False) -> list[Shot]:
    shots = shots_from_cuts(diag["cuts"], fps, total_frames)
    attach_stats(shots, diag["samples"], fps)
    classify(shots, fps)
    for s in shots:
        s.tone = tone_for(s, mono)
    return merge_runs(shots)


# ---------------------------------------------------------------- FFmpeg side
def probe(path: Path) -> dict:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets",
         "-show_entries", "stream=width,height,r_frame_rate,nb_read_packets", "-of", "json", str(path)],
        capture_output=True, text=True, check=True).stdout
    st = json.loads(out)["streams"][0]
    n, d = st["r_frame_rate"].split("/")
    return {"w": st["width"], "h": st["height"], "fps": int(n) / int(d), "frames": int(st["nb_read_packets"])}


def frame_luma(path: Path, s: Shot, fps: float) -> float:
    """Mean luma over the frames of a short shot (sampling misses single flash frames)."""
    log = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-ss", f"{max(0.0, (s.start - 0.3) / fps):.6f}",
                          "-i", str(path), "-an", "-frames:v", str(s.frames), "-vf",
                          f"trim=end_frame={s.frames},signalstats,metadata=print:key=lavfi.signalstats.YAVG",
                          "-f", "null", "-"],
                         capture_output=True, text=True, check=False).stderr
    # -frames:v alone lets the filter graph run ahead and print stats for later frames;
    # trim alone makes ffmpeg decode (and queue) the rest of the file. Use both.
    vals = [float(v) for v in re.findall(r"YAVG=([\d.]+)", log)][:s.frames]
    return sum(vals) / len(vals) if vals else s.y_avg


def content_width(path: Path, s: Shot, fps: float) -> int | None:
    t = (s.start + s.frames / 2) / fps
    log = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-ss", f"{t:.3f}", "-i", str(path), "-frames:v", "5",
                          "-vf", "cropdetect=limit=20:round=2:reset=0", "-f", "null", "-"],
                         capture_output=True, text=True, check=False).stderr
    m = re.findall(r"crop=(\d+):(\d+):(\d+):(\d+)", log)
    return int(m[-1][0]) if m else None


ENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
       "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]


def render(src: Path, diag: dict, out: Path, *, out_size: tuple[int, int], fps_out: float | None = None,
           mono: bool = False, pillar_fill: bool = False, beats: list[float] | None = None,
           workdir: Path | None = None) -> dict:
    if out.exists():
        raise FileExistsError(out)
    info = probe(src)
    fps = info["fps"]
    shots = shots_from_cuts(diag["cuts"], fps, info["frames"])
    attach_stats(shots, diag["samples"], fps)
    for s in shots:
        if s.frames <= FLASH_MAX_FRAMES:
            s.y_avg = frame_luma(src, s, fps)
    classify(shots, fps)
    for s in shots:
        s.tone = tone_for(s, mono)
    inherit_short_tone(shots, fps)
    shots = merge_runs(shots)
    snapped = snap_to_beats(shots, beats, fps) if beats else 0
    if pillar_fill:
        for s in shots:
            if s.kind == "normal":
                s.content_w = content_width(src, s, fps)
    work = workdir or out.with_suffix(".shots")
    work.mkdir(parents=True, exist_ok=True)
    ow, oh = out_size
    upscale = oh > info["h"] or ow > info["w"]
    listing = []
    for s in shots:
        seg = work / f"shot_{s.index:04d}.mkv"
        listing.append(f"file '{seg.name}'")
        if seg.exists():
            continue
        vf = shot_filter(s, info["w"], info["h"], ow, oh, upscale=upscale)
        sa, sb, hold_a, hold_b = s.source_span()
        n_out = s.out_frames
        if hold_a or hold_b:  # cut moved onto the beat: hold the edge frame, keep the rest in sync
            vf = f"trim=end_frame={sb - sa},tpad=start={hold_a}:stop={hold_b}:start_mode=clone:stop_mode=clone," + vf
        if fps_out:
            vf += f",framerate=fps={fps_out}"
        tmp = seg.with_suffix(".tmp.mkv")
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{max(0.0, (sa - 0.3) / fps):.6f}", "-i", str(src),
                        "-frames:v", str(n_out if not fps_out else round(n_out * fps_out / fps)),
                        "-filter_complex", f"[0:v]{vf}", "-an", *ENC, "-r", str(fps_out or fps), str(tmp)], check=True)
        tmp.rename(seg)
    (work / "list.txt").write_text("\n".join(listing) + "\n")
    (work / "plan.json").write_text(json.dumps([asdict(s) for s in shots], indent=1))
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "concat", "-safe", "0", "-i", str(work / "list.txt"),
                    "-i", str(src), "-map", "0:v:0", "-map", "1:a:0?", "-c", "copy", "-movflags", "+faststart", str(out)], check=True)
    got = probe(out)
    want = info["frames"] if not fps_out else round(info["frames"] * fps_out / fps)
    return {"out": str(out), "shots": len(shots), "frames": got["frames"], "expected_frames": want,
            "kinds": {k: sum(1 for s in shots if s.kind == k) for k in ("normal", "flash", "strobe")},
            "cuts_snapped_to_beat": snapped, "pillar_filled": sum(1 for s in shots if s.content_w and s.content_w < PILLAR_FRAC * info["w"])}


def cleanup(work: Path) -> None:
    shutil.rmtree(work, ignore_errors=True)
