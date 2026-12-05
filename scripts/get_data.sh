#!/usr/bin/env bash
# Pulls the organizers' bridges data into ./data (data/ is gitignored, so nobody commits 134 MB)
set -e
cd "$(dirname "$0")/.."
if [ ! -d data/bridges.sqlite ] && [ ! -f data/bridges.sqlite ]; then
  rm -rf /tmp/grokathon-src
  git clone --depth 1 https://github.com/Enlaye/Grokathon.git /tmp/grokathon-src
  mkdir -p data
  cp -r /tmp/grokathon-src/data/bridges/. data/
fi
echo "Data ready in ./data"
