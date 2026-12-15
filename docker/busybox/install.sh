#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
set -eu

package_dir=$1
# Re-evaluate these backports before replacing a newer Alpine package.
apk info -e 'busybox=1.38.0-r9'
apk --no-network --keys-dir "$package_dir/keys" add "$package_dir/busybox.apk"
apk info -e 'busybox=1.38.0-r20261215'

# Keep the runtime shell and the package exclusions already enforced by APK.
test "$(readlink -f /bin/sh)" = "$(readlink -f "$(command -v dash)")"
if apk info -e busybox-binsh || apk info -e ssl_client; then
    exit 1
fi
