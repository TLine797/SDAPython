#!/usr/bin/env bash

echo "Installing dependencies for Steam SDA GUI..."

if command -v dnf >/dev/null 2>&1; then
    sudo dnf install -y python3 python3-tkinter
elif command -v apt >/dev/null 2>&1; then
    sudo apt install -y python3 python3-tk python3-pip
fi

python3 -m pip install --user --upgrade pip

echo "Done."
