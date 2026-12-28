"""Runs a command and keeps everything it prints in a file: python naploz.py LOG COMMAND...
(under orzo.py on Windows the job has no window, so its messages would be lost)"""
import subprocess
import sys

with open(sys.argv[1], "ab", buffering=0) as f:
    sys.exit(subprocess.call(sys.argv[2:], stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT))
