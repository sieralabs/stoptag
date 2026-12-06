#!/bin/sh
# Install the Gno toolchain pinned to the release Onyx (onyx-1) runs:
#   - gno, gnokey, gnodev and gnoweb release binaries, through the official
#     installer of the same tag (it verifies each binary's sha256);
#   - the source tree of the same tag, used as GNOROOT. gno test, gno lint and
#     gnodev read the standard library and examples from it; the release
#     binaries do not embed them.
#
# Usage:
#   sh scripts/install-gno.sh           install or repair, then verify
#   sh scripts/install-gno.sh --check   verify only, offline: the gno on PATH
#                                       and GNOROOT (every gno make target runs it)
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

die() {
	echo "install-gno: $*" >&2
	exit 1
}

# check_source DIR: DIR must be an unmodified checkout of GNO_COMMIT.
check_source() {
	head="$(git -C "$1" rev-parse HEAD 2>/dev/null || true)"
	[ "$head" = "$GNO_COMMIT" ] ||
		die "$1 is at ${head:-no git commit}, want $GNO_COMMIT ($GNO_VERSION); remove it and rerun scripts/install-gno.sh"
	[ -d "$1/gnovm/stdlibs" ] || die "$1 has no gnovm/stdlibs"
	[ -z "$(git -C "$1" status --porcelain)" ] ||
		die "$1 has local changes; remove it and rerun scripts/install-gno.sh"
}

# check_binary GNO: the gno binary must report GNO_VERSION.
check_binary() {
	v="$("$1" version 2>/dev/null || true)"
	[ "$v" = "gno version: $GNO_VERSION" ] ||
		die "$1 reports \"${v:-nothing}\", want $GNO_VERSION; run scripts/install-gno.sh"
}

if [ "${1:-}" = "--check" ]; then
	root="${GNOROOT:-$SRC_DIR}"
	gno_bin="$(command -v gno || true)"
	[ -n "$gno_bin" ] || die "gno is not on PATH; run scripts/install-gno.sh"
	check_source "$root"
	check_binary "$gno_bin"
	echo "install-gno: ok: $gno_bin is $GNO_VERSION, GNOROOT $root is at $GNO_COMMIT"
	exit 0
fi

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
[ "$got" = "$INSTALLER_SHA256" ] || die "installer sha256 mismatch: want $INSTALLER_SHA256, got $got"

# GNOROOT first: a rejected source tree must stop the setup before any binary
# in BIN_DIR changes, so the binaries and GNOROOT only ever change as a pair.
if [ ! -d "$SRC_DIR" ]; then
	mkdir -p "$(dirname "$SRC_DIR")"
	git -c advice.detachedHead=false clone --quiet --depth 1 --branch "$GNO_VERSION" \
		https://github.com/gnolang/gno.git "$SRC_DIR"
fi
check_source "$SRC_DIR"

sh "$installer" --version "$GNO_VERSION" --dir "$BIN_DIR"
check_binary "$BIN_DIR/gno"

echo "install-gno: $GNO_VERSION installed, GNOROOT at $GNO_COMMIT"
echo "install-gno: export GNOROOT=\"$SRC_DIR\" PATH=\"$BIN_DIR:\$PATH\""
