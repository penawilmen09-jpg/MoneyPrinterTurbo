"""Pipeline completo: voz Piper -> audio -> render -> MP4 (30 s + 3 escenas) -> ZIP."""

from __future__ import annotations

import json
import multiprocessing as mp
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import wave
import zipfile
from pathlib import Path

import numpy as np
from loguru import logger
from scipy.signal import resample_poly

from . import art, render, script, sfx
from .character import Arm, Pose, draw
from .script import FPS, SCENE_LEN
from .timeline import Scene1, Scene2, Scene3, W, H
from .tts_piper import SR as VSR

SCENES = {1: Scene1, 2: Scene2, 3: Scene3}
VOICE_URL = "https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_MX/claude/high/es_MX-claude-high"
OUT_SR = 44100

_G = {}


# ------------------------------------------------------------------ voz
def ensure_voice(dest_dir: Path) -> Path:
    dest_dir.mkdir(parents=True, exist_ok=True)
    onnx = dest_dir / "es_MX-claude-high.onnx"
    for ext in (".onnx", ".onnx.json"):
        f = dest_dir / ("es_MX-claude-high" + ext)
        if not f.exists() or f.stat().st_size < 1000:
            logger.info(f"descargando voz Piper {f.name}")
            urllib.request.urlretrieve(VOICE_URL + ext, f)
    return onnx


# ------------------------------------------------------------------ audio
def _wav_write(path: Path, x: np.ndarray, sr: int):
    x = np.clip(x, -1, 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def _wav_read(path: Path):
    with wave.open(str(path), "rb") as w:
        sr = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    return x, sr


SFX_MAP = {
    "sip": sfx.sip, "clink": sfx.clink, "ding": sfx.ding, "sting": sfx.sting, "whoosh": sfx.whoosh,
    "pop": sfx.pop, "boing": sfx.boing, "wah": sfx.sad_trombone, "thud": sfx.thud, "sparkle": sfx.sparkle,
    "rimshot": sfx.rimshot, "mwah": sfx.mwah, "squeak": sfx.squeak, "cry": sfx.cry_wail,
}
SFX_GAIN = 0.55


def build_audio(sds, scenes, workdir: Path):
    total = int(3 * SCENE_LEN * OUT_SR)
    voice = np.zeros(total, dtype=np.float32)
    fxs = np.zeros(total, dtype=np.float32)
    cache = {}
    for sid in (1, 2, 3):
        off = int((sid - 1) * SCENE_LEN * OUT_SR)
        v = resample_poly(sds[sid].voice, OUT_SR // 1, VSR).astype(np.float32)  # 22050 -> 44100
        n = min(len(v), int(SCENE_LEN * OUT_SR))
        voice[off:off + n] += v[:n]
        for name, t, g in scenes[sid].sfx():
            if g <= 0:
                continue
            if name not in cache:
                cache[name] = SFX_MAP[name]().astype(np.float32)
            sfx.place(fxs, cache[name], (sid - 1) * SCENE_LEN + t, g * SFX_GAIN)
    mus = sfx.music(3 * SCENE_LEN).astype(np.float32)
    # ducking: la música baja cuando habla la voz
    env = np.abs(voice)
    k = int(0.06 * OUT_SR)
    env = np.convolve(env, np.ones(k) / k, mode="same")
    env = np.clip(env / (np.percentile(env[env > 0.01], 90) + 1e-6), 0, 1)
    env = np.convolve(env, np.ones(int(0.12 * OUT_SR)) / int(0.12 * OUT_SR), mode="same")
    mus_d = mus * (1 - 0.62 * np.clip(env, 0, 1)) * 0.17
    # sfx también bajan un poco bajo la voz
    fxs_d = fxs * (1 - 0.35 * np.clip(env, 0, 1))
    mix = voice * 0.95 + fxs_d + mus_d
    mix = np.tanh(mix * 1.1) / np.tanh(1.1)  # limitador suave
    raw = workdir / "mix_raw.wav"
    _wav_write(raw, mix, OUT_SR)
    proc = workdir / "mix.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-af",
         "highpass=f=60,acompressor=threshold=0.2:ratio=2.5:attack=8:release=120:makeup=1.4,alimiter=limit=0.93",
         "-ar", str(OUT_SR), "-ac", "1", str(proc)], check=True)
    x, _ = _wav_read(proc)
    stems = {"voz": voice, "efectos": fxs_d, "musica": mus_d}
    return x, stems


# ------------------------------------------------------------------ render
def _worker_init():
    pass


def _render_job(args):
    sid, fi = args
    sc, subs = _G["scenes"][sid], _G["subs"][sid]
    im = render.compose(sc, fi / FPS, fi, subs)
    return im.tobytes()


def _enc_cmd(out_path: Path):
    return [
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-an", "-vf", "scale=out_color_matrix=bt709:out_range=tv:flags=lanczos,format=yuv420p",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-profile:v", "high", "-level", "4.2",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-g", "30", "-bf", "2", str(out_path),
    ]


def render_video(sds, scenes, workdir: Path, only_frames=None, procs=None):
    subs = {sid: script.subtitle_chunks(sds[sid]) for sid in sds}
    _G["scenes"], _G["subs"] = scenes, subs
    ctx = mp.get_context("fork")
    procs = procs or max(2, (os.cpu_count() or 4))
    nfr = int(SCENE_LEN * FPS)
    outs = {}
    t_start = time.time()
    with ctx.Pool(procs, initializer=_worker_init) as pool:
        for sid in (1, 2, 3):
            outp = workdir / f"scene{sid}_video.mp4"
            enc = subprocess.Popen(_enc_cmd(outp), stdin=subprocess.PIPE)
            jobs = [(sid, fi) for fi in range(nfr if only_frames is None else only_frames)]
            for k, data in enumerate(pool.imap(_render_job, jobs, chunksize=2)):
                enc.stdin.write(data)
                if k % 60 == 0:
                    logger.info(f"escena {sid}: fotograma {k}/{len(jobs)}  ({time.time() - t_start:.0f}s)")
            enc.stdin.close()
            enc.wait()
            outs[sid] = outp
    return outs


# ------------------------------------------------------------------ muxing
def _slice_wav(mix, sid, path: Path):
    a = int((sid - 1) * SCENE_LEN * OUT_SR)
    b = int(sid * SCENE_LEN * OUT_SR)
    _wav_write(path, mix[a:b], OUT_SR)


def mux(vid: Path, wav: Path, out: Path):
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(vid), "-i", str(wav), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
         "-ac", "2", "-shortest", "-movflags", "+faststart", str(out)], check=True)


def concat_videos(vids, wav: Path, out: Path, workdir: Path):
    lst = workdir / "concat.txt"
    lst.write_text("".join(f"file '{v.resolve()}'\n" for v in vids))
    tmp = workdir / "full_video.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(tmp)], check=True)
    mux(tmp, wav, out)


# ------------------------------------------------------------------ proyecto editable
def srt_time(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def export_srt(subs_all, path: Path):
    lines, n = [], 1
    for sid in (1, 2, 3):
        off = (sid - 1) * SCENE_LEN
        for a, b, words in subs_all[sid]:
            lines += [str(n), f"{srt_time(a + off)} --> {srt_time(min(b, SCENE_LEN) + off)}", " ".join(w for w, _ in words), ""]
            n += 1
    path.write_text("\n".join(lines), encoding="utf-8")


def export_character_svgs(outdir: Path):
    """Hoja de personaje editable (SVG por capas) con varias expresiones."""
    from .timeline import apply_expr, mini_pose

    outdir.mkdir(parents=True, exist_ok=True)
    poses = {}
    p = Pose(m_smile=0.3)
    poses["01_neutral"] = p
    p = Pose(); apply_expr(p, dict(angry=1.0)); p.m_open = 0.8; p.m_teeth = 0.6; poses["02_indignado"] = p
    p = Pose(); apply_expr(p, dict(smug=1.0, brow_r=1.0)); poses["03_ceja_levantada"] = p
    p = Pose(); apply_expr(p, dict(plead=1.0, worry=1.0)); p.chibi = 0.9; poses["04_suplica_chibi"] = p
    p = Pose(); apply_expr(p, dict(joy=1.0)); p.eye_mode_l = p.eye_mode_r = "arc"; p.m_open = 0.9; p.m_teeth = 1.0; poses["05_risa"] = p
    poses["06_mini_yo_llorando"] = mini_pose(0.4)
    for name, pose in poses.items():
        pose.arm_l = Arm(target=(-170, 470), hand="open", abs_rot=True, rot=-14)
        pose.arm_r = Arm(target=(170, 470), hand="fist", abs_rot=True, rot=-70, watch=True)
        if name.startswith("06"):
            pose.arm_l = pose.arm_r = Arm(visible=False)
        body = draw(pose, "a", True, "all")
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1300" viewBox="0 0 1080 1300">'
               f'<rect width="1080" height="1300" fill="#F2E8F7"/><g transform="translate(540,420) scale(1.1)">{body}</g></svg>')
        (outdir / f"personaje_{name}.svg").write_text(svg, encoding="utf-8")


def make_zip(project_root: Path, out_zip: Path, extras: dict):
    """ZIP editable: código del módulo, script de build, audio por capas, SVG, subtítulos, línea de tiempo."""
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as z:
        base = project_root / "app" / "services" / "anim2d"
        for f in sorted(base.glob("*.py")):
            z.write(f, f"proyecto/app/services/anim2d/{f.name}")
        z.write(project_root / "scripts" / "make_king_drama.py", "proyecto/scripts/make_king_drama.py")
        z.write(project_root / "resource" / "fonts" / "BeVietnamPro-Bold.ttf", "proyecto/resource/fonts/BeVietnamPro-Bold.ttf")
        for arc, path in extras.items():
            z.write(path, f"proyecto/{arc}")
