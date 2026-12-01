set -e
cd /var/lib/unklab
B=https://nodejs.org/dist/latest-v24.x
curl -fsSL $B/SHASUMS256.txt -o sums
F=$(grep -o "node-v24[^ ]*-linux-x64.tar.xz" sums)
curl -fsSL $B/$F -o $F
grep " $F\$" sums | sha256sum -c -
mkdir -p node pkg && tar xJf $F -C node --strip-components=1 && rm $F
curl -fsSL https://registry.npmjs.org/unkernel/-/unkernel-0.3.0-261130-3ef745b.tgz -o u.tgz
want=$(curl -fsSL https://registry.npmjs.org/unkernel/0.3.0-261130-3ef745b | grep -o '"integrity":"[^"]*"' | cut -d'"' -f4)
[ "$want" = "sha512-$(openssl dgst -sha512 -binary u.tgz | openssl base64 -A)" ] && echo "unkernel checksum OK"
tar xzf u.tgz -C pkg --strip-components=1 && rm u.tgz
