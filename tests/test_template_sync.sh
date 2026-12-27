#!/usr/bin/env bash
# tests/test_template_sync.sh: install the template into an empty project, change
# both sides, upgrade, and check that every case is handled as documented.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
SYNC="$ROOT/scripts/template_sync.py"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
fail() { echo "FAIL: $*" >&2; exit 1; }
sedi() { sed -i.bak "$1" "$2" && rm "$2.bak"; }   # GNU and BSD (macOS) sed

cp -rL "$ROOT/template" "$TMP/t1"
mkdir "$TMP/proj" && git -C "$TMP/proj" init -q
echo "# My app" > "$TMP/proj/README.md"

python3 "$SYNC" install --template "$TMP/t1" --project "$TMP/proj" >/dev/null
[ -f "$TMP/proj/.agent-team/manifest.json" ] || fail "no manifest after install"
[ "$(cat "$TMP/proj/README.md")" = "# My app" ] || fail "install overwrote the project's README"
python3 "$SYNC" install --template "$TMP/t1" --project "$TMP/proj" >/dev/null 2>&1 && fail "second install did not refuse"

# a new template version, and changes on the project side
cp -r "$TMP/t1" "$TMP/t2"
# shellcheck disable=SC2016  # the backticks are literal text in the file
sedi 's/^- Test: `npm test`/- Test: `pnpm test`/' "$TMP/proj/AGENTS.md"             # both change this line
# shellcheck disable=SC2016  # the backticks are literal text in the file
sedi 's/^- Test: `npm test`/- Test: `npm run test:all`/' "$TMP/t2/AGENTS.md"
sedi 's/^## Rules for everyone/## Rules for everyone (v2)/' "$TMP/t2/AGENTS.md"        # template only
printf '\n- project rule\n' >> "$TMP/proj/AGENTS.md"                                       # project only
echo "# upstream" >> "$TMP/t2/docs/roles/backend.md"                                       # untouched by project
echo "new" > "$TMP/t2/docs/agents/new.md"                                                  # new file
rm "$TMP/t2/docs/agents/workflow.md"                                                       # removed upstream
rm "$TMP/proj/opencode.json"                                                               # removed by project
echo "upstream" >> "$TMP/t2/README.md"                                                     # owned file

status=$(python3 "$SYNC" status --template "$TMP/t2" --project "$TMP/proj" --json)
kind() { python3 -c "import json,sys; d=json.load(sys.stdin); print({f['path']:f['kind'] for f in d['files']}.get('$1',''))" <<<"$status"; }
[ "$(kind AGENTS.md)" = merge ] || fail "AGENTS.md should be merge"
[ "$(kind docs/roles/backend.md)" = update ] || fail "backend.md should be update"
[ "$(kind docs/agents/new.md)" = add ] || fail "new.md should be add"
[ "$(kind docs/agents/workflow.md)" = removed-upstream ] || fail "workflow.md should be removed-upstream"
[ "$(kind opencode.json)" = removed-by-you ] || fail "opencode.json should be removed-by-you"
[ "$(kind README.md)" = owned ] || fail "README.md should be owned"

set +e
python3 "$SYNC" apply --template "$TMP/t2" --project "$TMP/proj" >/dev/null
rc=$?
set -e
[ $rc -eq 1 ] || fail "apply should report the conflict (exit 1), got $rc"
grep -q '^<<<<<<< project' "$TMP/proj/AGENTS.md" || fail "conflict markers missing"
grep -q '^## Rules for everyone (v2)' "$TMP/proj/AGENTS.md" || fail "template-only change not merged"
grep -q '^- project rule' "$TMP/proj/AGENTS.md" || fail "project-only change lost"
grep -q '^# upstream' "$TMP/proj/docs/roles/backend.md" || fail "safe update not applied"
[ -f "$TMP/proj/docs/agents/new.md" ] || fail "new file not added"
[ -f "$TMP/proj/docs/agents/workflow.md" ] || fail "file removed upstream was deleted"
[ ! -f "$TMP/proj/opencode.json" ] || fail "file removed by the project came back"
[ "$(cat "$TMP/proj/README.md")" = "# My app" ] || fail "owned README was changed"

# after the merge, a later status sees nothing left to do for those files
status=$(python3 "$SYNC" status --template "$TMP/t2" --project "$TMP/proj" --json)
[ "$(kind docs/roles/backend.md)" = unchanged ] || fail "backend.md should now be unchanged"

# a change of the template the project already has, with a line of its own next to it, is not a conflict;
# a line the template removed and the project changed still is
python3 - "$(dirname "$SYNC")" "$TMP" <<'PY' || fail "merge of a change already applied"
import os, sys
sys.path.insert(0, sys.argv[1])
import template_sync as s
tmp = sys.argv[2]
def merge(project, base, template):
    paths = [os.path.join(tmp, "m", d) for d in ("p/.agent-team/base", "p", "t")]
    for d, text in zip(paths, (base, project, template)):
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "f"), "w") as f:
            f.write(text)
    result = s.merge(paths[2], paths[1], "f")
    with open(os.path.join(paths[1], "f")) as f:
        return result, f.read()
base = "with:\n  ref: x\n  token: old\nsteps:\n  end\n"
fixed = base.replace("  token: old\n", "  persist: false\n")
mine = base.replace("  token: old\n", "  persist: false\n  - uses: setup-uv\n")
assert merge(mine, base, fixed) == ((True, 1), mine)
assert merge(fixed, base, fixed) == ((True, 0), fixed)
changed = base.replace("  token: old\n", "  persist: false\n  token: older\n")
result, text = merge(changed, base, fixed)
assert result == (False, 0) and "<<<<<<< project\n" in text and "  token: older\n" in text, text
# the template deletes a line the project changed
result, text = merge(base.replace("token: old", "token: mine"), base, base.replace("  token: old\n", ""))
assert result == (False, 0) and "  token: mine\n" in text, text
# one settled, one real conflict in the same file
result, text = merge(mine.replace("  end", "  mine"), base, fixed.replace("  end", "  theirs"))
assert result == (False, 1) and text.count("<<<<<<< project\n") == 1 and "setup-uv" in text, text
assert "<<<<<<< project\n  mine\n=======\n  theirs\n>>>>>>> template\n" in text, text
PY
echo "template_sync: all checks passed"
