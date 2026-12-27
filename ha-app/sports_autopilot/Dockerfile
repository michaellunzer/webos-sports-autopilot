FROM python:3.12-slim

# pyatv breaks with srptools 2
RUN pip install --no-cache-dir aiowebostv aiohttp pillow numpy pyatv "srptools<2"

COPY app/ /app/
COPY run.sh /run.sh
RUN chmod +x /run.sh

LABEL io.hass.version="0.1.0" io.hass.type="app" io.hass.arch="amd64|aarch64"

CMD ["/run.sh"]
