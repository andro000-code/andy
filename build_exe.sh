#!/usr/bin/env bash
set -e

cd "$(dirname "$0")"

python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt
python3 -m pip install pyinstaller

rm -rf build dist
pyinstaller --noconfirm --windowed --onefile --name CheckServer main.py

echo "생성 완료: dist/CheckServer"
