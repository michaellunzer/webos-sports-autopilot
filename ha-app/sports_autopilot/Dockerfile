FROM python:3.12-slim

# tesseract reads the Apple TV's pairing code off the screen
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr && rm -rf /var/lib/apt/lists/*

# pyatv breaks with srptools 2
RUN pip install --no-cache-dir aiowebostv aiohttp pillow numpy pyatv "srptools<2"

COPY app/ /app/
COPY run.sh /run.sh
RUN chmod +x /run.sh

LABEL io.hass.version="0.1.1" io.hass.type="app" io.hass.arch="amd64|aarch64"

CMD ["/run.sh"]
