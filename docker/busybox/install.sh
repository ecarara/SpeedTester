#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
set -eu

package_dir=$1
# The base image may carry any 1.38.0-r* (apk upgrade in the final stage can
# move it past the version the image shipped with). Require the 1.38.0 line;
# the backport below is newer than any rN and the post-check pins it exactly.
case "$(apk info busybox | head -1)" in
    busybox-1.38.0-r*) ;;
    *) echo "unexpected busybox version: $(apk info busybox | head -1)" >&2; exit 1 ;;
esac
# Trust the backport signing key alongside Alpine's own keys; replacing the
# keyring with --keys-dir makes the cached APKINDEX unverifiable.
cp "$package_dir/keys"/*.rsa.pub /etc/apk/keys/
apk --no-network add "$package_dir/busybox.apk"
apk info -e 'busybox=1.38.0-r20261215'

# Keep the runtime shell and the package exclusions already enforced by APK.
test "$(readlink -f /bin/sh)" = "$(readlink -f "$(command -v dash)")"
if apk info -e busybox-binsh || apk info -e ssl_client; then
    exit 1
fi
