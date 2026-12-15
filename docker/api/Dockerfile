# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Edson Angelo Carara

ARG TARGETARCH
FROM python:3.14.11-alpine3.25@sha256:a5d0bf95b38e0fdbba2cc10f5097c6eb5ba679d9dd2272f8888c3169fe43182d AS python-runtime

FROM python-runtime AS busybox-backport
COPY docker/busybox/ /build/busybox/
RUN /bin/sh /build/busybox/build.sh && cp /build/busybox/install.sh /out/install.sh

FROM python-runtime AS matplotlib-amd64
RUN mkdir /wheels

# Build the same Matplotlib release for ARM64 musl with Alpine's shared libraries.
FROM python-runtime AS matplotlib-arm64
RUN apk upgrade --no-cache \
    && apk add --no-cache build-base freetype-dev qhull-dev pkgconf ninja patchelf
COPY docker/matplotlib-build.txt /tmp/matplotlib-build.txt
RUN python -m pip install --no-cache-dir --require-hashes --only-binary=:all: \
    -r /tmp/matplotlib-build.txt
ADD --checksum=sha256:cec596316640f2b394b8f0daa0ea61a8eae82d017b620b9f202befb972a59ea4 \
    https://files.pythonhosted.org/packages/e7/c8/9aa712a0afb882649424dd8de8ad9aa6235e796e84c6052e8f6dc1598d0d/matplotlib-3.11.2.tar.gz /tmp/matplotlib-3.11.2.tar.gz
RUN python -m pip wheel --no-cache-dir --no-deps --no-build-isolation \
    --config-settings=setup-args=-Dsystem-freetype=true \
    --config-settings=setup-args=-Dsystem-qhull=true \
    --config-settings=compile-args=-j2 \
    --wheel-dir=/wheels /tmp/matplotlib-3.11.2.tar.gz

FROM matplotlib-${TARGETARCH} AS matplotlib-wheels

FROM python-runtime
ARG TARGETARCH
RUN apk upgrade --no-cache \
    && apk add --no-cache libstdc++ tzdata utmps-libs dash-binsh '!busybox-binsh' '!ssl_client' \
    && if [ "$TARGETARCH" = arm64 ]; then apk add --no-cache freetype qhull; fi \
    && addgroup -S -g 10001 speedtester \
    && adduser -S -D -H -u 10001 -G speedtester speedtester

RUN --mount=type=bind,from=busybox-backport,source=/out,target=/tmp/busybox-backport \
    /bin/sh /tmp/busybox-backport/install.sh /tmp/busybox-backport

ARG APP_VERSION=dev
ENV APP_VERSION=$APP_VERSION

# Use Agg for chart rendering without a display server.
WORKDIR /app
COPY app/requirements.txt /app/requirements.txt
RUN --mount=type=bind,from=matplotlib-wheels,source=/wheels,target=/wheels \
    pip install --no-cache-dir --only-binary=:all: --find-links=/wheels -r requirements.txt \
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
