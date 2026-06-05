###############################################################################
# Stage 1 — Compile Hayabusa from source (Rust)
#
# Produces a static-ish Linux x86-64 binary.
# OpenSSL is compiled from source via the "vendored" feature so no system
# OpenSSL is needed at runtime.
###############################################################################
FROM rust:latest AS rust-builder

# Build tools needed for the vendored-OpenSSL and git dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    pkg-config \
    libssl-dev \
    git \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /build

# ── Dependency-caching layer ──────────────────────────────────────────────────
# Copy manifests and build a stub binary so Docker caches the dependency
# compile step.  When only src/ changes the heavy dep layer is reused.
COPY Cargo.toml Cargo.lock ./
RUN mkdir -p src && echo 'fn main(){}' > src/main.rs \
    && cargo fetch \
    && rm -rf src

# ── Real build ────────────────────────────────────────────────────────────────
COPY src     ./src
COPY config  ./config
COPY art     ./art
RUN cargo build --release

###############################################################################
# Stage 2 — Python backend runtime
###############################################################################
FROM python:3.12-slim

WORKDIR /app

# ── Hayabusa binary from the Rust build stage ─────────────────────────────────
COPY --from=rust-builder /build/target/release/hayabusa /usr/local/bin/hayabusa
RUN chmod +x /usr/local/bin/hayabusa

# ── Python dependencies ───────────────────────────────────────────────────────
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# ── Detection rules ───────────────────────────────────────────────────────────
# IMPORTANT: run  git submodule update --init --recursive
# before  docker compose build  so this directory is populated.
COPY rules ./rules

# ── Application code ──────────────────────────────────────────────────────────
COPY backend ./backend

RUN mkdir -p /app/jobs

# Runtime configuration — all values can be overridden in docker-compose.yml
ENV HAYABUSA_BINARY=/usr/local/bin/hayabusa \
    RULES_DIR=/app/rules \
    JOBS_DIR=/app/jobs \
    CORS_ORIGINS=http://localhost:3000

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "backend.main:app", \
     "--host", "0.0.0.0", "--port", "8000"]
