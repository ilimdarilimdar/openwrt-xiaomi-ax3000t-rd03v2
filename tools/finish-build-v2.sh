#!/bin/bash
# Finish an already prepared, uniquely named v2 tree without discarding it.
set -euo pipefail
REPO=$(cd "$(dirname "$0")/.." && pwd); V2=$REPO
WS=${RD03V2_WS:-$(dirname "$REPO")}
. "$V2/upstream.lock"
TREE=$(cd "${1:?usage: $0 <prepared v2 tree>}" && pwd)
JOBS=${JOBS:-2}
DLDIR=${V2_DL:-$WS/dl-v2}
export TMPDIR=${TMPDIR:-$WS/v2-tmp}
mkdir -p "$TMPDIR"
shopt -s nullglob
die() { echo "finish-build-v2: $*" >&2; exit 1; }
case "$JOBS" in ''|*[!0-9]*|0) die 'JOBS must be a positive number' ;; esac
mkdir -p "$WS/v2-validation"
PREPARED_ID=$(printf '%s' "$TREE" | sha256sum | cut -c1-32)
PREPARED_MANIFEST="$WS/v2-validation/prepared-$PREPARED_ID.json"
[ -f "$PREPARED_MANIFEST" ] || die 'prepared-state manifest missing; rerun build.sh with PREPARE_ONLY=1'
python3 "$V2/tools/prepared-tree-v2.py" verify --tree "$TREE" --manifest "$PREPARED_MANIFEST" --source-repo "$V2" ||
	die 'prepared tree changed after PREPARE_ONLY; prepare it again before building'
exec 9>"$WS/v2-validation/heavy-workload.lock"
flock -n 9 || die 'another heavy local workload is active'
available=$(awk '/^MemAvailable:/ {print $2}' /proc/meminfo)
[ "$available" -ge "${V2_MIN_MEM_KB:-4194304}" ] || die "less than ${V2_MIN_MEM_KB:-4194304} kB available (V2_MIN_MEM_KB)"
git -C "$TREE" merge-base --is-ancestor "$COMMIT" HEAD || die 'wrong upstream tree'
while read -r name rev; do
 case "$name" in ''|\#*) continue ;; esac
 [ "$(git -C "$TREE/feeds/$name" rev-parse HEAD)" = "$rev" ] || die "feed $name differs from lock"
done < "$V2/feeds.lock"
python3 "$V2/tools/feed-overlay-v2.py" --check "$TREE"
[ -f "$TREE/files/etc/rd03v2-release" ] && [ -f "$TREE/.config.v2-wanted" ] || die 'tree is not prepared'

for f in $(cd "$V2/overlay" && find . -type f); do
 cmp -s "$V2/overlay/$f" "$TREE/$f" || die "prepared overlay differs: $f"
done
# Copy secrets only after all non-secret prepared-tree checks have passed.
"$V2/tools/install-v2-signing-key.sh" "$TREE"
# TAG (and V2_REPO_URL) given: build this tree as another release, stamped the way build.sh
# stamps a new one. Without TAG the tree keeps the stamp it was prepared with.
if [ -n "${TAG:-}" ]; then
	"$V2/tools/stamp-release-v2.sh" "$TREE" "$TAG" \
		"${V2_REPO_URL:-https://adcds.github.io/openwrt-xiaomi-ax3000t-rd03v2/v2/$TAG/packages.adb}"
fi
# 8. build
if [ -L "$TREE/dl" ]; then
	rm "$TREE/dl"
elif [ -e "$TREE/dl" ]; then
	die 'preserving an existing dl directory; use the shared download cache explicitly'
fi
mkdir -p "$DLDIR"; ln -s "$DLDIR" "$TREE/dl"
: > "$TREE/download.log"
for i in 1 2 3; do
	printf '=== make download attempt %s/3 ===\n' "$i" | tee -a "$TREE/download.log"
	(cd "$TREE" && make download -j"$JOBS" 2>&1 | tee -a "$TREE/download.log") && break
done || die "make download failed (see $TREE/download.log)"
# A rebuild leaves an earlier -wifi installer pair in place, and wifi-initramfs.sh refuses to
# run over one, so a release would ship the old pair (an earlier build once did). It is
# remade below from this build.
T=$TREE/bin/targets/qualcommax/ipq50xx
for f in "$T"/*-initramfs-uImage-wifi.itb "$T"/*-initramfs-factory-wifi.ubi; do
	echo "removing the previous build's $(basename "$f")"; rm -f "$f"
done
start=$(date +%s)
echo "=== full OpenWrt compile (JOBS=$JOBS) ==="
(cd "$TREE" && nice make -j"$JOBS" BUILD_LOG=1 2>&1 | tee "$TREE/build.log") || die "make failed (see $TREE/build.log, logs/)"
echo "build: $(( $(date +%s) - start )) s"

# 9. the repository: packages of feeds outside the official ones land outside the target dir
# (his CI copies luci-app-nss the same way); the target dir is what gets indexed and published
# The packages 95-rd03v2-apk-pins pins (his changes without a version bump) go in as well, so
# the exact pinned versions stay installable from our repository.
python3 "$V2/tools/copy-repo-packages.py" "$TREE"
echo "=== package repository index ==="
(cd "$TREE" && make package/index 2>&1 | tee "$TREE/index.log") || die "make package/index failed"

# 10. the beaconing -wifi installer pair, from this build (we hold the heavy-workload lock);
# wifi-initramfs.sh takes 1 or 2 jobs, whatever the build used
echo "=== Wi-Fi initramfs installer build ==="
V2_HEAVY_LOCK_HELD=1 JOBS=$(( JOBS < 2 ? JOBS : 2 )) "$V2/tools/wifi-initramfs-v2.sh" "$TREE" 2>&1 | tee "$TREE/wifi-initramfs.log" ||
	die "the -wifi installer pass failed (see $TREE/wifi-initramfs.log)"

# 11. check what we built
"$V2/tools/verify-v2.sh" --tree "$TREE"
