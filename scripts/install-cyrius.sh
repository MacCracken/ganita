#!/usr/bin/env bash
# install-cyrius.sh — install the cyrius toolchain cyrius.cyml pins, verified end to end (1.3.1).
#
# Used by .github/workflows/ci.yml and aarch64.yml; run from the repo root. The pin, `cyrius = "X.Y.Z"` in
# cyrius.cyml, is the only version source: nothing here or in the workflows names a version.
#
# WHAT UPSTREAM PUBLISHES (MacCracken/cyrius, every release since 6.2.31): one tarball per target, each with a
# .sha256 sidecar; SHA256SUMS over the tarballs; SHA256SUMS.sig, an Ed25519 signature over SHA256SUMS; the
# release public key; and the installer, install.sh, as an asset of its own (the same bytes as scripts/install.sh
# at the release's tag). SHA256SUMS does not list that asset, but the Linux tarballs carry the same file at their
# top level (cyrius-<v>-<target>/install.sh; upstream's release job stages it there), so the signature reaches the
# installer through the tarball. install.sh itself checks the tarball against its .sha256 sidecar (fail-closed),
# but that sidecar comes from the same place as the tarball, and it checks the SIGNATURE only with a cyrsign left
# by an EARLIER install, which a fresh CI runner never has.
#
# WHAT THIS DOES (nothing it runs rests on TLS alone):
#   1. reads the pin;
#   2. downloads SHA256SUMS and SHA256SUMS.sig and verifies the signature with openssl against the release key
#      pinned below — the key install.sh embeds as CYRIUS_RELEASE_PUBKEY. It changes only at an upstream key
#      rotation, and then this step fails closed until the new key is copied here;
#   3. downloads the x86_64-linux tarball and checks it against the authenticated SHA256SUMS;
#   4. takes install.sh out of THAT tarball (cyrius-<pin>-x86_64-linux/install.sh) and runs it on the tarball
#      (CYRIUS_INSTALL_TARBALL, with a .sha256 sidecar the installer checks again). It never fetches an installer
#      on its own: one from `main` changes under every run, old tags re-run included, and one from the tag on
#      raw.githubusercontent.com is unverified (a tag can be moved).
# On GitHub Actions it then puts ~/.cyrius/bin on PATH and exports CYRIUS_HOME and CYRIUS_VERSION. Elsewhere it
# installs into $CYRIUS_HOME (default ~/.cyrius), like install.sh.
#
# Needs bash, curl, openssl (3.0 or later: Ed25519 with -rawin), sha256sum, base64, tar.
set -euo pipefail

REPO="MacCracken/cyrius"
# cyrius's release signing key (keys/cyrius-release.ed25519.pub upstream; install.sh's CYRIUS_RELEASE_PUBKEY).
CYRIUS_RELEASE_PUBKEY="adbde6b11ccf8d86dc760387fa7f4dfbe3942fa318e459fb6e62d1536e254008"

err() { echo "::error::install-cyrius: $*" >&2; exit 1; }

[ -f cyrius.cyml ] || err "run from the repo root (no cyrius.cyml here)"
V="$(grep '^cyrius = ' cyrius.cyml | head -1 | sed 's/cyrius = "\(.*\)"/\1/')"
echo "$V" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+$' || err "no [package].cyrius X.Y.Z pin in cyrius.cyml (got '$V')"
echo "Installing Cyrius $V (the cyrius.cyml pin)"

W="$(mktemp -d)"
trap 'rm -rf "$W"' EXIT
BASE="https://github.com/${REPO}/releases/download/${V}"
TB="cyrius-${V}-x86_64-linux.tar.gz"

curl -sSfL --retry 3 "$BASE/SHA256SUMS" -o "$W/SHA256SUMS" || err "could not fetch $V's SHA256SUMS"
curl -sSfL --retry 3 "$BASE/SHA256SUMS.sig" -o "$W/SHA256SUMS.sig" || err "could not fetch $V's SHA256SUMS.sig"

# The raw 32-byte key as an SPKI PEM: the fixed Ed25519 DER prefix, then the key.
der_hex="302a300506032b6570032100${CYRIUS_RELEASE_PUBKEY}"
{
    echo "-----BEGIN PUBLIC KEY-----"
    printf '%b' "$(printf '%s' "$der_hex" | sed 's/../\\x&/g')" | base64 -w0
    echo
    echo "-----END PUBLIC KEY-----"
} > "$W/release.pem"
if ! openssl pkeyutl -verify -pubin -inkey "$W/release.pem" -rawin \
        -in "$W/SHA256SUMS" -sigfile "$W/SHA256SUMS.sig" > /dev/null 2>&1; then
    err "the Ed25519 signature over $V's SHA256SUMS does not verify against the pinned release key"
fi
echo "SHA256SUMS signature verified (Ed25519, pinned release key)"

grep "  ${TB}\$" "$W/SHA256SUMS" > "$W/${TB}.sha256" || err "$V's SHA256SUMS does not list $TB"
curl -sSfL --retry 3 "$BASE/$TB" -o "$W/$TB" || err "could not fetch $TB"
(cd "$W" && sha256sum -c --status "${TB}.sha256") || err "$TB does not match the signed SHA256SUMS"
echo "$TB matches the signed SHA256SUMS"

# The installer the signature covers: the one inside the verified tarball.
INST="cyrius-${V}-x86_64-linux/install.sh"
tar xzf "$W/$TB" -C "$W" "$INST" || err "$TB has no $INST"
test -s "$W/$INST" || err "$TB's $INST is empty"
echo "installer: $INST from the verified tarball"
CYRIUS_VERSION="$V" CYRIUS_INSTALL_TARBALL="$W/$TB" sh "$W/$INST"

H="${CYRIUS_HOME:-$HOME/.cyrius}"
"$H/bin/cyrius" version > /dev/null || err "the installed cyrius does not run"
if [ -n "${GITHUB_PATH:-}" ]; then echo "$H/bin" >> "$GITHUB_PATH"; fi
if [ -n "${GITHUB_ENV:-}" ]; then
    echo "CYRIUS_HOME=$H" >> "$GITHUB_ENV"
    echo "CYRIUS_VERSION=$V" >> "$GITHUB_ENV"
fi
echo "Cyrius $V installed in $H"
