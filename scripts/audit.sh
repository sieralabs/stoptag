#!/bin/sh
# Repository audit (CI job "audit", or `make audit`):
#   1. The realm's production files import only the Gno standard library plus
#      ALLOWED_IMPORTS, so a deploy never parks waiting for a package that is
#      not live on the target chain. Before allowing an import, check it is
#      live: gnokey query vm/qpkgmeta_json -data <path> -remote <rpc>.
#   2. gitleaks finds no secret in the git history (skipped with a warning
#      when gitleaks is not installed; CI always installs it).
# Requires gno (with GNOROOT) and jq.
set -eu
cd "$(dirname "$0")/.."

ALLOWED_IMPORTS=""

# Run gno list on its own line so set -e stops on its failure. gno list exits 0
# even when a file does not parse; it reports that in .Errors and may then
# list no imports. Refuse any reported error and an empty file list, so the
# audit can never pass without checking the imports.
package_json="$(gno list -json ./realm)"
errors="$(printf '%s\n' "$package_json" | jq -c '.Errors // [] | select(length > 0)')"
if [ -n "$errors" ]; then
	echo "audit: gno list reported package errors: $errors" >&2
	exit 1
fi
if ! printf '%s\n' "$package_json" | jq -e '(.Files.PackageSource // [] | length) > 0' >/dev/null; then
	echo "audit: gno list found no production files in ./realm" >&2
	exit 1
fi
imports="$(printf '%s\n' "$package_json" | jq -r '.Imports.PackageSource[]?')"
bad=""
for imp in $imports; do
	case "$imp" in
	*.*/*) # a domain in the first path element: not the standard library
		allowed=false
		for ok in $ALLOWED_IMPORTS; do
			[ "$imp" = "$ok" ] && allowed=true
		done
		[ "$allowed" = true ] || bad="$bad $imp"
		;;
	esac
done
if [ -n "$bad" ]; then
	echo "audit: realm production code imports packages outside the allowlist:$bad" >&2
	exit 1
fi
echo "audit: realm production imports:" $imports

if command -v gitleaks >/dev/null 2>&1; then
	gitleaks git --redact --no-banner .
	echo "audit: gitleaks found no secrets in the git history"
else
	echo "audit: gitleaks not installed; secret scan skipped (CI runs it)" >&2
fi
