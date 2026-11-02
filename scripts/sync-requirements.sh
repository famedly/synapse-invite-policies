#!/usr/bin/env bash
# Copy the user-policies requirements from the ehex repo at identical relative paths.
set -euo pipefail
ehex=${1:?usage: sync-requirements.sh EHEX_DIR}
here=$(cd "$(dirname "$0")/.." && pwd)
python3 "$ehex/scripts/requirements/generate.py" --check
mkdir -p "$here/docs/de/requirements" "$here/scripts/requirements/generated/user-policies"
cp "$ehex/docs/de/requirements/user-policies.md" "$here/docs/de/requirements/"
rm -f "$here"/scripts/requirements/generated/user-policies/*.toml
cp "$ehex"/scripts/requirements/generated/user-policies/*.toml "$here/scripts/requirements/generated/user-policies/"
