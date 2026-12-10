#!/bin/sh
# Équivalent de `dvc repro` + promotion, utilisé dans Docker et en CI.
set -e
python -m reco.data download
python -m reco.data prepare
python -m reco.train
python -m reco.evaluate
python -m reco.promote
