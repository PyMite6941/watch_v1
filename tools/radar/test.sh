#!/bin/sh
# Builds and runs the radar touchpad tests on a PC (needs g++).
set -e
cd "$(dirname "$0")"
g++ -std=c++17 -Wall -Wno-unused-function -Imock -I../../firmware/watch_v1 gesture_test.cpp -o /tmp/radar_gesture_test
/tmp/radar_gesture_test
