# O robo do Discord do FliperOS (bot.py). Construido da raiz do repositorio
# (docker-compose.yml: context ../..): os cards dos pacotes usam o mesmo robo do
# Telegram (tools/telegram-customgame.py) e o mesmo conferente do gabinete
# (config/fliperos-customgame, config/fliperos-theme).
FROM python:3.12-slim

# ffmpeg: o video de previa de um pacote vira MP4 (o Discord toca na hora).
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY server/discord-bot/requirements.txt server/discord-bot/
RUN pip install --no-cache-dir -r server/discord-bot/requirements.txt
COPY tools/telegram-customgame.py tools/discord_api.py tools/
COPY config/fliperos-customgame config/fliperos-theme config/
COPY server/discord-bot/*.py server/discord-bot/

RUN useradd --system --uid 10002 fliperbot && mkdir -p /data && chown fliperbot /data
USER fliperbot
ENV DATA_DIR=/data PYTHONUNBUFFERED=1
WORKDIR /app/server/discord-bot
CMD ["python", "bot.py"]
