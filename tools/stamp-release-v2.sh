#!/bin/bash
# stamp-release-v2.sh <tree> <tag> <repository URL>: write the release stamp and the package
# repository list that go into the image (files/etc/rd03v2-release and
# files/etc/apk/repositories.d/distfeeds.list). build.sh calls it when it prepares a tree;
# finish-build-v2.sh calls it again when TAG is given, so a tree is never re-tagged by hand
# (an earlier build once shipped its predecessor's repository line that way).
set -euo pipefail
V2=$(cd "$(dirname "$0")/.." && pwd)
TREE=${1:?usage: $0 <tree> <tag> <repository URL>}
TAG=${2:?missing tag}
REPO_URL=${3:?missing repository URL}
. "$V2/upstream.lock"
mkdir -p "$TREE/files/etc/apk/repositories.d"
FEEDS_LOCK_SHA256=$(sha256sum "$V2/feeds.lock" | cut -c1-16)
python3 "$V2/tools/release-stamp-v2.py" write \
	--file "$TREE/files/etc/rd03v2-release" \
	--tag "$TAG" \
	--base "kuncy7/openwrt-nss-edma $RELEASE $COMMIT" \
	--feeds-lock-sha256 "$FEEDS_LOCK_SHA256" \
	--repository-url "$REPO_URL"
{
	echo "$REPO_URL"
	for f in base luci packages routing telephony video; do
		echo "https://downloads.openwrt.org/snapshots/packages/aarch64_cortex-a53/$f/packages.adb"
	done
} >"$TREE/files/etc/apk/repositories.d/distfeeds.list"
echo "stamp: $TAG, repository $REPO_URL"
