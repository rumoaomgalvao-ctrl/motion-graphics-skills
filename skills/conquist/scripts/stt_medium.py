import sys, json, subprocess, numpy as np
from faster_whisper import WhisperModel
m = WhisperModel('medium', device='cpu', compute_type='int8')
for src, out in zip(sys.argv[1::2], sys.argv[2::2]):
    raw = subprocess.run(['ffmpeg','-v','error','-i',src,'-ac','1','-ar','16000','-f','f32le','-'],capture_output=True).stdout
    a = np.frombuffer(raw, np.float32)
    segs, info = m.transcribe(a, language='pt', word_timestamps=True, vad_filter=False, beam_size=5)
    words = []
    for s in segs:
        for w in s.words:
            words.append({'text': w.word.strip(), 'start': round(w.start,3), 'end': round(w.end,3)})
    json.dump({'words': words}, open(out,'w'), ensure_ascii=False, indent=0)
    print(out, len(words), ' '.join(w['text'] for w in words))
