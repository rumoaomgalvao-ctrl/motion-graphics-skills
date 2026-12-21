#!/bin/bash
# cópia de entrega <= 7 MB (2 passes, áudio copiado) + folha de contato a cada 2 s. uso: entrega_tc.sh <workdir> <nome sem .mp4>
cd "$1"; f="finais/$2.mp4"; mkdir -p finais-drive chk; o="finais-drive/$2.mp4"; [ -e "$o" ] && { echo existe; exit 1; }
d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f"); br=$(python3 -c "print(int(6.85*1048576*8/$d/1000-200))")
p="tmp_pass_$2"; ffmpeg -v error -y -i "$f" -an -c:v libx264 -threads 2 -preset slow -b:v ${br}k -pass 1 -passlogfile $p -f null - && ffmpeg -v error -n -i "$f" -c:v libx264 -threads 2 -profile:v high -level 4.1 -pix_fmt yuv420p -preset slow -b:v ${br}k -pass 2 -passlogfile $p -c:a copy -movflags +faststart "$o"; rm -f $p*
ffmpeg -v error -y -i "$o" -vf "select='not(mod(n,60))',scale=270:480,tile=7x3" -vsync 0 -frames:v 1 "chk/contato_$2.jpg"
ls -l "$o"; ffmpeg -hide_banner -i "$o" -af ebur128=peak=true,silencedetect=noise=-45dB:d=0.6 -f null - 2>&1 | grep -E "silence_|I:  |Peak:|Stream.*(Video|Audio)|Duration" | head -14
