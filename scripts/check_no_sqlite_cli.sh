#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Edson Angelo Carara
# Check the final image without installing or running the SQLite shell.
set -eu

case "$1" in
    amd64) expected_arch=x86_64 ;;
    arm64) expected_arch=aarch64 ;;
    *) echo "Unsupported image architecture: $1" >&2; exit 1 ;;
esac
actual_arch=$(apk --print-arch)
if [ "$actual_arch" != "$expected_arch" ]; then
    echo "Expected an Alpine $expected_arch image, got $actual_arch" >&2
    exit 1
fi

if apk info -e sqlite; then
    echo "The SQLite CLI APK is installed" >&2
    exit 1
else
    test "$?" -eq 1
fi

if command -v sqlite3; then
    echo "The SQLite CLI is on PATH" >&2
    exit 1
fi

applets=$(/bin/busybox --list)
if printf '%s\n' "$applets" | grep -qx sqlite3; then
    echo "BusyBox provides a SQLite CLI applet" >&2
    exit 1
fi

set -- /bin /sbin /usr /opt
if [ -d /app ]; then
    set -- "$@" /app
fi
matches=$(find "$@" -name sqlite3 ! -type d -print)
if [ -n "$matches" ]; then
    printf 'Unexpected SQLite CLI files:\n%s\n' "$matches" >&2
    exit 1
fi

echo "SQLite CLI absent on $actual_arch"
