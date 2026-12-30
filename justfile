set shell := ["bash", "-euo", "pipefail", "-c"]
set positional-arguments

root_dir := justfile_directory()

# The one gate: scan this repository for private names, then run the tests with coverage against the agent-fleet checkout this folder sits in.
ci: scan-private test
    @:

# Run pytest with the given arguments from the parent agent-fleet checkout, with the dev-time test tools from uv.
run *ARGS:
    #!/usr/bin/env bash
    set -euo pipefail
    cd "{{ root_dir }}/.."
    [ -f docs/specs/agent-fleet-lib.md ] || { echo "Error: run inside an agent-fleet checkout as its tests/ submodule." >&2; exit 1; }
    uv run --no-project --with pytest --with pytest-bdd --with coverage --with pylint python3 -m pytest -c tests/pytest.ini "$@"

# Run every test with line and branch coverage over the skill code; the bar is 100 percent (.coveragerc).
test:
    #!/usr/bin/env bash
    set -euo pipefail
    cd "{{ root_dir }}/.."
    [ -f docs/specs/agent-fleet-lib.md ] || { echo "Error: run inside an agent-fleet checkout as its tests/ submodule." >&2; exit 1; }
    # Coverage has nothing to report until a skill holds Python code; from then on the report and its floor apply.
    if [ -n "$(git ls-files -co --exclude-standard -- 'agent-fleet/**/*.py' 'agent-fleet-lib/**/*.py' 'decision-log/**/*.py' 'herdr/**/*.py' 'task-management/**/*.py' 'work-log/**/*.py')" ]; then
      report='coverage report --rcfile=tests/.coveragerc'
    else
      report='echo "test: no skill code to measure yet"'
    fi
    uv run --no-project --with pytest --with pytest-bdd --with coverage --with pylint bash -c "coverage run --rcfile=tests/.coveragerc -m pytest -c tests/pytest.ini tests && $report"

# Fail when a committed file holds a home-folder path with a user name or a private name; prints file names only.
scan-private:
    #!/usr/bin/env bash
    set -euo pipefail
    cd "{{ root_dir }}"
    mapfile -d '' files < <(git ls-files -z -co --exclude-standard)
    # grep exits 1 for no match; anything higher is a read or pattern error and fails the scan.
    list() {
        local status=0 out
        out=$(mktemp)
        grep -lZE "$@" -- "${files[@]}" > "$out" || status=$?
        [ "$status" -le 1 ] || { rm -f "$out"; echo "Error: scan-private could not read the files or the patterns." >&2; exit 2; }
        listed=()
        mapfile -d '' listed < "$out"
        rm -f "$out"
    }
    home='/(home|Users)/[A-Za-z0-9._-]+'
    sample='^/(home|Users)/(me|user|example)/?$'
    list "$home"
    hits=()
    for f in "${listed[@]}"; do
        found=$(grep -oE "$home/?" -- "$f") || { echo "Error: scan-private could not read $f." >&2; exit 2; }
        if grep -qvE "$sample" <<<"$found"; then hits+=("$f"); fi
    done
    if [ "${#hits[@]}" -gt 0 ]; then
        printf '%s\n' "${hits[@]}"
        echo "Error: a home-folder path with a user name is committed in the files above." >&2
        exit 1
    fi
    patterns="${PRIVATE_PATTERNS_FILE:-${XDG_CONFIG_HOME:-$HOME/.config}/agent-fleet/private-patterns.txt}"
    if [ -f "$patterns" ]; then
        list -f "$patterns"
        if [ "${#listed[@]}" -gt 0 ]; then
            printf '%s\n' "${listed[@]}"
            echo "Error: a private name is committed in the files above." >&2
            exit 1
        fi
    elif [ -n "${CI:-}" ]; then
        echo "Error: scan-private: no pattern file in CI; set the PRIVATE_PATTERNS secret." >&2
        exit 1
    else
        echo "scan-private: skipped: no pattern file at $patterns"
    fi
