"""Orquestador: voz -> audio -> render paralelo -> concatenado -> mux -> video_2d_final.mp4"""
import subprocess, sys, time
from multiprocessing import Pool
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
B = HERE / "build"
ROOT = HERE.parent


def main():
    import render
    from script import TOTAL
    if not (B / "voice.wav").exists():
        import voice; voice.main()
    import audio; audio.main()
    nf = int(round(TOTAL * render.FPS))
    step = 60
    jobs = []
    (B / "seg").mkdir(exist_ok=True)
    for i, a in enumerate(range(0, nf, step)):
        jobs.append((a, min(nf, a + step), B / "seg" / f"seg_{i:03d}.mp4"))
    t0 = time.time()
    with Pool(4) as p:
        for k, out in enumerate(p.imap(render.render_range, jobs)):
            print(f"[{k+1}/{len(jobs)}] {out.name}  {time.time()-t0:.0f}s", flush=True)
    lst = B / "seg" / "list.txt"
    lst.write_text("".join(f"file '{j[2].name}'\n" for j in jobs))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(B / "video_only.mp4")], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(B / "video_only.mp4"), "-i", str(B / "audio_mix.wav"),
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(ROOT / "video_2d_final.mp4")], check=True)
    print("OK", ROOT / "video_2d_final.mp4")


if __name__ == "__main__":
    main()
