#!/bin/bash
# Baixa vídeos do Pexels e monta uma folha com 4 quadros de cada, para olhar antes de usar.
# Uso: echo "7593914/7593914-hd_1080_1920_24fps 4008669/4008669-hd_1080_2048_25fps" | pexels.sh pasta-apoio
set -u; export PATH="$HOME/.local/bin:$PATH"; D="${1:?diga a pasta de apoio}"; mkdir -p "$D"; T=$(mktemp -d); L=$(tr ' ' '\n' | grep -E '^[0-9]+/[A-Za-z0-9_-]+$')
[ -n "$L" ] || { echo "nada para baixar"; exit 2; }
echo "$L" | xargs -P4 -I{} sh -c 'u={}; curl -sfL --max-time 120 -o "'"$D"'/px-${u%%/*}.mp4" "https://videos.pexels.com/video-files/$u.mp4" || echo "FALHOU $u"'
for u in $L; do i=${u%%/*}; f="$D/px-$i.mp4"; d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f" 2>/dev/null) || { echo "FALHOU $i"; continue; }
for q in 1 2 3 4; do t=$(awk -v d="$d" -v q="$q" 'BEGIN{printf "%.2f", d*(q-0.6)/4}'); ffmpeg -v error -y -ss "$t" -i "$f" -frames:v 1 -vf "scale=180:320:force_original_aspect_ratio=increase,crop=180:320" "$T/q$q.png" </dev/null; done
ffmpeg -v error -y -i "$T/q1.png" -i "$T/q2.png" -i "$T/q3.png" -i "$T/q4.png" -filter_complex hstack=4 "$T/px-$i.png" </dev/null; echo "px-$i.mp4 ${d%.*}s"; done
python3 - "$T" "$D/folha-pexels.jpg" <<'P'
import sys,glob
from PIL import Image,ImageDraw
fs=sorted(glob.glob(sys.argv[1]+'/px-*.png')); n=3; im=Image.new('RGB',(730*n,340*((len(fs)+n-1)//n))); d=ImageDraw.Draw(im)
for i,f in enumerate(fs): im.paste(Image.open(f).convert('RGB'),(i%n*730,i//n*340+18)); d.text((i%n*730+4,i//n*340+4),f.split('/')[-1][:-4],fill='yellow')
im.save(sys.argv[2],quality=88); print('folha:',sys.argv[2])
P
