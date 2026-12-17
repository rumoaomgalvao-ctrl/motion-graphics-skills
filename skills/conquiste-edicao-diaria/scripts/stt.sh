#!/usr/bin/env bash
# Transcreve cada cena com timestamps por palavra (ElevenLabs Scribe, credencial
# injetada pelo proxy: a chave enviada é fictícia). Uso: stt.sh <workdir>
set -euo pipefail
W="$1"; mkdir -p "$W/stt"
for f in "$W"/cenas/*.mp4; do
  b=$(basename "$f" .mp4)
  [ -s "$W/stt/$b.json" ] && continue   # idempotente
  ffmpeg -v error -y -i "$f" -vn -ac 1 -ar 16000 "$W/stt/$b.wav"
  curl -sf -X POST https://api.elevenlabs.io/v1/speech-to-text -H "xi-api-key: dummy" \
    -F model_id=scribe_v1 -F language_code=por -F timestamps_granularity=word \
    -F file=@"$W/stt/$b.wav" -o "$W/stt/$b.json" &
done
wait
for j in "$W"/stt/*.json; do
  python3 -c "import json,sys;d=json.load(open(sys.argv[1]));print(sys.argv[1].split('/')[-1],'|',' '.join(f\"{w['text']}@{w['start']:.2f}\" for w in d['words'] if w['type']=='word'))" "$j"
done
