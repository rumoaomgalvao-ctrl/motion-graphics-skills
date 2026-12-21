#!/usr/bin/env bash
# Folha de layout: 1 frame/s da base com linhas da área segura (ciano y=220,
# amarelo y=1250, vermelho y=1560, cruz central). Uso: layout_sheet.sh <workdir>
set -euo pipefail
W="$1"; mkdir -p "$W/layout"
for f in "$W"/base/*.mp4; do
  b=$(basename "$f" .mp4)
  ffmpeg -v error -y -i "$f" -vf "fps=1,drawbox=y=220:w=iw:h=4:color=cyan@0.9:t=fill,drawbox=y=1250:w=iw:h=4:color=yellow@0.9:t=fill,drawbox=y=1560:w=iw:h=4:color=red@0.9:t=fill,drawbox=x=540:w=3:h=ih:color=white@0.5:t=fill,drawbox=y=960:w=iw:h=3:color=white@0.5:t=fill,scale=216:-1,drawtext=text='%{pts\:hms}':fontcolor=yellow:fontsize=18:x=4:y=4:box=1:boxcolor=black,tile=8x2" -frames:v 1 "$W/layout/$b.jpg"
done
