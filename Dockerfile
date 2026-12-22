# DataMuzzle playground: rules-only masking demo on http://127.0.0.1:8000 (no model, no API key).
# docker compose up     or     docker build -t datamuzzle . && docker run --rm -p 127.0.0.1:8000:8000 datamuzzle
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY gateway/ gateway/
COPY demo/__init__.py demo/__init__.py
COPY demo/playground/ demo/playground/
RUN useradd --system --uid 10001 --no-create-home muzzle
USER muzzle
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/health')" || exit 1
CMD ["uvicorn", "demo.playground.app:app", "--host", "0.0.0.0", "--port", "8000"]
