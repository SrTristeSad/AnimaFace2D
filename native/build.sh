#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p desktop/native
${CXX:-g++} -O3 -std=c++17 -ffp-contract=off -DAF_STANDALONE -fPIC -fvisibility=hidden -shared src/animaface2d/engine/native/face.cpp native/files.cpp -o desktop/native/libaf_face.so
