"""O filtro de CRT dos videos: um preset de verdade do RetroArch (os
slang-shaders da libretro), o crt-guest-advanced-ntsc do guest.r por padrao,
rodado pelo crtshader (tools/video/crtshader, o librashader em Vulkan/GL por
software). O shader e compilado uma vez por trecho e o contador de quadros
anda como no RetroArch (o ruido e as franjas do NTSC mudam a cada quadro).

A imagem entra no tamanho nativo da cena (320x240 no Setup) e sai no tamanho
pedido, ja com as scanlines, a mascara, o brilho e o sinal NTSC.

    python3 crt.py ENTRADA SAIDA.mkv LARGURA ALTURA [SS DURACAO]
        a cena inteira (ou o trecho) filtrada em LARGURAxALTURA, sem perda (FFV1)
    python3 crt.py --png ENTRADA.png SAIDA.png LARGURA ALTURA

CRT_PRESET troca o preset (caminho em /shaders, o repositorio slang-shaders)
e CRT_PARAMS passa parametros dele (nome=valor,...).
"""
import os
import subprocess
import sys

PRESET = os.environ.get("CRT_PRESET", "/shaders/crt/crt-guest-advanced-ntsc.slangp")
PARAMS = os.environ.get("CRT_PARAMS", "")
FPS = 30
# A imagem parada (thumbnail) roda alguns quadros iguais: os passes com
# historico (o NTSC, o brilho) se acomodam antes do quadro que fica.
STILL_FRAMES = 8


def probe_size(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                       "-of", "csv=p=0", path], capture_output=True, text=True, check=True)
    w, h = r.stdout.strip().split(",")[:2]
    return int(w), int(h)


def shader(sw, sh, ow, oh, stdin, stdout):
    cmd = ["crtshader", PRESET, "%dx%d" % (sw, sh), "%dx%d" % (ow, oh)]
    if PARAMS:
        cmd.append(PARAMS)
    env = dict(os.environ, XDG_RUNTIME_DIR=os.environ.get("XDG_RUNTIME_DIR", "/tmp"))
    return subprocess.Popen(cmd, stdin=stdin, stdout=stdout, stderr=subprocess.DEVNULL, env=env)


def filter_clip(src, out, ow, oh, ss=0.0, dur=None):
    """A cena filtrada em out (FFV1, sem perda), a 30 quadros por segundo.
    Devolve o numero de quadros."""
    sw, sh = probe_size(src)
    cmd = ["ffmpeg", "-loglevel", "error", "-ss", "%.3f" % ss, "-i", src]
    if dur:
        cmd += ["-t", "%.3f" % dur]
    dec = subprocess.Popen(cmd + ["-vf", "fps=%d" % FPS, "-f", "rawvideo", "-pix_fmt", "rgba", "-"],
                           stdout=subprocess.PIPE)
    crt = shader(sw, sh, ow, oh, dec.stdout, subprocess.PIPE)
    dec.stdout.close()
    enc = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba",
                            "-s", "%dx%d" % (ow, oh), "-r", str(FPS), "-i", "-", "-pix_fmt", "bgr0",
                            "-c:v", "ffv1", out], stdin=crt.stdout)
    crt.stdout.close()
    if enc.wait() or crt.wait() or dec.wait():
        raise RuntimeError("crt.py: o filtro falhou em %s" % src)
    return int(subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0",
                               "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", out],
                              capture_output=True, text=True, check=True).stdout.strip() or 0)


def filter_image(im, ow, oh):
    """PIL -> PIL: um quadro parado pelo mesmo filtro."""
    from PIL import Image
    src = im.convert("RGBA")
    frame = src.tobytes()
    p = shader(src.width, src.height, ow, oh, subprocess.PIPE, subprocess.PIPE)
    out, _ = p.communicate(frame * STILL_FRAMES)
    if p.returncode:
        raise RuntimeError("crt.py: o filtro falhou")
    size = ow * oh * 4
    return Image.frombytes("RGBA", (ow, oh), out[-size:]).convert("RGB")


def filter_png(src, out, ow, oh):
    from PIL import Image
    filter_image(Image.open(src), ow, oh).save(out)


if __name__ == "__main__":
    if sys.argv[1] == "--png":
        filter_png(sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]))
    else:
        a = sys.argv[1:]
        print(filter_clip(a[0], a[1], int(a[2]), int(a[3]), float(a[4]) if len(a) > 4 else 0.0,
                          float(a[5]) if len(a) > 5 else None), "frames")
