"""Os quadros do painel no tablet (web_rec.py, render.sh webtab) num clipe:
cada quadro do screencast fica na tela ate o proximo, a 30 quadros por
segundo, em 820x1180 sem perda. As marcas do roteiro (events.txt) vao para
o .marks ao lado, em segundos do clipe, para escrever o BODY do episodio.

    python3 /t/web_clip.py /v/webtab/30 /v/clips/ep30_web.mkv
"""
import glob
import os
import subprocess
import sys

SRC, OUT = sys.argv[1], sys.argv[2]
FPS = 30
W, H = int(os.environ.get("WEB_W", 820)), int(os.environ.get("WEB_H", 1180))

events = [(float(t), name.strip()) for t, name in (line.split(" ", 1) for line in open(SRC + "/events.txt"))]
start = dict((n, t) for t, n in events)["start"]
end = dict((n, t) for t, n in events).get("end", events[-1][0])
frames = sorted((float(os.path.basename(f)[:-4]), f) for f in glob.glob(SRC + "/frames/*.jpg"))
keep = [p for p in frames if p[0] <= start][-1:] + [p for p in frames if start < p[0] < end]
if not keep:
    sys.exit("web_clip: no frames between start and end")
lines = []
for i, (t, f) in enumerate(keep):
    t1 = keep[i + 1][0] if i + 1 < len(keep) else end
    lines += ["file '%s'" % f, "duration %.4f" % max(0.001, t1 - max(t, start))]
lines.append("file '%s'" % keep[-1][1])
lst = SRC + "/frames.txt"
open(lst, "w").write("\n".join(lines) + "\n")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
                "-vf", "fps=%d,scale=%d:%d:flags=lanczos" % (FPS, W, H), "-t", "%.3f" % (end - start),
                "-pix_fmt", "bgr0", "-c:v", "ffv1", OUT], check=True)
with open(os.path.splitext(OUT)[0] + ".marks", "w") as fh:
    for t, name in events:
        fh.write("%.2f %s\n" % (t - start, name))
print(open(os.path.splitext(OUT)[0] + ".marks").read(), end="")
print("%s: %.1f s, %d frames" % (OUT, end - start, len(keep)))

# O tubo (render.sh webtab com TUBE=1): o ffmpeg do gabinete diz a hora do
# primeiro quadro no relogio do gabinete ("start: EPOCH"); o clock.txt tem a
# hora do container antes e depois de perguntar a do gabinete. O clipe do
# tubo sai cortado no mesmo instante do celular, com o som.
tube = SRC + "/webtube.mkv"
if os.path.exists(tube):
    import re
    m = re.search(r"start: ([\d.]+)", open(SRC + "/webtube.log").read())
    a, c, b = (float(x) for x in open(SRC + "/clock.txt").read().split())
    offset = c - (a + b) / 2          # gabinete - container
    tube0 = float(m.group(1)) - offset
    ss = start - tube0
    if ss < 0:
        sys.exit("web_clip: the tube recording starts %.2f s after the phone" % -ss)
    out = OUT.replace("_web.mkv", "_tube.mkv")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", "%.3f" % ss, "-i", tube, "-t", "%.3f" % (end - start),
                    "-vf", "fps=%d" % FPS, "-c:v", "libx264", "-crf", "10", "-preset", "veryfast",
                    "-c:a", "pcm_s16le", "-ar", "48000", out], check=True)
    print("%s: from %.2f s of the tube recording (clock offset %.3f s, asked in %.3f s)" % (out, ss, offset, b - a))
