# ── Backend image ──────────────────────────────────────────────────────────
# Matches the Python version already verified working in .venv (3.14).
FROM python:3.14-slim

WORKDIR /app

# libpq-dev for psycopg2, build-essential for anything needing to compile
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# torch's default PyPI wheel bundles full NVIDIA CUDA libraries (multiple GB)
# even here, where there's no GPU — install the CPU-only build first so the
# later requirements.txt install finds it already satisfied and skips it.
RUN pip install --no-cache-dir torch==2.11.0 --index-url https://download.pytorch.org/whl/cpu

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY api/        api/
COPY core/       core/
COPY mapper/     mapper/
COPY parser/     parser/
COPY ragx/       ragx/
COPY recommender/ recommender/
COPY roadmap/    roadmap/
COPY market/     market/
COPY data/       data/

EXPOSE 8000
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
