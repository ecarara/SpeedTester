# BusyBox Alpine backports

The API, collector and backup runtime images use a rebuilt Alpine 3.25
`busybox` APK, version `1.38.0-r20261215`. [build.sh](build.sh) pins the
SHA-256 of the Alpine recipe at aports commit
`670c4c332e98ff2e88db95867c088c82161d1cf5` and of the Debian source archive
`busybox_1.38.0-3.debian.tar.xz`.

| CVE | Patch included in the build | Stable patch ID |
| --- | --- | --- |
| [CVE-2026-38753][38753] | Debian `awk-fix-use-after-free-in-awk_sub-CVE-2026-38753.patch` | `6590e4d7a170dcb5442b4deab0172fadd235c3c8` |
| [CVE-2026-38754][38754] | Alpine `0040-ash-fix-out-of-bounds-read-in-ifsbreakup.patch` from `1.38.0-r9` | `33a997059015f748302233ef13db2f2b90cc25c5` |
| [CVE-2026-38755][38755] | Debian `ash-fix-stack-overflow-in-evalfun-CVE-2026-38755.patch` | `5d10e681d0733c3a596b8778ff3b42f3718d0668` |

For CVE-2026-38754, `git patch-id --stable` gives the same ID for the Alpine
patch and the fix in the Debian archive. The [signed build for commit
`f94646d`][build] logged the application of all three patches for each service
on AMD64 and ARM64. Grype can still report these CVEs against the upstream
BusyBox version through `nvd:cpe` matching. The findings stay in the raw
reports, and the build uses the existing Grype policy.

[38753]: https://security-tracker.debian.org/tracker/CVE-2026-38753
[38754]: https://security-tracker.debian.org/tracker/CVE-2026-38754
[38755]: https://security-tracker.debian.org/tracker/CVE-2026-38755
[build]: https://github.com/ecarara/SpeedTester/actions/runs/49455897933

BusyBox is licensed under GPL-2.0-only. The source, Alpine configuration and
packaging scripts, Debian patches and this directory's build procedure provide
the inputs for rebuilding the APK.

- [BusyBox 1.38.0 source](https://busybox.net/downloads/busybox-1.38.0.tar.bz2)
- [Alpine 3.25 package sources at the pinned commit](https://gitlab.alpinelinux.org/alpine/aports/-/tree/670c4c332e98ff2e88db95867c088c82161d1cf5/main/busybox)
- [Debian source archive containing the backports](https://deb.debian.org/debian/pool/main/b/busybox/busybox_1.38.0-3.debian.tar.xz)
- [Debian publication and checksums](https://tracker.debian.org/news/1778656/accepted-busybox-11380-3-source-into-unstable/)
