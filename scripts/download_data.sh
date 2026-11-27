#!/bin/bash
# Annotation-only download (no RGB). ~250 MB transfer, ~1.7 GB extracted.
set -e
cd "$(dirname "$0")/../data/raw"
mkdir -p ue2_test_pose rw_test_pose
B=https://unrealego.mpi-inf.mpg.de/data
(cd rw_test_pose && curl -s -f $B/UnrealEgoData_rw_test_pose/studio/studio.tar.gz000 | tar xzf -)
cd ue2_test_pose
for env in ModularBuilding_Demo_Scene ModernChinese_Scene ArchVisInterior_ArchVis_RT \
           SubwayTrain_Demonstration JapaneseRestaurant_02 Lab_Scene; do
  curl -s -f $B/UnrealEgoData2_test_pose/$env/$env.tar.gz000 | tar xzf -
done
