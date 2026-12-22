#!/bin/bash
set -euo pipefail
[[ $EUID == 0 ]] || exit 1
umask 077
dst=/etc/sentrix148.env
tmp=$(mktemp /etc/sentrix148.env.XXXXXX)
trap 'rm -f "$tmp"' EXIT
grep '^DB_PASSWORD=' "$dst" >"$tmp"
echo "Paste keys one at a time. Enter skips a provider. This replaces prior provider settings."
for k in ROUTER_KEY GROQ_KEY CF_ACCOUNT CF_KEY; do
 read -rsp "$k (hidden): " v </dev/tty
 echo
 [[ -z "$v" || "$v" =~ ^[A-Za-z0-9_.~-]+$ ]] || { echo 'Unexpected characters. Previous settings retained.'; exit 1; }
 printf '%s=%s\n' "$k" "$v" >>"$tmp"
done
mv "$tmp" "$dst"
if systemctl is-active --quiet sentrix148; then systemctl restart sentrix148; fi
