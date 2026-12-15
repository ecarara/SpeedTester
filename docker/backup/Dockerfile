# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Edson Angelo Carara

FROM --platform=$BUILDPLATFORM golang:1.27.5-bookworm@sha256:d4287285014a0f2664e06158c254c19ac707abbdc2120e66cf6a5b6b6d29ed8f AS age-builder
ARG TARGETOS
ARG TARGETARCH
ENV CGO_ENABLED=0 GOTOOLCHAIN=local
RUN GOOS="$TARGETOS" GOARCH="$TARGETARCH" go install filippo.io/age/cmd/age@v1.3.2 \
    && GOOS="$TARGETOS" GOARCH="$TARGETARCH" go install filippo.io/age/cmd/age-keygen@v1.3.2 \
    && mkdir /out \
    && find /go/bin -type f \( -name age -o -name age-keygen \) -exec cp {} /out/ \;

FROM python:3.14.11-alpine3.25@sha256:a5d0bf95b38e0fdbba2cc10f5097c6eb5ba679d9dd2272f8888c3169fe43182d AS python-runtime

FROM python-runtime AS busybox-backport
COPY docker/busybox/ /build/busybox/
RUN /bin/sh /build/busybox/build.sh && cp /build/busybox/install.sh /out/install.sh

FROM python-runtime AS ssh-builder
RUN apk upgrade --no-cache \
    && apk add --no-cache build-base openssl-dev zlib-dev pkgconf linux-headers
ADD --checksum=sha256:a9dc9565dffe8640f64d863cd29a32bc4a3dbdec0566a7fc44c5d6ee767d5f39 \
    https://cdn.openbsd.org/pub/OpenBSD/OpenSSH/portable/openssh-10.6p1.tar.gz /tmp/openssh.tar.gz
RUN tar -xzf /tmp/openssh.tar.gz -C /tmp \
    && cd /tmp/openssh-10.6p1 \
    && ./configure --prefix=/usr/local --without-pam --without-kerberos5 --without-libedit \
    && make -j2 ssh scp

FROM python-runtime

RUN apk upgrade --no-cache \
    && apk add --no-cache bash zlib utmps-libs dash-binsh '!busybox-binsh' '!ssl_client'

RUN --mount=type=bind,from=busybox-backport,source=/out,target=/tmp/busybox-backport \
    /bin/sh /tmp/busybox-backport/install.sh /tmp/busybox-backport

RUN python -m pip uninstall -y setuptools wheel pip

COPY --from=age-builder /out/age /out/age-keygen /usr/local/bin/
COPY --from=age-builder /go/pkg/mod/filippo.io/age@v1.3.2/LICENSE /usr/share/doc/age/LICENSE
COPY --from=ssh-builder /tmp/openssh-10.6p1/ssh /tmp/openssh-10.6p1/scp /usr/local/bin/
COPY --from=ssh-builder /tmp/openssh-10.6p1/LICENCE /usr/share/doc/openssh/LICENCE

COPY scripts/backup.sh scripts/restore.py scripts/check_restore.py scripts/export_backup.py /opt/speedtester-scripts/
RUN chmod 0755 /opt/speedtester-scripts/backup.sh

CMD ["sh", "-c", "set -e; while true; do /opt/speedtester-scripts/backup.sh; sleep \"$BACKUP_INTERVAL_SECONDS\"; done"]
