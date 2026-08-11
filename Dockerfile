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
RUN pip install --no-cache-dir torch==2.13.0 --index-url https://download.pytorch.org/whl/cpu

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN groupadd --system evidpath && useradd --system --gid evidpath --create-home evidpath

COPY --chown=evidpath:evidpath api/        api/
COPY --chown=evidpath:evidpath core/       core/
COPY --chown=evidpath:evidpath mapper/     mapper/
COPY --chown=evidpath:evidpath parser/     parser/
COPY --chown=evidpath:evidpath ragx/       ragx/
COPY --chown=evidpath:evidpath recommender/ recommender/
COPY --chown=evidpath:evidpath roadmap/    roadmap/
COPY --chown=evidpath:evidpath market/     market/
COPY --chown=evidpath:evidpath data/       data/

EXPOSE 8000
USER evidpath
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
