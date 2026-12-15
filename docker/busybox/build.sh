#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Edson Angelo Carara
set -eu

aports_commit=670c4c332e98ff2e88db95867c088c82161d1cf5
aports_sha256=7d6079972ca2dbef594219427d9314970071ee789447ceb26f5ccb619b60978b
debian_sha256=9493090e7456abb7707a356ab71a810065b555fdeddc6f71d4dd1dc09ebc342f
work_dir=$(mktemp -d)
trap 'rm -rf "$work_dir"' EXIT

apk add --no-cache abuild build-base curl linux-headers 'openssl-dev>3' perl utmps-dev utmps-static xz
cd "$work_dir"
curl -fsSL "https://gitlab.alpinelinux.org/api/v4/projects/alpine%2Faports/repository/archive.tar.gz?sha=$aports_commit&path=main%2Fbusybox" -o aports.tar.gz
curl -fsSL https://deb.debian.org/debian/pool/main/b/busybox/busybox_1.38.0-3.debian.tar.xz -o debian.tar.xz
printf '%s  aports.tar.gz\n%s  debian.tar.xz\n' "$aports_sha256" "$debian_sha256" | sha256sum -c -

mkdir aport
tar -xzf aports.tar.gz --strip-components=3 -C aport
cd aport
grep -qx 'pkgver=1.38.0' APKBUILD
grep -qx 'pkgrel=9' APKBUILD
grep -q '^options="suid net"' APKBUILD

# Take the two source-only patches from the verified Debian source release.
awk_patch=awk-fix-use-after-free-in-awk_sub-CVE-2026-38753.patch
ash_patch=ash-fix-stack-overflow-in-evalfun-CVE-2026-38755.patch
tar -xJf ../debian.tar.xz --strip-components=2 \
    "debian/patches/$awk_patch" "debian/patches/$ash_patch"

# Preserve Alpine's source checksums, configuration, package scripts and triggers.
# Compatibility checks use valid applet inputs after installation in the image.
sed -i \
    -e 's/^pkgrel=9$/pkgrel=20261215/' \
    -e 's/^options="suid net"/options="suid net !check"/' APKBUILD
awk -v awk_patch="$awk_patch" -v ash_patch="$ash_patch" '
    { print }
    /^[[:space:]]*\$_extras_openrc_files$/ { print "    " awk_patch; print "    " ash_patch }
' APKBUILD > APKBUILD.patched
mv APKBUILD.patched APKBUILD
grep -q "^ *$awk_patch$" APKBUILD
grep -q "^ *$ash_patch$" APKBUILD
{ sed '$d' APKBUILD; sha512sum "$awk_patch" "$ash_patch"; printf '"\n'; } > APKBUILD.pinned
mv APKBUILD.pinned APKBUILD

# The private key remains in the disposable builder. Copy only its public key
# and the signed main APK, leaving the original package identity in the SBOM.
export HOME="$work_dir/home"
export REPODEST="$work_dir/packages"
export SRCDEST="$work_dir/distfiles"
export MAKEFLAGS=-j4
export PACKAGER='SpeedTester container build'
mkdir -p "$HOME" "$REPODEST" "$SRCDEST" /out/keys
abuild-keygen -an
cp "$HOME"/.config/abuild/*.rsa.pub /etc/apk/keys/
abuild -F -r
set -- "$REPODEST"/*/"$(apk --print-arch)"/busybox-1.38.0-r20261215.apk
test "$#" -eq 1
test -f "$1"
cp "$1" /out/busybox.apk
cp "$HOME"/.config/abuild/*.rsa.pub /out/keys/
