#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
[[ $EUID == 0 ]] || exit 1
f=/etc/apache2/conf-available/sentrix148.conf
remove(){
 a2disconf sentrix148
 rm -f "$f"
 apache2ctl configtest && systemctl reload apache2
}
if [[ ${1:-} == undo ]];then cmp -s apache-private.conf "$f" && remove;exit;fi
[[ ! -e $f && ! -L /etc/apache2/conf-enabled/sentrix148.conf ]] || exit 1
if ss -lntH | grep -q ':8027 ';then echo 'Port occupied';exit 1;fi
apache2ctl configtest
a2query -m proxy_http
curl -fsS http://127.0.0.1:8026/ -o /dev/null
install -m644 apache-private.conf "$f"
a2enconf sentrix148
trap remove ERR
apache2ctl configtest
systemctl reload apache2
sleep 2
curl -fsS --max-time 8 http://127.0.0.1:8027/ | grep 'Sentrix / Cyvera' >/dev/null
trap - ERR
echo 'Apache proxy ready on loopback 8027.'
