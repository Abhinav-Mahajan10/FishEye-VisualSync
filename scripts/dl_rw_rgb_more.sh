#!/bin/bash
# Round 5: stream the 4-part RW test RGB archive (~40 GB) again and keep 9 more sequences
# (top 3 per subject by limb-motion score in results/selected_rw.json, beyond the 3 already here).
cd "$(dirname "$0")/../data/raw/rw_test_rgb"
U=https://unrealego.mpi-inf.mpg.de/data/UnrealEgoData_rw_test_rgb/studio/studio.tar.gz
( for i in 000 001 002 003; do curl -s -f --retry 5 "$U$i" || echo "CURL FAIL $i" >&2; done ) | \
  tar xzf - --wildcards \
    'studio/2023_01_17/S1/seq_3-1-10/*' 'studio/2023_01_17/S1/seq_3-0-56/*' 'studio/2023_01_17/S1/seq_1-1-0/*' \
    'studio/2023_08_23/S9/seq_1-1-9/*' 'studio/2023_08_23/S9/seq_1-1-10/*' 'studio/2023_08_23/S9/seq_1-1-7/*' \
    'studio/2023_08_25/S11/seq_1-1-11/*' 'studio/2023_08_25/S11/seq_1-1-12/*' 'studio/2023_08_25/S11/seq_1-1-16/*'
echo "DONE rc=$? $(date)"
