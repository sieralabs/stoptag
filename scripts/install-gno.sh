#!/bin/sh
# Install the Gno toolchain pinned to the release Onyx (onyx-1) runs:
#   - gno, gnokey, gnodev and gnoweb release binaries, through the official
#     installer of the same tag (it verifies each binary's sha256);
#   - the source tree of the same tag, used as GNOROOT. gno test, gno lint and
#     gnodev read the standard library and examples from it; the release
#     binaries do not embed them.
#
# Usage:
#   sh scripts/install-gno.sh
#   export GNOROOT="$HOME/.gno/src/gno-v1.8.1-rc.1" PATH="$HOME/.gno/bin:$PATH"
#
# Override GNO_VERSION, INSTALLER_SHA256 and GNO_DIR together when Onyx
# upgrades (misc/deployments/onyx.gno.land/UPGRADES.md in gnolang/gno).
set -eu

GNO_VERSION="${GNO_VERSION:-v1.8.1-rc.1}"
# sha256 of misc/install.sh at GNO_VERSION.
INSTALLER_SHA256="${INSTALLER_SHA256:-46ee65172383f22d117eb430793e03222e17cfbfd445275cc2777dae2575d6c6}"
GNO_DIR="${GNO_DIR:-$HOME/.gno}"
BIN_DIR="$GNO_DIR/bin"
SRC_DIR="$GNO_DIR/src/gno-$GNO_VERSION"

sha256() {
	if command -v sha256sum >/dev/null 2>&1; then
		sha256sum "$1" | cut -d' ' -f1
	else
		shasum -a 256 "$1" | cut -d' ' -f1
	fi
}

installer="$(mktemp)"
trap 'rm -f "$installer"' EXIT

curl -fsSL "https://raw.githubusercontent.com/gnolang/gno/$GNO_VERSION/misc/install.sh" -o "$installer"
got="$(sha256 "$installer")"
if [ "$got" != "$INSTALLER_SHA256" ]; then
	echo "install-gno: installer sha256 mismatch: want $INSTALLER_SHA256, got $got" >&2
	exit 1
fi
sh "$installer" --version "$GNO_VERSION" --dir "$BIN_DIR"

if [ ! -d "$SRC_DIR/gnovm/stdlibs" ]; then
	mkdir -p "$(dirname "$SRC_DIR")"
	git -c advice.detachedHead=false clone --quiet --depth 1 --branch "$GNO_VERSION" \
		https://github.com/gnolang/gno.git "$SRC_DIR"
fi

echo "install-gno: $("$BIN_DIR/gno" version)"
echo "install-gno: export GNOROOT=\"$SRC_DIR\" PATH=\"$BIN_DIR:\$PATH\""
