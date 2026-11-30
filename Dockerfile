FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

# Coolify (and most PaaS platforms) inject PORT at runtime; falls back to
# 4000 to match .env.example / docker-compose for local parity.
EXPOSE 4000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-4000}"]
