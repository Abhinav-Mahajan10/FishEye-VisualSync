#!/bin/bash
# Stream the 4-part RW test RGB archive (~40 GB) and keep only a few sequences.
cd "$(dirname "$0")/../data/raw/rw_test_rgb"
U=https://unrealego.mpi-inf.mpg.de/data/UnrealEgoData_rw_test_rgb/studio/studio.tar.gz
( for i in 000 001 002 003; do curl -s -f --retry 5 "$U$i" || echo "CURL FAIL $i" >&2; done ) | \
  tar xzf - --wildcards 'studio/2023_01_17/S1/seq_3-0-9/*' 'studio/2023_08_23/S9/seq_1-0-0/*' 'studio/2023_08_25/S11/seq_1-1-13/*'
echo "DONE rc=$? $(date)"
