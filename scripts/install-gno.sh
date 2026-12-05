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
# When Onyx upgrades (misc/deployments/onyx.gno.land/UPGRADES.md in
# gnolang/gno), change GNO_VERSION, INSTALLER_SHA256 and GNO_COMMIT together.
# GNO_DIR moves the whole install (default $HOME/.gno).
set -eu

GNO_VERSION="${GNO_VERSION:-v1.8.1-rc.1}"
# sha256 of misc/install.sh at GNO_VERSION.
INSTALLER_SHA256="${INSTALLER_SHA256:-46ee65172383f22d117eb430793e03222e17cfbfd445275cc2777dae2575d6c6}"
# Commit GNO_VERSION resolves to; GNOROOT must be exactly this tree.
GNO_COMMIT="${GNO_COMMIT:-296f29ac3a70e2110bdc84c0975aa43625b31132}"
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

# GNOROOT first: a rejected source tree must stop the setup before any binary
# in BIN_DIR changes, so the binaries and GNOROOT are only ever updated as a pair.
if [ ! -d "$SRC_DIR" ]; then
	mkdir -p "$(dirname "$SRC_DIR")"
	git -c advice.detachedHead=false clone --quiet --depth 1 --branch "$GNO_VERSION" \
		https://github.com/gnolang/gno.git "$SRC_DIR"
fi
head="$(git -C "$SRC_DIR" rev-parse HEAD 2>/dev/null || true)"
if [ "$head" != "$GNO_COMMIT" ] || [ ! -d "$SRC_DIR/gnovm/stdlibs" ]; then
	echo "install-gno: $SRC_DIR is at ${head:-no git commit}, want $GNO_COMMIT ($GNO_VERSION); remove it and rerun" >&2
	exit 1
fi

sh "$installer" --version "$GNO_VERSION" --dir "$BIN_DIR"
installed="$("$BIN_DIR/gno" version)"
if [ "$installed" != "gno version: $GNO_VERSION" ]; then
	echo "install-gno: $BIN_DIR/gno reports \"$installed\", want $GNO_VERSION" >&2
	exit 1
fi

echo "install-gno: $installed, GNOROOT at $GNO_COMMIT"
echo "install-gno: export GNOROOT=\"$SRC_DIR\" PATH=\"$BIN_DIR:\$PATH\""
