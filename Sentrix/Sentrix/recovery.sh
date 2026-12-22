#!/bin/bash
set -euo pipefail
[[ $EUID == 0 ]] || exit 1
umask 077
testdb=sentrix148_check_$(openssl rand -hex 6)
dump=/root/$testdb.sql
[[ $(df -Pm /root | awk 'END{print $4}') -gt 250 ]] || exit 1
if systemctl is-active --quiet sentrix148;then
 systemctl stop sentrix148
 trap 'systemctl start sentrix148' EXIT
fi
mysqldump --single-transaction --no-tablespaces --no-create-db sentrix148 > "$dump"
test -s "$dump"
mysql -e "CREATE DATABASE $testdb CHARACTER SET utf8mb4"
mysql "$testdb" < "$dump"
tmp=$(mktemp -d)
for table in samples runs;do
 for database in sentrix148 "$testdb";do
   mysql -N -B "$database" -e "SELECT id,HEX(payload) FROM $table ORDER BY id" > "$tmp/$database"
 done
 cmp "$tmp/sentrix148" "$tmp/$testdb"
 echo "$table: $(wc -l < "$tmp/sentrix148") rows match"
done
rm -f "$tmp/sentrix148" "$tmp/$testdb"
rmdir "$tmp"
mysql -e "DROP DATABASE $testdb"
echo "Verified isolated restore. Backup retained: $dump"
