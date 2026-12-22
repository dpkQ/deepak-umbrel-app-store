#!/bin/sh
set -eu
apk add --no-cache samba-server samba-client samba-common-tools fuse3 >/dev/null
id telegram >/dev/null 2>&1 || adduser -D -H -u 1500 telegram
id setup >/dev/null 2>&1 || adduser -D -H -u 1501 setup
mkdir -p /state/private /state/cache /run/samba /mnt/drive /etc/samba
chown setup:setup /state/private
chmod 700 /state/private /state/cache
chmod 000 /mnt/drive
python /opt/bridge/install.py
exec python -u /opt/bridge/bridge.py
