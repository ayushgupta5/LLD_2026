#!/bin/zsh
# PLAY BUTTON: double-click in Finder.
# Scans every company's public job board (read-only), saves an Excel export,
# rebuilds the dashboard and opens it in your browser. It never applies or
# submits anything: you apply yourself from the dashboard's links.
cd "${0:A:h}" || exit 1
if [[ ! -x .venv/bin/python ]]; then
  echo "The .venv folder is missing. See JOB_SEARCH_README.md, section 'First-time setup'."
  read -k1 "?Press any key to close."; exit 1
fi
.venv/bin/python -m autoapply daily "$@"
rc=$?
echo
if [[ $rc -eq 0 ]]; then echo "Done. The dashboard is open in your browser."; else echo "Finished with errors (code $rc). See the messages above."; fi
[[ -t 0 ]] && read -k1 "?Press any key to close this window."
exit $rc
