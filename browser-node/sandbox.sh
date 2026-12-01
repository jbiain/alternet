useradd --system --create-home --home-dir /var/lib/unklab --shell /usr/sbin/nologin unklab && chmod 700 /var/lib/unklab; echo "nameserver 1.1.1.1" > /etc/unklab-resolv.conf
cat > /root/unklab.sh <<"EOF"
#!/bin/sh
t=$1; shift
exec systemd-run --quiet --pipe --wait --collect --uid=unklab --gid=unklab \
 -p MemoryMax=400M -p MemorySwapMax=700M -p CPUQuota=50% -p CPUWeight=20 -p TasksMax=128 -p RuntimeMaxSec=$t -p OOMScoreAdjust=900 \
 -p NoNewPrivileges=yes -p CapabilityBoundingSet= -p ProtectSystem=strict -p PrivateTmp=yes -p PrivateDevices=yes -p ProtectProc=invisible \
 -p ProtectKernelTunables=yes -p ProtectKernelModules=yes -p ProtectControlGroups=yes -p RestrictSUIDSGID=yes \
 -p "TemporaryFileSystem=/var:ro /opt:ro /srv:ro /home:ro /root:ro /etc/alternet:ro" -p BindPaths=/var/lib/unklab \
 -p BindReadOnlyPaths=/etc/unklab-resolv.conf:/etc/resolv.conf -p IPAddressDeny="127.0.0.0/8 ::1/128 169.254.0.0/16 10.0.0.0/8 172.16.0.0/12 192.168.0.0/16" \
 -p WorkingDirectory=/var/lib/unklab --setenv=HOME=/var/lib/unklab "$@"
EOF
chmod 700 /root/unklab.sh
