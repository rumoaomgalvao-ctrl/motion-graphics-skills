#!/usr/bin/env bash
# Cópias de entrega para o Drive (limite do conector ~7 MB por arquivo).
# 2-pass com alvo de 6.5 MiB, áudio copiado do master sem recodificar.
# Uso: drive_copy.sh <workdir> [id ...]   (aceita *_final.mp4 e versões *_final_vN.mp4)
set -euo pipefail
W="$1"; shift || true
mkdir -p "$W/finais-drive" "$W/.passlog"
ALVO_MIB=6.5; AUDIO_K=192
for f in "$W"/finais/*_final.mp4 "$W"/finais/*_final_v[0-9]*.mp4; do
  [ -f "$f" ] || continue
  nome=$(basename "$f"); id=${nome%%_final*}
  if [ $# -gt 0 ] && ! printf '%s\n' "$@" | grep -qx "$id"; then continue; fi
  out="$W/finais-drive/$nome"
  if [ -f "$out" ] && [ "$out" -nt "$f" ]; then echo "ok (já existe) $id"; continue; fi
  dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f")
  vb=$(python3 -c "print(int($ALVO_MIB*1048576*8/$dur/1000-$AUDIO_K))")
  log="$W/.passlog/$id"
  ffmpeg -v error -y -i "$f" -c:v libx264 -b:v ${vb}k -pass 1 -passlogfile "$log" -preset slow -profile:v high -pix_fmt yuv420p -an -f mp4 /dev/null
  ffmpeg -v error -y -i "$f" -c:v libx264 -b:v ${vb}k -pass 2 -passlogfile "$log" -preset slow -profile:v high -pix_fmt yuv420p -c:a copy -movflags +faststart "$out"
  sz=$(stat -c %s "$out")
  [ "$sz" -lt 7000000 ] || { echo "ERRO $id ainda tem $sz bytes" >&2; exit 1; }
  echo "ok $id ${vb}k $sz bytes"
done
