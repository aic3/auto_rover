#!/usr/bin/env bash
# Take or return a Unity Personal license seat in CI, with the licensing client
# in GameCI's unityci/editor image:
#
#   tools/unity_license.sh activate
#   tools/unity_license.sh deactivate
#
# Both read UNITY_EMAIL and UNITY_PASSWORD. The account can't use MFA, since
# the client can't answer the prompt. Both jobs in .github/workflows/unity.yml
# use this, inside the editor image.
set -euo pipefail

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
    echo "usage: tools/unity_license.sh activate|deactivate" >&2
    exit 2
    ;;
esac
