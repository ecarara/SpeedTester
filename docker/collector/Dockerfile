# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Edson Angelo Carara

FROM python:3.14.11-alpine3.25@sha256:a5d0bf95b38e0fdbba2cc10f5097c6eb5ba679d9dd2272f8888c3169fe43182d AS python-runtime

FROM python-runtime AS busybox-backport
COPY docker/busybox/ /build/busybox/
RUN /bin/sh /build/busybox/build.sh && cp /build/busybox/install.sh /out/install.sh

FROM python-runtime AS iperf-builder
RUN apk upgrade --no-cache \
    && apk add --no-cache build-base openssl-dev pkgconf linux-headers
ADD --checksum=sha256:de018b5252e2a7068c89fac8b35a295d83334f2b7814aa9532a2a8107b04a4a9 \
    https://github.com/esnet/iperf/releases/download/3.22.1/iperf-3.22.1.tar.gz /tmp/iperf.tar.gz
RUN tar -xzf /tmp/iperf.tar.gz -C /tmp \
    && cd /tmp/iperf-3.22.1 \
    && ./configure --disable-shared --enable-static --without-sctp --with-openssl=/usr \
    && make -j2

FROM python-runtime

ARG TARGETARCH
ARG APP_VERSION=dev
ENV APP_VERSION=$APP_VERSION

# The collector includes the fast.com runner, official Ookla CLI and iperf3.
RUN apk upgrade --no-cache \
    && apk add --no-cache ca-certificates iproute2-minimal iputils-ping tzdata utmps-libs dash-binsh '!busybox-binsh' '!ssl_client' \
    && if [ "$TARGETARCH" = "amd64" ] || [ -z "$TARGETARCH" ]; then \
       python -c "import urllib.request; urllib.request.urlretrieve('https://install.speedtest.net/app/cli/ookla-speedtest-1.2.0-linux-x86_64.tgz','/tmp/ookla-speedtest.tgz')" \
    && echo "5690596c54ff9bed63fa3732f818a05dbc2db19ad36ed68f21ca5f64d5cfeeb7  /tmp/ookla-speedtest.tgz" | sha256sum -c - \
    && tar -xzf /tmp/ookla-speedtest.tgz -C /tmp \
    && install -m 0755 /tmp/speedtest /usr/local/bin/speedtest \
    && rm -rf /tmp/ookla-speedtest.tgz /tmp/speedtest; \
       elif [ "$TARGETARCH" != "arm64" ]; then exit 1; fi

RUN --mount=type=bind,from=busybox-backport,source=/out,target=/tmp/busybox-backport \
    /bin/sh /tmp/busybox-backport/install.sh /tmp/busybox-backport

COPY --from=iperf-builder /tmp/iperf-3.22.1/src/iperf3 /usr/local/bin/iperf3
COPY --from=iperf-builder /tmp/iperf-3.22.1/LICENSE /usr/share/doc/iperf3/LICENSE

WORKDIR /app
COPY app/requirements.txt /app/requirements.txt
# The collector only imports aiohttp. Keep it pinned by the shared requirements.
RUN pip install --no-cache-dir --only-binary=:all: -c requirements.txt aiohttp \
    && python -m pip uninstall -y setuptools wheel pip

# Application code (shared, collector, api).
# Stale __pycache__ from the build host (wrong Python version) is cleared first
# so Python 3.14 won't try to load bytecode from another interpreter.
RUN find /app -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
COPY app/ /app/
COPY scripts/ /opt/speedtester-scripts/

RUN addgroup -S -g 10001 speedtester \
    && adduser -S -D -H -u 10001 -G speedtester speedtester \
    && chown -R speedtester:speedtester /app

# The collector runs speed tests on its configured schedule, forever.
# PYTHONPATH=/app lets `from api.store import ...` resolve under WORKDIR /app.
ENV PYTHONPATH=/app
ENV HOME=/tmp
USER 10001:10001
# Run as a module (`-m collector.collector`) rather than a bare script
# (`python collector/collector.py`). Running a script as `__main__` puts the
# script's own directory (/app/collector) on sys.path[0], which shadows the
# top-level package, so `import collector.speedtest_runner` fails with
# "No module named 'collector.speedtest_runner'; 'collector' is not a package".
# Running it as a module keeps /app on sys.path (as `api`, `shared`, etc. rely
# on), which resolves the collector's internal package imports.
CMD ["python", "-u", "-m", "collector.collector"]
