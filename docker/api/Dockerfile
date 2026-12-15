# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Edson Angelo Carara

ARG TARGETARCH
FROM python:3.14.11-alpine3.25@sha256:a5d0bf95b38e0fdbba2cc10f5097c6eb5ba679d9dd2272f8888c3169fe43182d AS runtime-amd64
RUN apk upgrade --no-cache \
    && apk add --no-cache libstdc++ tzdata \
    && addgroup -S -g 10001 speedtester \
    && adduser -S -D -H -u 10001 -G speedtester speedtester

# Matplotlib 3.11.2 publishes CPython 3.14 ARM64 wheels for glibc only.
FROM python:3.14.11-slim-trixie@sha256:03d49e06b761277805c529646a538515c22d7b1e2240fc62b704b0e027a2ae2e AS runtime-arm64
RUN apt-get update \
    && apt-get upgrade -y \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --system --gid 10001 speedtester \
    && useradd --system --uid 10001 --gid 10001 --no-create-home speedtester

FROM runtime-${TARGETARCH}

ARG APP_VERSION=dev
ENV APP_VERSION=$APP_VERSION

# Agg uses the bundled wheel libraries; no OpenGL or X11 runtime is needed.
WORKDIR /app
COPY app/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir --only-binary=:all: -r requirements.txt \
    && python -m pip uninstall -y setuptools wheel pip

# Application code + the static dashboard HTML.
COPY app/ /app/
COPY scripts/restore.py /opt/speedtester-scripts/restore.py

RUN mkdir -p /tmp/matplotlib \
    && chown -R speedtester:speedtester /app /tmp/matplotlib

ENV HOME=/tmp
ENV MPLCONFIGDIR=/tmp/matplotlib
USER 10001:10001

CMD ["python", "-u", "-m", "uvicorn", "api.server:app", "--host", "0.0.0.0", "--port", "8000"]
