#!/usr/bin/env bash
# Take or return a Unity Personal license seat in CI, with the licensing client
# in GameCI's unityci/editor image:
#
#   tools/unity_license.sh check
#   tools/unity_license.sh activate
#   tools/unity_license.sh deactivate
#
# check runs on any runner and sets the step output present=true when the
# secrets are there. In this repo, outside a pull request, it fails without
# them, so a missing secret can't pass as a skipped test. Pull requests from
# forks get no secrets, so there it warns and the Unity steps skip.
#
# All three read UNITY_EMAIL and UNITY_PASSWORD. The account can't use MFA, since
# the client can't answer the prompt. Both jobs in .github/workflows/unity.yml
# use this, inside the editor image.
set -euo pipefail

if [ "${1:-}" = check ]; then
  if [ -n "${UNITY_EMAIL:-}" ] && [ -n "${UNITY_PASSWORD:-}" ]; then
    echo "present=true" >> "$GITHUB_OUTPUT"
  elif [ "$GITHUB_REPOSITORY" = aic3/auto_rover ] && [ "$GITHUB_EVENT_NAME" != pull_request ]; then
    echo "::error::UNITY_EMAIL or UNITY_PASSWORD isn't set, so the Unity jobs can't run (unity/README.md)"
    exit 1
  else
    echo "::warning::No Unity license secrets in this fork or fork pull request, so the Unity jobs were skipped"
  fi
  exit 0
fi

client="$(find /opt/unity -type f -name Unity.Licensing.Client 2>/dev/null | head -n 1)"
case "${1:-}" in
  activate)
    if [ -z "$client" ]; then echo "::error::no Unity.Licensing.Client in the image"; exit 1; fi
    "$client" --activate-all --include-personal --username "$UNITY_EMAIL" --password "$UNITY_PASSWORD" 2>&1 | tee /tmp/activate.log
    # A new seat reports ASSIGN_SEAT and a seat this machine already holds
    # reports SameMachine. Both mean it worked.
    grep -Eq 'ASSIGN_SEAT|SameMachine' /tmp/activate.log || { echo "::error::Unity didn't give this run a license seat"; exit 1; }
    ;;
  deactivate)
    # A seat that isn't returned stays taken until Unity frees it, so warn
    # loudly, but don't fail a run whose tests passed.
    [ -n "$client" ] || exit 0
    "$client" --deactivate-all --username "$UNITY_EMAIL" --password "$UNITY_PASSWORD" \
      || echo "::warning::Couldn't return the Unity license seat. If later runs can't get one, return it at id.unity.com."
    ;;
  *)
    echo "usage: tools/unity_license.sh check|activate|deactivate" >&2
    exit 2
    ;;
esac
