set shell := ["bash", "-euo", "pipefail", "-c"]
set positional-arguments

root_dir := justfile_directory()

# The one gate: scan this repository for private names, then run the tests against the agent-fleet checkout this folder sits in.
ci: scan-private test
    @:

# Run every test with the standard library runner, from the parent agent-fleet checkout.
test:
    #!/usr/bin/env bash
    set -euo pipefail
    cd "{{ root_dir }}/.."
    [ -f docs/specs/agent-fleet-lib.md ] || { echo "Error: run inside an agent-fleet checkout as its tests/ submodule." >&2; exit 1; }
    python3 -m unittest discover -s tests -t . -p "test_*.py"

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
