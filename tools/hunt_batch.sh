#!/usr/bin/env bash
# Hunt trait-icon clips -> menu videos (recipe of tests/test_idle_vivant_20min.mp4, idle = real loop):
#   the animation alone (cut before the "Traits" card) + a living idle (~20 min)
#   sound: original audio, reverb tail, slowed bridge, then a drone made from the clip itself.
# Private use only. Resumable: finished videos are skipped.
# Usage: bash tools/hunt_batch.sh [only_id]
set -u
ROOT="E:/FDM/AI Projects/Claude/Projects/Nirn's Main Menu"
SRC="${SRC:-E:/FDM/Hitomi/hitomi_downloaded_youtube/[Playlist] Hunt： Showdown}"
OUT="${OUT:-$ROOT/output/hunt}"; mkdir -p "$OUT"
export PYTHONPATH="E:/FDM/AI Projects/Claude/outils/pylibs"
cd "$ROOT"
ffmpeg(){ command ffmpeg -nostdin "$@"; }

# id | youtube id | name | cut (s, end of the animation; 0 = whole clip)
LIST="
01|aQiG8x0tG4I|hundred_hands|12.50
02|0WiYX7A0EP4|icone_12|0
03|g8Lo62uZqYY|vulture|14.80
04|bxHipl57DAI|adrenaline|17.95
05|GdCp0_GjcGk|assailant|19.50
06|nVrp-vx_bqg|beastface|16.90
07|ozsloh-TVas|berserker|13.50
08|_Lv97Vd2Zl4|corpse_seer|12.50
09|B4h4TyhK-7Q|death_cheat|19.50
10|ayV22TkV7xw|determination|11.60
11|GcfNx8klyI0|ghoul|11.50
12|HkSH5jfU6ok|greyhound|14.60
13|pgDitHLqbyg|remedy|14.50
14|nYZgys7fUTY|resilience|14.70
15|l92snbO_GvQ|salveskin|9.95
16|SOlnCYpBpF0|shadow|13.40
17|W1a5lNqX2eU|shadow_leap|12.50
18|msR6h7PqEDQ|siphon|13.50
19|ZtlV81SumCw|witness|11.65
"
IDLE=300    # seconds of idle; Main Menu Video restarts the file after that

echo "$LIST" | while IFS='|' read -r id yt name cut; do
  [ -z "$id" ] && continue
  [ -n "${1:-}" ] && [ "$1" != "$id" ] && continue
  final="$OUT/hunt_${id}_${name}.mp4"
  if [ -f "$final" ]; then echo "[$id] deja fait"; continue; fi
  f=$(ls "$SRC"/*"$yt"*.mp4 2>/dev/null | head -1)
  [ -z "$f" ] && { echo "[$id] source introuvable"; continue; }
  B="$ROOT/build/hunt/$id"; mkdir -p "$B"
  echo "[$id] $name : debut $(date +%H:%M:%S)"
  if [ "$cut" = "0" ]; then cut=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f"); fi
  N=$(awk "BEGIN{print int($cut*30)}")
  # The idle is the animation's own last WIN frames turned into a seamless loop:
  # its last XF frames cross-fade into its first ones. The intro stops XF frames early,
  # so it runs straight into the loop with no jump.
  WIN=150; XF=36; NI=$((N-XF)); A0=$((N-WIN)); LOOPF=$((WIN-XF))
  D=$(awk "BEGIN{printf \"%.3f\", $NI/30}")
  X264="-c:v libx264 -preset medium -pix_fmt yuv420p -profile:v high -level 4.1"

  # 1. animation, frame-exact
  ffmpeg -v error -y -i "$f" -an -vf "fps=30,format=yuv420p" -frames:v $NI $X264 -crf 18 -g 60 "$B/intro.mp4" || continue

  # 2. living idle: loop of the real animation
  ffmpeg -v error -y -i "$f" -an -filter_complex \
    "[0]fps=30,format=yuv420p,trim=start_frame=$A0:end_frame=$N,setpts=N/30/TB,split=3[s1][s2][s3];\
[s1]trim=start_frame=0:end_frame=$XF,setpts=N/30/TB[head];\
[s2]trim=start_frame=$LOOPF:end_frame=$WIN,setpts=N/30/TB[end];\
[s3]trim=start_frame=$XF:end_frame=$LOOPF,setpts=N/30/TB[mid];\
[head][end]blend=all_expr='A*(N/$XF)+B*(1-N/$XF)'[x];[x][mid]concat=n=2:v=1:a=0[v]" \
    -map "[v]" $X264 -crf 21 -g $LOOPF "$B/loop.mp4" || continue
  REP=$(( (IDLE*30 + LOOPF - 1) / LOOPF ))
  { echo "file 'intro.mp4'"; for i in $(seq $REP); do echo "file 'loop.mp4'"; done; } > "$B/list.txt"
  ffmpeg -v error -y -f concat -safe 0 -i "$B/list.txt" -c copy "$B/video.mp4" || continue
  TOT=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$B/video.mp4")

  # 3. sound
  ffmpeg -v error -y -i "$f" -vn -ac 2 -ar 48000 -t $D "$B/intro_audio.wav"
  ffmpeg -v error -y -ss 1.5 -t 4 -i "$f" -vn -af "aresample=48000,atempo=0.5,atempo=0.5,atempo=0.5,lowpass=f=1600,highpass=f=40,aecho=0.8:0.85:400|900|1700:0.5|0.35|0.25,lowpass=f=1400,dynaudnorm=f=500:g=31,volume=-14dB" "$B/drone_raw.wav"
  ffmpeg -v error -y -i "$B/drone_raw.wav" -filter_complex "[0]atrim=0:24,asetpts=N/SR/TB[a];[0]atrim=24:30,asetpts=N/SR/TB,afade=t=out:d=6:curve=qsin[t];[a]atrim=0:6,asetpts=N/SR/TB,afade=t=in:d=6:curve=qsin[h];[h][t]amix=inputs=2:normalize=0[x];[a]atrim=6:24,asetpts=N/SR/TB[r];[x][r]concat=n=2:v=0:a=1" "$B/drone_loop.wav"
  T0=$(awk "BEGIN{print $D-3}"); BR=$(awk "BEGIN{print $D-0.72}"); FO=$(awk "BEGIN{print $D-0.62}")
  ms(){ awk "BEGIN{print int(($1)*1000)}"; }
  ffmpeg -v error -y -i "$B/intro_audio.wav" -af "atrim=$T0,asetpts=N/SR/TB,apad=pad_dur=9,aecho=0.9:0.9:180|370|610|900|1300:0.55|0.45|0.38|0.3|0.22,aecho=0.8:0.8:1700|2600:0.35|0.25,lowpass=f=2600,afade=t=in:d=1.5,afade=t=out:st=4:d=8:curve=exp" "$B/tail.wav"
  ffmpeg -v error -y -i "$B/intro_audio.wav" -af "atrim=$BR:$D,asetpts=N/SR/TB,atempo=0.5,atempo=0.5,atempo=0.5,aecho=0.85:0.8:300|800|1500:0.45|0.35|0.25,lowpass=f=3200,afade=t=in:d=0.6,afade=t=out:st=1.5:d=6.5:curve=qsin" "$B/bridge.wav"
  TD=$(ms "$D-3"); BD=$(ms "$D-0.5"); DD=$(ms "$D-5")
  ffmpeg -v error -y -i "$B/intro_audio.wav" -i "$B/tail.wav" -i "$B/bridge.wav" -stream_loop 60 -i "$B/drone_loop.wav" -filter_complex \
    "[0]afade=t=out:st=$FO:d=0.62[dry];[1]volume=4dB,adelay=$TD|$TD[t];[2]volume=6dB,adelay=$BD|$BD[b];[3]volume=7dB,afade=t=in:d=8:curve=qsin,adelay=$DD|$DD[d];[dry][t][b][d]amix=inputs=4:normalize=0:duration=longest,atrim=0:$TOT,alimiter=limit=0.95" \
    -c:a aac -b:a 160k "$B/soundtrack.m4a" || continue

  # 4. mux, verify the first minute decodes, publish
  ffmpeg -v error -y -i "$B/video.mp4" -i "$B/soundtrack.m4a" -map 0:v -map 1:a -c copy -shortest -movflags +faststart "$B/final.mp4" &&
  ffmpeg -v error -t 60 -i "$B/final.mp4" -f null - &&
  mv -f "$B/final.mp4" "$final" && rm -f "$B/video.mp4" "$B"/*.wav &&
  echo "[$id] OK $(date +%H:%M:%S) $(( $(stat -c %s "$final") / 1000000 )) Mo, animation ${D}s"
done
echo FIN
