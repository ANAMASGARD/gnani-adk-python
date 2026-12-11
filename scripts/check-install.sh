#!/usr/bin/env bash
# Usage: scripts/check-install.sh pip|uv|poetry|pdm|pipenv /absolute/package.whl|gnani-adk==VERSION
set -euo pipefail
manager=${1:?missing package manager}
spec=${2:?missing wheel, sdist or pinned distribution}
if [[ -f "$spec" ]]; then spec=$(realpath "$spec"); fi
smoke=$(realpath "$(dirname "$0")/consumer.py")
python=$(uv python find "${CHECK_PYTHON:-3.12}")
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
cd "$scratch"
unset VIRTUAL_ENV PYTHONPATH
export PIP_INDEX_URL=https://pypi.org/simple UV_DEFAULT_INDEX=https://pypi.org/simple
export PIP_DISABLE_PIP_VERSION_CHECK=1
case "$manager" in
  pip)
    uv venv --python "$python" --seed .venv
    .venv/bin/python -m pip --version
    .venv/bin/python -m pip install "$spec"
    ;;
  uv)
    uv --version
    uv init --bare --python "$python"
    uv add "$spec"
    ;;
  poetry|pdm)
    cat >pyproject.toml <<'EOF'
[project]
name = "consumer"
version = "0.0.0"
requires-python = ">=3.12,<3.13"
dependencies = []
EOF
    if [[ "$manager" == poetry ]]; then
      export POETRY_VIRTUALENVS_IN_PROJECT=true
      uvx --python "$python" poetry --version
      uvx --python "$python" poetry env use "$python"
      uvx --python "$python" poetry add "$spec"
    else
      uvx --python "$python" pdm --version
      uvx --python "$python" pdm venv create --with venv "$python"
      uvx --python "$python" pdm add "$spec"
    fi
    ;;
  pipenv)
    export PIPENV_VENV_IN_PROJECT=1 PIPENV_IGNORE_VIRTUALENVS=1 PIPENV_NOSPIN=1
    uvx --python "$python" pipenv --version
    uvx --python "$python" pipenv --python "$python" install "$spec"
    ;;
  *) echo "Unknown manager: $manager" >&2; exit 2 ;;
esac
.venv/bin/python "$smoke"
