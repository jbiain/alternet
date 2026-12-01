#!/bin/sh
# Build the saved machine (vm.snap.gz) for the browser node. Run as root on Ubuntu 24.04:
#     sudo sh browser-node/build-snapshot.sh [output file, default ./vm.snap.gz]
# Downloads and the build run as a temporary unprivileged user inside a capped systemd sandbox that cannot reach local
# networks. 1 GB of temporary swap is added. User, swap, sandbox folder and settings are removed on any exit.
#
# Optional settings, as environment variables (with sudo: sudo env NAME=value sh ...):
#   WORK            sandbox folder, must not exist; created and later removed        (/var/lib/unklab)
#   SWAP_FILE       temporary swap file, must not exist                              (/swap-unklab)
#   SOURCE_DIR      checkout whose alternet/*.py goes into the machine     (the one holding this script)
#   CLIENT_URL      take the client from this https .tgz holding alternet/ instead   (not set)
#   CLIENT_SHA256   required hash of that .tgz; without it the hash is only printed  (not set)
#   NO_SWAP_UNITS   services that must not be swapped out during the build
#   DNS             public DNS server used inside the sandbox                        (1.1.1.1)
#   BUILD_SECONDS   time limit of the build step                                     (600)
set -eu
umask 022

NODE_VERSION=v24.23.0
NODE_SHA256_X64=2fc22187ff0f84142061112bb34fa8e1f5161172f0735b8aa98ba45917fa2369
NODE_SHA256_ARM64=2887a787e600588c0bac69748f8544b5627aff1e6957634225e6f59940297d7b
UNKERNEL=0.3.0-261130-3ef745b
UNKERNEL_SHA512=ba4819aabbe45c2aba675bc4c7573a95bc667bc0fcee9bdb4c711767d7803ea9258361a4a00ea3a22d8807276857fd99e0c818c0f20957cb8e418dc5c032c83c
ALPINE_SHA256=b7f5c84d35dbcb999a8b59e57928fc3411e5f153d7cbf8422dd8efee60da15af
RNS_URL=https://files.pythonhosted.org/packages/6a/5a/ee933b9f465040039286ffa76c5e509f334b61014061cdc1b0e46bcb3753/rns-1.5.7-py3-none-any.whl
RNS_SHA256=0e4aaf8cc47f770da34572d2215b45fea900e104b009551600eb9741a41faddf

HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
OUT=${1:-vm.snap.gz}
WORK=${WORK:-/var/lib/unklab}
SWAP_FILE=${SWAP_FILE:-/swap-unklab}
SOURCE_DIR=${SOURCE_DIR:-$HERE/..}
CLIENT_URL=${CLIENT_URL:-}
CLIENT_SHA256=${CLIENT_SHA256:-}
NO_SWAP_UNITS=${NO_SWAP_UNITS-"alternet-gateway alternet-app alternet-relay caddy ssh"}
DNS=${DNS:-1.1.1.1}
BUILD_SECONDS=${BUILD_SECONDS:-600}
USER_NAME=unklab

die() { echo "build-snapshot: $*" >&2; exit 1; }
step() { echo; echo "== $*"; }

plain_path() {            # an absolute path of ordinary characters: it goes into commands that run as root
    case $2 in /*) ;; *) die "$1 must be an absolute path: $2" ;; esac
    case $2 in *[!A-Za-z0-9_./-]*|*//*|*/./*|*/../*|*/.|*/..|*/) die "$1 has characters or parts that are not allowed: $2" ;; esac
}
plain_url() {
    case $2 in https://*) ;; *) die "$1 must start with https://" ;; esac
    case $2 in *[!A-Za-z0-9:/._~%?=\&+-]*) die "$1 has characters that are not allowed" ;; esac
}

# ---- checks that change nothing
[ "$(id -u)" = 0 ] || die "run this as root"
[ -d /run/systemd/system ] || die "this needs a Linux host running systemd (written for Ubuntu 24.04)"
[ -f /sys/fs/cgroup/cgroup.controllers ] || die "this needs cgroup v2, or the memory and network limits would not apply"
for c in systemd-run systemctl useradd userdel curl sha256sum sha512sum tar xz gzip find fallocate mkswap swapon swapoff sysctl hostname; do
    command -v "$c" >/dev/null 2>&1 || die "missing command: $c (on Ubuntu: apt-get install curl xz-utils)"
done
case $(uname -m) in
    x86_64) ARCH=x64; NODE_SHA256=$NODE_SHA256_X64 ;;
    aarch64) ARCH=arm64; NODE_SHA256=$NODE_SHA256_ARM64 ;;
    *) die "unsupported processor: $(uname -m)" ;;
esac
plain_path WORK "$WORK"
plain_path SWAP_FILE "$SWAP_FILE"
case $WORK/ in /tmp/*|/var/tmp/*|/dev/*|/proc/*|/sys/*|/run/*) die "WORK cannot be under $WORK: the sandbox hides or replaces it" ;; esac
[ ! -e "$WORK" ] && [ ! -L "$WORK" ] || die "$WORK already exists. If an earlier run was killed, see 'Leftovers' in browser-node/README.md"
[ -d "$(dirname "$WORK")" ] || die "the folder above $WORK does not exist"
[ ! -e "$SWAP_FILE" ] && [ ! -L "$SWAP_FILE" ] || die "swap file $SWAP_FILE already exists"
! id "$USER_NAME" >/dev/null 2>&1 || die "user $USER_NAME already exists. If an earlier run was killed, see 'Leftovers' in browser-node/README.md"
case $DNS in ""|*[!0-9a-fA-F.:]*) die "DNS must be an IP address" ;; esac
case $BUILD_SECONDS in ""|*[!0-9]*) die "BUILD_SECONDS must be a number" ;; esac
for u in $NO_SWAP_UNITS; do case $u in *[!A-Za-z0-9_.@-]*) die "bad unit name: $u" ;; esac; done
case $OUT in /*) ;; *) OUT=$(pwd)/$OUT ;; esac
[ -d "$(dirname "$OUT")" ] || die "the folder for $OUT does not exist"
[ ! -e "$OUT" ] && [ ! -L "$OUT" ] || die "$OUT already exists; remove it or name another output file"
for f in build.mjs preload.py; do [ -f "$HERE/$f" ] || die "missing $HERE/$f"; done
if [ -n "$CLIENT_URL" ]; then
    plain_url CLIENT_URL "$CLIENT_URL"
    case $CLIENT_SHA256 in *[!0-9a-f]*) die "CLIENT_SHA256 must be 64 lower-case hex digits" ;; esac
    [ -z "$CLIENT_SHA256" ] || [ ${#CLIENT_SHA256} = 64 ] || die "CLIENT_SHA256 must be 64 lower-case hex digits"
else
    [ -f "$SOURCE_DIR/alternet/cli.py" ] || die "no Alternet checkout at $SOURCE_DIR (set SOURCE_DIR or CLIENT_URL)"
fi
free_kb=$(awk '/^MemAvailable:/ {print $2}' /proc/meminfo)
[ "${free_kb:-0}" -ge 400000 ] || echo "warning: less than 400 MB of memory is free; the build may fail" >&2

# ---- from here on every exit cleans up what this run created
MADE_WORK= MADE_USER= MADE_SWAP= OLD_SWAPPINESS= CHANGED_UNITS= PART=
cleanup() {
    rc=$?
    trap '' INT TERM HUP PIPE
    set +e
    echo; echo "== cleaning up"
    systemctl stop "unklab-build-$$-*.service" 2>/dev/null
    if [ -n "$MADE_SWAP" ]; then
        swapoff "$SWAP_FILE" 2>/dev/null
        if grep -q "^$(readlink -f "$SWAP_FILE") " /proc/swaps; then
            echo "WARNING: could not turn off $SWAP_FILE. Run: swapoff $SWAP_FILE && rm $SWAP_FILE" >&2
        else
            rm -f "$SWAP_FILE"
        fi
    fi
    [ -z "$OLD_SWAPPINESS" ] || sysctl -qw "vm.swappiness=$OLD_SWAPPINESS"
    if [ -n "$CHANGED_UNITS" ]; then
        for u in $CHANGED_UNITS; do rm -f "/run/systemd/system.control/$u.service.d/50-MemorySwapMax.conf"; done
        systemctl daemon-reload
    fi
    [ -z "$PART" ] || rm -f "$PART"
    [ -z "$MADE_USER" ] || userdel "$USER_NAME" || echo "WARNING: could not remove user $USER_NAME" >&2
    [ -z "$MADE_WORK" ] || rm -rf --one-file-system "$WORK"
    echo "cleanup done: swap=[$(swapon --noheadings)] swappiness=$(cat /proc/sys/vm/swappiness)"
    exit "$rc"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
trap 'exit 129' HUP

step "creating the sandbox in $WORK"
# in/ belongs to root and is read-only for the sandbox; w/ is the only place the sandbox user can write
mkdir -m 755 "$WORK"; MADE_WORK=1
mkdir -m 755 "$WORK/in"
useradd --system --user-group --no-create-home --home-dir "$WORK/w" --shell /usr/sbin/nologin "$USER_NAME"; MADE_USER=1
mkdir -m 700 "$WORK/w"
chown "$USER_NAME:$USER_NAME" "$WORK/w"
cp "$HERE/build.mjs" "$HERE/preload.py" "$WORK/in/"
echo "nameserver $DNS" > "$WORK/in/resolv.conf"
if [ -z "$CLIENT_URL" ]; then
    # only ordinary .py files below alternet/: no links, keys, homes or other local files
    (cd "$SOURCE_DIR" && find alternet -type f -name '*.py' -print0 | tar --null --no-recursion -czf "$WORK/in/client.tgz" -T -)
    CLIENT=$WORK/in/client.tgz
    echo "client: alternet/*.py from $SOURCE_DIR"
else
    CLIENT=$WORK/w/client.tgz
    echo "client: $CLIENT_URL"
fi

cat > "$WORK/in/fetch.sh" <<'EOF'
# runs inside the sandbox, as the unprivileged user
set -eu
cd "$HOME"
get() {                   # url file size-limit
    curl -fsSL --proto =https --retry 5 --retry-all-errors --connect-timeout 20 --max-time 300 --max-filesize "$3" -o "$2" "$1"
}
refuse() { echo "hash mismatch, refused: $1" >&2; exit 1; }
sha256_is() { [ "$(sha256sum < "$1" | cut -d' ' -f1)" = "$2" ]; }

F=node-$NODE_VERSION-linux-$ARCH.tar.xz
echo "Node $NODE_VERSION"
get "https://nodejs.org/dist/$NODE_VERSION/$F" "$F" 100000000
sha256_is "$F" "$NODE_SHA256" || refuse "$F"
mkdir node pkg
tar xJf "$F" -C node --strip-components=1
rm "$F"

echo "unkernel $UNKERNEL"
get "https://registry.npmjs.org/unkernel/-/unkernel-$UNKERNEL.tgz" u.tgz 32000000
[ "$(sha512sum < u.tgz | cut -d' ' -f1)" = "$UNKERNEL_SHA512" ] || refuse unkernel
tar xzf u.tgz -C pkg --strip-components=1
rm u.tgz

echo "Alpine image"
# the release download fails now and then ("618 jwt:expired"); the mirror is held to the same hash
get "https://github.com/pithings/unkernel/releases/download/v$UNKERNEL/alpine.erofs" alpine.erofs 16000000 \
    || get https://y-0-x.com/lab/alpine.erofs alpine.erofs 16000000
sha256_is alpine.erofs "$ALPINE_SHA256" || refuse alpine.erofs

if [ -n "$CLIENT_URL" ]; then
    echo "Alternet client"
    get "$CLIENT_URL" client.tgz 1000000
    if [ -n "$CLIENT_SHA256" ]; then
        sha256_is client.tgz "$CLIENT_SHA256" || refuse client.tgz
    else
        echo "warning: client not checked against a hash. Its SHA-256 is $(sha256sum < client.tgz | cut -d' ' -f1)"
    fi
fi
EOF
chmod 644 "$WORK"/in/*

DENY="127.0.0.0/8 ::1/128 0.0.0.0/8 169.254.0.0/16 10.0.0.0/8 172.16.0.0/12 192.168.0.0/16 100.64.0.0/10 fc00::/7 fe80::/10"
for a in $(hostname -I); do DENY="$DENY $a"; done          # this host's own addresses too
HIDE=
for d in /var /opt /srv /home /root /etc/alternet; do [ ! -d "$d" ] || HIDE="$HIDE $d:ro"; done
N=0
sandbox() {               # seconds command...
    t=$1; shift
    N=$((N + 1))
    systemd-run --quiet --pipe --wait --collect --unit="unklab-build-$$-$N" --uid="$USER_NAME" --gid="$USER_NAME" \
        -p MemoryMax=400M -p MemorySwapMax=700M -p CPUQuota=50% -p CPUWeight=20 -p TasksMax=128 -p "RuntimeMaxSec=$t" \
        -p OOMScoreAdjust=900 -p NoNewPrivileges=yes -p CapabilityBoundingSet= -p ProtectSystem=strict -p PrivateTmp=yes \
        -p PrivateDevices=yes -p ProtectProc=invisible -p ProtectKernelTunables=yes -p ProtectKernelModules=yes \
        -p ProtectControlGroups=yes -p RestrictSUIDSGID=yes -p "TemporaryFileSystem=$HIDE" \
        -p "BindPaths=$WORK/w" -p "BindReadOnlyPaths=$WORK/in $WORK/in/resolv.conf:/etc/resolv.conf" \
        -p "IPAddressDeny=$DENY" -p "WorkingDirectory=$WORK/w" --setenv="HOME=$WORK/w" \
        --setenv="NODE_VERSION=$NODE_VERSION" --setenv="ARCH=$ARCH" --setenv="NODE_SHA256=$NODE_SHA256" \
        --setenv="UNKERNEL=$UNKERNEL" --setenv="UNKERNEL_SHA512=$UNKERNEL_SHA512" --setenv="ALPINE_SHA256=$ALPINE_SHA256" \
        --setenv="CLIENT_URL=$CLIENT_URL" --setenv="CLIENT_SHA256=$CLIENT_SHA256" \
        --setenv="UNKLAB_DIR=$WORK/w" --setenv="UNKLAB_PRELOAD=$WORK/in/preload.py" --setenv="UNKLAB_CLIENT=$CLIENT" \
        --setenv="RNS_URL=$RNS_URL" --setenv="RNS_SHA256=$RNS_SHA256" \
        "$@" </dev/null
}

step "fetching and checking inputs"
sandbox 900 /bin/sh "$WORK/in/fetch.sh"
size=$(wc -c < "$CLIENT")
[ "$size" -le 1000000 ] || die "the client archive is too large to send into the machine ($size bytes)"

step "adding temporary swap"
for u in $NO_SWAP_UNITS; do
    if systemctl is-active --quiet "$u.service"; then
        CHANGED_UNITS="$CHANGED_UNITS $u"
        systemctl set-property --runtime "$u.service" MemorySwapMax=0
    fi
done
MADE_SWAP=1
(umask 077; fallocate -l 1G "$SWAP_FILE")
chmod 600 "$SWAP_FILE"
mkswap -q "$SWAP_FILE"
OLD_SWAPPINESS=$(cat /proc/sys/vm/swappiness)
sysctl -qw vm.swappiness=10
swapon "$SWAP_FILE"
swapon

step "building the machine (a few minutes)"
sandbox "$BUILD_SECONDS" "$WORK/w/node/bin/node" "$WORK/in/build.mjs" build

step "compressing"
sandbox 600 /bin/sh -c 'gzip -9 -c vm.snap > vm.snap.gz'
# the sandbox has ended; still, take only an ordinary file of a sensible size from its folder
RESULT=$WORK/w/vm.snap.gz
[ -f "$RESULT" ] && [ ! -L "$RESULT" ] || die "no saved machine was produced"
[ "$(wc -c < "$RESULT")" -le 128000000 ] || die "the saved machine is larger than the 128 MB that can be installed"
PART=$(mktemp "$(dirname "$OUT")/.vm.snap.XXXXXX")
cat "$RESULT" > "$PART"
chmod 644 "$PART"
mv "$PART" "$OUT"
PART=

step "done"
echo "saved machine: $OUT"
sha256sum "$OUT"
echo "Copy it to the gate and run: alternet lab install --snapshot vm.snap.gz --force"
