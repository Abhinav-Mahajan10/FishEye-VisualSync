#!/bin/bash
# The single-stream download (dl_rw_rgb_all.sh) can drop to < 0.5 MB/s on a long-lived connection,
# while parallel range requests reach ~40 MB/s. Fetch the 4 archive parts (32.3 GB) in 256 MB
# range chunks over 16 connections, then extract the same 18 sequences locally.
set -e
cd "$(dirname "$0")/../data/raw"
mkdir -p rw_rgb_archive && cd rw_rgb_archive
U=https://unrealego.mpi-inf.mpg.de/data/UnrealEgoData_rw_test_rgb/studio/studio.tar.gz
C=268435456
jobs=()
for p in 000 001 002 003; do
  L=$(curl -sI "$U$p" | awk 'tolower($1)=="content-length:"{print $2+0}')
  n=$(( (L + C - 1) / C ))
  for ((k=0; k<n; k++)); do
    s=$((k*C)); e=$(( s + C - 1 < L - 1 ? s + C - 1 : L - 1 ))
    jobs+=("$p $k $s $e")
  done
done
echo "${#jobs[@]} chunks"
printf '%s\n' "${jobs[@]}" | xargs -P 16 -L 1 bash -c '
  f=$(printf "%s.%04d" $0 $1); want=$(( $3 - $2 + 1 ))
  for t in 1 2 3 4 5 6; do
    [ -f $f ] && [ $(stat -c %s $f) -eq $want ] && exit 0
    curl -s -f -r $2-$3 -o $f "'"$U"'$0" || true
  done
  echo "FAILED $f" >&2; exit 1'
echo "download complete $(date)"
cd ../rw_test_rgb
cat ../rw_rgb_archive/*.* | tar xzf - --wildcards \
    'studio/2023_01_17/S1/seq_3-0-9/*' 'studio/2023_01_17/S1/seq_3-1-10/*' 'studio/2023_01_17/S1/seq_3-0-56/*' 'studio/2023_01_17/S1/seq_1-1-0/*' \
    'studio/2023_08_23/S9/seq_1-0-0/*' 'studio/2023_08_23/S9/seq_1-1-9/*' 'studio/2023_08_23/S9/seq_1-1-10/*' 'studio/2023_08_23/S9/seq_1-1-7/*' \
    'studio/2023_08_25/S11/seq_1-1-13/*' 'studio/2023_08_25/S11/seq_1-1-11/*' 'studio/2023_08_25/S11/seq_1-1-12/*' 'studio/2023_08_25/S11/seq_1-1-16/*' \
    'studio/2023_01_17/S1/seq_3-0-53/*' 'studio/2023_01_17/S1/seq_1-2-0/*' \
    'studio/2023_08_23/S9/seq_1-1-2/*' 'studio/2023_08_23/S9/seq_1-0-33/*' \
    'studio/2023_08_25/S11/seq_1-1-7/*' 'studio/2023_08_25/S11/seq_1-1-0/*'
echo "EXTRACT DONE $(date)"
