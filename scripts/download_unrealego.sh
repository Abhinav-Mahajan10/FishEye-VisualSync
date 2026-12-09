#!/bin/bash
# UnrealEgo2 and UnrealEgo-RW test annotations (~250 MB, 1.7 GB extracted), then the RW test video of the
# sequences in results/sequences.json (streams the 40 GB archive, keeps 3.4 GB). From unrealego.mpi-inf.mpg.de.
set -ef
cd "$(dirname "$0")/.."
B=https://unrealego.mpi-inf.mpg.de/data
mkdir -p data/raw/ue2_test_pose data/raw/rw_test_pose data/raw/rw_test_rgb
curl -sf $B/UnrealEgoData_rw_test_pose/studio/studio.tar.gz000 | tar xzf - -C data/raw/rw_test_pose
for env in ModularBuilding_Demo_Scene ModernChinese_Scene ArchVisInterior_ArchVis_RT SubwayTrain_Demonstration \
           JapaneseRestaurant_02 Lab_Scene; do
  curl -sf $B/UnrealEgoData2_test_pose/$env/$env.tar.gz000 | tar xzf - -C data/raw/ue2_test_pose
done
seqs=$(python3 -c "import json; print(' '.join(s + '/*' for s in json.load(open('results/sequences.json'))['rw']))")
for i in 000 001 002 003; do curl -sf --retry 5 $B/UnrealEgoData_rw_test_rgb/studio/studio.tar.gz$i; done | \
  tar xzf - -C data/raw/rw_test_rgb --wildcards $seqs
