#!/usr/bin/env bash
# Codifica los fotogramas JPG en un MP4 H.264 1920x1080 @30 fps (compatible con Android).
set -euo pipefail
FRAMES=${1:-/tmp/casa3d_frames}
OUT=${2:-video/casa_3d_recorrido.mp4}
mkdir -p "$(dirname "$OUT")"
ffmpeg -y -framerate 30 -i "$FRAMES/f%05d.jpg" -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p -movflags +faststart "$OUT"
