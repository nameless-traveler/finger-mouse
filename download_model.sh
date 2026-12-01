#!/bin/sh
# Download the hand tracking model into the project folder.
set -eu
cd "$(dirname "$0")"
if [ -s hand_landmarker.task ]; then
    echo "hand_landmarker.task is already here."
    exit 0
fi
wget -O hand_landmarker.task.part https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task
mv hand_landmarker.task.part hand_landmarker.task
