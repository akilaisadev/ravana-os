#!/usr/bin/env bash
# One-time setup: create the Ravana OS release signing key.
#   scripts/setup-release-signing.sh [backup-file]
# - the public key goes into system_files/ (commit it; it ships with the OS)
# - the private key goes to the RELEASE_SIGNING_KEY GitHub Actions secret and to a
#   backup file. Move that file somewhere offline: if both copies are lost,
#   installed PCs can never accept another release.
set -euo pipefail
cd "$(dirname "$0")/.."

PUB=system_files/usr/share/keyrings/ravana-release.gpg
BACKUP="${1:-$HOME/ravana-release-private.asc}"
for f in "$PUB" "$BACKUP"; do
    [ ! -e "$f" ] || { echo "$f already exists; not replacing it." >&2; exit 1; }
done
gh auth status >/dev/null

GNUPGHOME="$(mktemp -d)"
export GNUPGHOME
trap 'gpgconf --kill gpg-agent || true; rm -rf "$GNUPGHOME"' EXIT

gpg --batch --quiet --passphrase '' --quick-generate-key 'Ravana OS Releases' ed25519 sign never
(umask 077; gpg --batch --armor --export-secret-keys > "$BACKUP")
gh secret set RELEASE_SIGNING_KEY < "$BACKUP"
mkdir -p "$(dirname "$PUB")"
gpg --batch --export > "$PUB"
chmod 0644 "$PUB"

echo "Public key : $PUB (commit this)"
echo "Private key: $BACKUP (move it offline, never commit it)"
