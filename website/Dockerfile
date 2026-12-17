FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 WEBSITE_DATA=/data
WORKDIR /site
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY create_admin.py .
COPY app app
RUN useradd --uid 1000 --create-home web && mkdir -p /data && chown web:web /data
USER web
EXPOSE 8010
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8010/healthz', timeout=4)"
# One process only: rate limits are kept in memory
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8010", "--no-server-header"]
