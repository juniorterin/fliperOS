# O render do video de apresentacao e da serie (tools/video/render.sh): o
# ambiente dos prints da interface grafica (tools/Dockerfile.guitest, com o
# pygame), mais o ffmpeg (com a libass da legenda), o PIL, as fontes Noto, o
# sshpass para falar com o gabinete, e o filtro de CRT (crt.py): o crtshader e
# os slang-shaders do RetroArch da imagem fliperos-shaders, em Vulkan/GL por
# software.
#   docker build -t fliperos-guitest -f tools/Dockerfile.guitest tools
#   docker build -t fliperos-shaders -f tools/video/Dockerfile.shaders tools/video
#   docker build -t fliperos-video tools/video
FROM fliperos-shaders AS shaders

FROM fliperos-guitest
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      ffmpeg python3-pil fonts-noto-core fonts-dejavu-core openssh-client sshpass \
      mesa-vulkan-drivers libvulkan1 libegl1 libgl1 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=shaders /usr/local/bin/crtshader /usr/local/bin/
COPY --from=shaders /shaders /shaders
