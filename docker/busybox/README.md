# BusyBox Alpine backports

The runtime uses a locally rebuilt Alpine 3.25 `busybox` APK, version
`1.38.0-r20261215`. The unmodified Alpine recipe is the package directory at aports
commit `670c4c332e98ff2e88db95867c088c82161d1cf5`. Its source checksums,
configuration, triggers and package scripts are retained. The recipe adds the
Debian source-only backports of CVE-2026-38753 and CVE-2026-38755. The snapshot
and patch archive SHA-256 pins are in [build.sh](build.sh).

BusyBox is licensed under GPL-2.0-only. The source, Alpine configuration and
packaging scripts, Debian patches and this directory's build procedure provide
the inputs for rebuilding the APK.

- [BusyBox 1.38.0 source](https://busybox.net/downloads/busybox-1.38.0.tar.bz2)
- [Alpine 3.25 package sources at the pinned commit](https://gitlab.alpinelinux.org/alpine/aports/-/tree/670c4c332e98ff2e88db95867c088c82161d1cf5/main/busybox)
- [Debian source archive containing both backports](https://deb.debian.org/debian/pool/main/b/busybox/busybox_1.38.0-3.debian.tar.xz)
- [Debian publication and checksums](https://tracker.debian.org/news/1778656/accepted-busybox-11380-3-source-into-unstable/)
