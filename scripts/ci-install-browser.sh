#!/usr/bin/env bash
# Temporary GitHub-hosted Ubuntu runner only. Never change production systems.
set -euo pipefail
if [[ -z "${GITHUB_ACTIONS:-}" || "${RUNNER_OS:-}" != Linux ]]; then
  echo "This helper is for GitHub Actions Linux runners only" >&2
  exit 1
fi
# Playwright's apt-get update can fail on an unrelated, preinstalled MS feed.
# Disable only the dedicated Ubuntu 24.04 Microsoft prod source when present.
for source in /etc/apt/sources.list.d/microsoft-prod.list /etc/apt/sources.list.d/microsoft-prod.sources; do
  if [[ -f "$source" ]] && grep -Fq 'https://packages.microsoft.com/ubuntu/24.04/prod' "$source"; then
    echo "Disabling unrelated Microsoft prod source on ephemeral runner: $source"
    sudo mv "$source" "$source.disabled"
  fi
done
if [[ "${1:-}" == --fonts ]]; then
  shift
  sudo apt-get -o Acquire::Retries=3 update
  sudo apt-get -o Acquire::Retries=3 install -y ffmpeg fonts-noto-cjk
fi
[[ $# -gt 0 ]] || exit 2
for attempt in 1 2 3; do
  if python -m playwright install --with-deps "$@"; then exit 0; fi
  echo "Browser installation attempt $attempt failed" >&2
  if [[ "$attempt" != 3 ]]; then sleep "$((attempt * 5))"; fi
done
exit 1
