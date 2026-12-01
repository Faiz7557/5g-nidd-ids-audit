#!/usr/bin/env bash
# Usage: dl.sh <out_file> <package_name> <expected_size>
# Server Fairdata tidak mendukung resume (selalu 200, tanpa Range), jadi tiap percobaan mulai dari awal.
out=$1; pkg=$2; want=$3
for i in 1 2 3; do
  rm -f "$out"
  url=$(curl -s -m 60 -X POST -H "Content-Type: application/json" \
    -d "{\"cr_id\":\"9d13ef28-2ca7-44b0-9950-225359afac65\",\"package\":\"$pkg\"}" \
    https://etsin.fairdata.fi/api/download/authorize | python -c "import sys,json;print(json.load(sys.stdin)['url'])")
  curl -s -L --speed-limit 500 --speed-time 120 -o "$out" "$url"
  [ "$(stat -c%s "$out" 2>/dev/null || echo 0)" -ge "$want" ] && break
done
echo "$out $(stat -c%s "$out")/$want $(sha256sum "$out" | cut -d' ' -f1)"
