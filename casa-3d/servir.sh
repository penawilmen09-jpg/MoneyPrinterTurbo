#!/usr/bin/env bash
# Sirve la versión interactiva en tu red local. Abre http://<IP-de-tu-PC>:8080 en el navegador del Android.
cd "$(dirname "$0")/web" && echo "→ http://localhost:8080   (en el móvil usa la IP de este equipo)" && python3 -m http.server 8080
