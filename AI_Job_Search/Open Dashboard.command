#!/bin/zsh
# Opens the dashboard from the last scan, without scanning (instant, offline).
cd "${0:A:h}" || exit 1
.venv/bin/python -m autoapply daily --no-scan "$@"
