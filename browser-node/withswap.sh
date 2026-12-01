#!/bin/sh
# runs as root: temporary swap for the sandbox only, removed on any exit
URL=$1; UNITS="alternet-gateway alternet-app alternet-relay caddy ssh"
OLD=$(cat /proc/sys/vm/swappiness)
cleanup() {
  swapoff /swap-unklab 2>/dev/null; rm -f /swap-unklab
  sysctl -qw vm.swappiness=$OLD
  for u in $UNITS; do rm -f /run/systemd/system.control/$u.service.d/50-MemorySwapMax.conf; done
  systemctl daemon-reload
  echo "cleanup: swap=[$(swapon --noheadings)] swappiness=$(cat /proc/sys/vm/swappiness)"
}
trap cleanup EXIT INT TERM HUP
[ -e /swap-unklab ] && { echo "swap file already exists"; exit 1; }
for u in $UNITS; do systemctl set-property --runtime $u.service MemorySwapMax=0; done
fallocate -l 1G /swap-unklab && chmod 600 /swap-unklab && mkswap -q /swap-unklab && sysctl -qw vm.swappiness=10 && swapon /swap-unklab || exit 1
swapon
/root/unklab.sh 480 /var/lib/unklab/node/bin/node /var/lib/unklab/build.mjs build "$URL"
echo "build exit $?"
free -m
