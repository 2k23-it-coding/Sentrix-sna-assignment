#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
[[ $EUID == 0 ]] || { echo "Use sudo bash install.sh"; exit 1; }
dest=/opt/sentrix148
unit=/etc/systemd/system/sentrix148.service
config=/etc/sentrix148.env
for cmd in mysql ss python3 curl openssl;do command -v "$cmd" >/dev/null || { echo "Missing $cmd"; exit 1; };done
free -h; df -h /
for u in apache2 mysql labops-ai ilmora;do echo "$u: $(systemctl is-active "$u" || true)";done
[[ $(awk '/MemAvailable:/{print $2}' /proc/meminfo) -ge 245760 && $(df -Pm /opt | awk 'END{print $4}') -ge 750 ]] || { echo "Low resources. Stop here. Use a separate server.";exit 1; }
if ss -lntH | grep -q ':8026 ';then echo 'Port 8026 already occupied. Stopping.';exit 1;fi
if [[ -e $dest || -e $unit || -e $config ]] || id sentrix148 &>/dev/null || getent group sentrix148 >/dev/null;then echo "Existing Sentrix files/account. Do not overwrite.";exit 1;fi
used=$(mysql -Nse "SELECT (SELECT COUNT(*) FROM information_schema.schemata WHERE schema_name='sentrix148')+(SELECT COUNT(*) FROM mysql.user WHERE user='sentrix148');")
[[ $used == 0 ]] || { echo 'Existing database or user. Stopping.';exit 1; }
mkdir -m755 "$dest"
trap 'rm -rf /opt/sentrix148/env; rmdir /opt/sentrix148 || true' EXIT
python3 -m venv "$dest/env"
"$dest/env/bin/pip" install --no-cache-dir --only-binary=:all: -r requirements.txt
"$dest/env/bin/python" -c 'import fastapi,pymysql,uvicorn'
trap - EXIT
useradd --system --user-group --no-create-home --shell /usr/sbin/nologin sentrix148
install -m644 server.py index.html "$dest/"
install -m644 sentrix148.service "$unit"
umask 077
pw=$(openssl rand -hex 24)
printf 'DB_PASSWORD=%s\n' "$pw" >"$config"
mysql <<SQL
CREATE DATABASE sentrix148 CHARACTER SET utf8mb4;
CREATE USER 'sentrix148'@'localhost' IDENTIFIED BY '$pw';
GRANT SELECT,INSERT,DELETE ON sentrix148.* TO 'sentrix148'@'localhost';
SQL
unset pw
mysql sentrix148 < schema.sql
systemctl daemon-reload
for u in apache2 labops-ai ilmora;do systemctl is-active "$u" >"/run/sentrix148-before-$u" || true;done
trap 'systemctl disable --now sentrix148 || true; echo "Sentrix stopped. Check sudo journalctl -u sentrix148 -n 20"' ERR
systemctl enable --now sentrix148
ready=0
for i in {1..35};do
 if curl --max-time 3 -fs http://127.0.0.1:8026/state | python3 -c 'import json,sys; d=json.load(sys.stdin);assert d["samples"] and d["db"]=="MySQL"' 2>/dev/null;then ready=1;break;fi
 sleep 1
done
[[ $ready == 1 ]]
for u in apache2 labops-ai ilmora;do
 if grep -qx active "/run/sentrix148-before-$u";then systemctl is-active --quiet "$u";fi
done
trap - ERR
echo 'Sentrix ready in offline mode. Next: sudo bash keys.sh'
