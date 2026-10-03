FROM python:3.12-slim
WORKDIR /app
RUN useradd --uid 10001 --create-home app && mkdir /data && chown app:app /data
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt
COPY --chown=app:app core.py server.py conversation.py /app/
COPY --chown=app:app adapters /app/adapters
COPY --chown=app:app frontend /app/frontend
ENV HOST=0.0.0.0 PORT=8787 WIRELESSCHAT_DB=/data/archive.sqlite PYTHONUNBUFFERED=1
USER app
EXPOSE 8787
VOLUME /data
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8787/healthz',timeout=2)"
CMD ["python", "server.py"]
