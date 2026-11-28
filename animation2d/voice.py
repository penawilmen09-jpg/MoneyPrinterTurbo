"""Síntesis de voz 100% local (Piper, voz masculina es_MX) ajustada a la ventana de cada línea."""
import json, subprocess, sys, wave
from pathlib import Path
import numpy as np
from script import LINES, TOTAL

HERE = Path(__file__).parent
B = HERE / "build"; B.mkdir(exist_ok=True)
MODEL = HERE / "assets/voices/es_MX-claude-high.onnx"
SR = 44100

def run(cmd, **kw):
    subprocess.run(cmd, check=True, **kw)

def read(path):
    out = subprocess.run(["ffmpeg","-v","error","-i",str(path),"-f","f32le","-ac","1","-ar",str(SR),"-"],capture_output=True,check=True).stdout
    return np.frombuffer(out, np.float32).copy()

def trim(x, thr=0.012):
    idx = np.where(np.abs(x) > thr)[0]
    if len(idx) == 0: return x
    a = max(0, idx[0]-int(0.02*SR)); b = min(len(x), idx[-1]+int(0.06*SR))
    return x[a:b]

def main():
    timeline = np.zeros(int(TOTAL*SR), np.float32)
    info = []
    for L in LINES:
        raw = B / f"line{L['id']:02d}.wav"
        run([sys.executable,"-m","piper","-m",str(MODEL),"-f",str(raw),"--length-scale","0.95","--sentence-silence","0.15"],
            input=L["say"].encode(), capture_output=True)
        x = trim(read(raw))
        win = L["t1"]-L["t0"]
        dur = len(x)/SR
        tempo = 1.0
        if dur > win*1.02:
            tempo = min(1.4, dur/win)
        # tempo con ffmpeg (conserva el tono)
        if tempo > 1.01:
            tmpin = B/f"in{L['id']:02d}.wav"; 
            with wave.open(str(tmpin),"wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
                w.writeframes((np.clip(x,-1,1)*32767).astype("<i2").tobytes())
            x = read_af(tmpin, f"atempo={tempo:.4f}")
        s = int(L["t0"]*SR)
        e = min(len(timeline), s+len(x))
        timeline[s:e] += x[:e-s]
        info.append(dict(id=L["id"], start=L["t0"], end=L["t0"]+len(x)/SR, who=L["who"], tempo=round(tempo,3)))
        print(L["id"], f"win={win:.2f} out={len(x)/SR:.2f} tempo={tempo:.2f}")
    # acabado de voz: realce suave + normalización
    out = B/"voice_raw.wav"
    with wave.open(str(out),"wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(timeline,-1,1)*32767).astype("<i2").tobytes())
    run(["ffmpeg","-v","error","-y","-i",str(out),"-af",
         "highpass=f=70,equalizer=f=3000:t=q:w=1:g=2,acompressor=threshold=-20dB:ratio=3:attack=5:release=80,loudnorm=I=-15:TP=-1.5:LRA=7",
         "-ar",str(SR),str(B/"voice.wav")])
    json.dump(info, open(B/"voice_lines.json","w"), indent=1)

def read_af(path, af):
    out = subprocess.run(["ffmpeg","-v","error","-i",str(path),"-af",af,"-f","f32le","-ac","1","-ar",str(SR),"-"],capture_output=True,check=True).stdout
    return np.frombuffer(out, np.float32).copy()

if __name__ == "__main__":
    main()
