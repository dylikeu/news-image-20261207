#!/usr/bin/env python3
"""Entry point: render the page, then copy it to /output/entry.png."""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    subprocess.run([sys.executable, os.path.join(HERE, "render.py")],
                   check=True)
    os.makedirs("/output", exist_ok=True)
    shutil.copyfile(os.path.join(HERE, "news.png"), "/output/entry.png")
    print("entry written: /output/entry.png")


if __name__ == "__main__":
    main()
