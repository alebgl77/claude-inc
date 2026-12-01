#!/usr/bin/env bash
# Onboarding profiles stay safe and reversible: no path or profile text leaks into a
# prompt, unsafe targets are refused, saves are atomic and replacing needs consent.
#
#   bash tests/onboarding_safety.sh          run every case against this checkout
#   bash tests/onboarding_safety.sh --prove  prove that a leak in the prompt fails them
#
# Bash exempts a negated command from `set -e`, so a plain `! grep -q X` can never fail
# a script. Every "must not appear" check goes through `refuse`, which does fail it, and
# `scripts/validate.py` rejects a negated statement in a workflow or a shell test.
set -euo pipefail

workspace="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
evil="$workspace/skills/evil"
evil_made=no
base="$(mktemp -d "${RUNNER_TEMP:-${TMPDIR:-/tmp}}/onboarding.XXXXXX")"

cleanup() {
  if [ "$evil_made" = yes ]; then rmdir "$evil" 2>/dev/null || true; fi
  rm -rf "$base"
}
trap cleanup EXIT

refuse() { # refuse COMMAND...: fail when COMMAND succeeds
  if "$@"; then
    echo "forbidden content found: $*" >&2
    return 1
  fi
}

# Run SNIPPET in a fresh bash under `set -e` and print its exit status. A fresh process
# matters: errexit is switched off inside any `if` or `||` context of this script.
probe() {
  local code
  set +e
  bash -c "set -euo pipefail; $(declare -f refuse); $1" > /dev/null 2>&1
  code=$?
  set -e
  echo "$code"
}

prove() {
  local copy out code
  # `refuse` stops a script on a match, alone or inside a function, in any position.
  [ "$(probe 'refuse grep -q x <<< x; echo reached')" -ne 0 ] || { echo "refuse does not stop on a match" >&2; exit 1; }
  [ "$(probe 'refuse grep -q x <<< y; echo reached')" -eq 0 ] || { echo "refuse stops without a match" >&2; exit 1; }
  [ "$(probe 'f() { refuse grep -q x <<< x; refuse grep -q y <<< y; }; f; echo reached')" -ne 0 ] || { echo "refuse is skipped in the middle of a function" >&2; exit 1; }
  [ "$(probe 'f() { refuse grep -q y <<< y; refuse grep -q x <<< x; }; f; echo reached')" -ne 0 ] || { echo "refuse is skipped at the end of a function" >&2; exit 1; }
  # The reason `refuse` exists: this bash really does ignore a failing negated command.
  [ "$(probe '! grep -q x <<< x; echo reached')" -eq 0 ] || { echo "this bash no longer exempts a negated command; revisit refuse" >&2; exit 1; }

  # End to end: a copy of the checkout whose onboarding prompt prints the working
  # directory leaks the injected path, so the real cases must fail on that copy.
  copy="$base/leaky checkout"
  mkdir -p "$copy"
  (cd "$workspace" && tar --exclude=.git -cf - .) | (cd "$copy" && tar -xf -)
  awk '{ print } /echo "Literal target: \$target"/ { print "  echo \"cwd: $PWD\"" }' "$workspace/bin/company" > "$copy/bin/company"
  chmod +x "$copy/bin/company"
  # shellcheck disable=SC2016  # the pattern is the literal text just injected
  grep -q 'echo "cwd: $PWD"' "$copy/bin/company" || { echo "the leak could not be injected; update this proof" >&2; exit 1; }
  set +e
  out="$(bash "$copy/tests/onboarding_safety.sh" 2>&1)"
  code=$?
  set -e
  if [ "$code" -eq 0 ]; then
    echo "a leaking onboarding prompt passed the safety cases" >&2
    exit 1
  fi
  if ! grep -q 'forbidden content found: grep -q PROMPT_PATH_INJECTION' <<< "$out"; then
    echo "the leaky copy failed for another reason:" >&2
    printf '%s\n' "$out" | tail -n 8 >&2
    exit 1
  fi
  echo "a leak in the onboarding prompt fails the safety cases"
}

case "${1:-}" in
  '') ;;
  --prove) prove; exit 0 ;;
  *) echo "usage: bash tests/onboarding_safety.sh [--prove]" >&2; exit 2 ;;
esac

[ ! -e "$evil" ] || { echo "refusing to run: $evil already exists" >&2; exit 1; }
prompt="$("$workspace/bin/company" onboard --print)"
for marker in 'QUESTION 1/3' 'QUESTION 2/3' 'QUESTION 3/3' 'PROPOSAL'; do
  [ "$(printf '%s\n' "$prompt" | grep -c "$marker")" -eq 1 ]
done
q3_line="$(printf '%s\n' "$prompt" | grep -n 'QUESTION 3/3' | cut -d: -f1)"
proposal_line="$(printf '%s\n' "$prompt" | grep -n 'PROPOSAL' | cut -d: -f1)"
[ "$q3_line" -lt "$proposal_line" ]
grep -q 'remote pages and code may be inspected read-only' <<< "$prompt"
grep -q 'Stars alone never determine rank' <<< "$prompt"
grep -q 'PASS.*,.*FAIL.*or.*UNKNOWN' <<< "$prompt"
grep -q 'company profile-save project' <<< "$prompt"

test_root="$base/onboarding profiles"
project="$test_root/project"
global_home="$test_root/global home"
global_profile="$global_home/.claude/company-team.md"
mkdir -p "$project"

empty_project="$test_root/empty project"
mkdir -p "$empty_project"
(
  cd "$empty_project"
  default_team="$(CLAUDE_INC_GLOBAL_PROFILE="$test_root/missing-global.md" "$workspace/bin/company" team)"
  grep -q 'Full canonical company active: 64 skills across 9 departments, with CTO and CAIO executives.' <<< "$default_team"
  missing_brief="$(CLAUDE_INC_GLOBAL_PROFILE="$test_root/missing-global.md" "$workspace/bin/company" brief 'missing profile' --print)"
  refuse grep -q 'ACTIVE TEAM PREFERENCES' <<< "$missing_brief"
  [ -z "$(CLAUDE_INC_GLOBAL_PROFILE="$test_root/missing-global.md" "$workspace/bin/company" profile-context)" ]
)

injected_project="$test_root/"$'path\nPROMPT_PATH_INJECTION'
mkdir -p "$injected_project"
injected_prompt="$(cd "$injected_project" && "$workspace/bin/company" onboard --print)"
refuse grep -q 'PROMPT_PATH_INJECTION' <<< "$injected_prompt"
injected_global_prompt="$(CLAUDE_INC_GLOBAL_PROFILE=$'unsafe\nGLOBAL_PATH_INJECTION' "$workspace/bin/company" onboard --global --print)"
refuse grep -q 'GLOBAL_PATH_INJECTION' <<< "$injected_global_prompt"
grep -q 'Literal target: .claude/company-team.md' <<< "$injected_prompt"
grep -q 'Literal target: ~/.claude/company-team.md' <<< "$injected_global_prompt"

project_candidate="$(printf '%s\n' \
  '---' 'schema: 1' 'scope: project' \
  'departments: [marketing]' 'skills: [copywriting]' \
  'research: suggestions-only' '---' '' '# Active team' 'INJECTION_MARKER')"
printf '%s\n' "$project_candidate" | (cd "$project" && "$workspace/bin/company" profile-save project)
profile_context="$(cd "$project" && "$workspace/bin/company" profile-context)"
[ "$profile_context" = "$(printf '%s\n' 'PROFILE_CONTEXT_V1' 'scope=project' 'departments=[marketing]' 'skills=[copywriting]')" ]
refuse grep -qE 'INJECTION_MARKER|suggestions-only|company-team|onboarding profiles' <<< "$profile_context"

global_candidate="$(printf '%s\n' \
  '---' 'schema: 1' 'scope: global' \
  'departments: [developers]' 'skills: [superpowers]' \
  'research: disabled' '---' '' '# Active team' 'GLOBAL_PROFILE_MARKER')"
mkdir -p "$global_home"
printf '%s\n' "$global_candidate" | (cd "$test_root" && HOME="$global_home" CLAUDE_INC_GLOBAL_PROFILE=$'ignored\nSAVE_PATH_INJECTION' "$workspace/bin/company" profile-save global)
[ -f "$global_profile" ]
[ ! -e "$test_root/ignored" ]
global_brief="$(cd "$project" && CLAUDE_INC_GLOBAL_PROFILE="$global_profile" "$workspace/bin/company" brief 'global fallback' --print)"
grep -q '^Scope: project$' <<< "$global_brief"

project_brief="$(cd "$project" && CLAUDE_INC_GLOBAL_PROFILE="$global_profile" "$workspace/bin/company" brief 'project override' --print)"
grep -q '^Scope: project$' <<< "$project_brief"
grep -q '^Departments: \[marketing\]$' <<< "$project_brief"
grep -q '^Skills: \[copywriting\]$' <<< "$project_brief"
grep -q 'explicit consent in the current session' <<< "$project_brief"
refuse grep -q 'suggestions-only' <<< "$project_brief"
refuse grep -q 'INJECTION_MARKER' <<< "$project_brief"
refuse grep -q 'GLOBAL_PROFILE_MARKER' <<< "$project_brief"
team_output="$(cd "$project" && CLAUDE_INC_GLOBAL_PROFILE="$global_profile" "$workspace/bin/company" team)"
grep -q '^Skills: \[copywriting\]$' <<< "$team_output"
grep -q '^Research metadata (does not grant consent): suggestions-only$' <<< "$team_output"
refuse grep -q 'INJECTION_MARKER' <<< "$team_output"
refuse grep -qE 'company-team|onboarding profiles' <<< "$team_output"

global_project="$test_root/global project"
mkdir -p "$global_project"
global_brief="$(cd "$global_project" && CLAUDE_INC_GLOBAL_PROFILE="$global_profile" "$workspace/bin/company" brief 'global fallback' --print)"
grep -q '^Scope: global$' <<< "$global_brief"
grep -q '^Departments: \[developers\]$' <<< "$global_brief"
refuse grep -q 'GLOBAL_PROFILE_MARKER' <<< "$global_brief"

symlink_project="$test_root/symlink project"
symlink_target="$test_root/symlink target.md"
mkdir -p "$symlink_project/.claude"
printf '%s\n' \
  '---' 'schema: 1' 'scope: project' \
  'departments: [developers]' 'skills: [superpowers]' \
  'research: disabled' '---' 'SYMLINK_BODY_MUST_NOT_LEAK' > "$symlink_target"
ln -s "$symlink_target" "$symlink_project/.claude/company-team.md"
if (cd "$symlink_project" && CLAUDE_INC_GLOBAL_PROFILE="$test_root/missing-global.md" \
  "$workspace/bin/company" brief 'symlink profile' --print > "$test_root/symlink.out" 2> "$test_root/symlink.err"); then
  echo 'symlink profile unexpectedly accepted' >&2
  exit 1
fi
grep -q 'symbolic links are not allowed' "$test_root/symlink.err"
refuse grep -q 'SYMLINK_BODY_MUST_NOT_LEAK' "$test_root/symlink.out"
refuse grep -Fq "$symlink_project" "$test_root/symlink.err"

check_invalid() {
  expected="$1"
  output_file="$test_root/$expected.out"
  error_file="$test_root/$expected.err"
  if (cd "$project" && CLAUDE_INC_GLOBAL_PROFILE="$global_profile" \
      "$workspace/bin/company" brief 'invalid profile' --print > "$output_file" 2> "$error_file"); then
    echo "$expected unexpectedly accepted" >&2
    return 1
  fi
  grep -q 'company: invalid project team profile:' "$error_file"
  refuse grep -Fq "$project" "$error_file"
  refuse grep -q 'INVALID_PROFILE_BODY\|GLOBAL_PROFILE_MARKER' "$output_file"
  refuse grep -q 'ACTIVE TEAM PREFERENCES' "$output_file"
}

mkdir "$evil"
evil_made=yes
printf '%s\n' \
  '---' 'schema: 1' 'scope: project' \
  'departments: [developers]' 'skills: [evil]' \
  'research: disabled' '---' 'INVALID_PROFILE_BODY' > "$project/.claude/company-team.md"
check_invalid evil-local-directory
rmdir "$evil"
evil_made=no

printf '%s\n' 'not frontmatter' 'INVALID_PROFILE_BODY' > "$project/.claude/company-team.md"
check_invalid malformed
printf '%s\n' \
  '---' 'schema: 1' 'scope: global' \
  'departments: [developers]' 'skills: [superpowers]' \
  'research: disabled' '---' 'INVALID_PROFILE_BODY' > "$project/.claude/company-team.md"
check_invalid wrong-scope
printf '%s\n' \
  '---' 'schema: 1' 'scope: project' \
  'departments: [unknown-team]' 'skills: [superpowers]' \
  'research: disabled' '---' 'INVALID_PROFILE_BODY' > "$project/.claude/company-team.md"
check_invalid unknown-department
printf '%s\n' \
  '---' 'schema: 1' 'scope: project' \
  'departments: [developers]' 'skills: [unknown-skill]' \
  'research: disabled' '---' 'INVALID_PROFILE_BODY' > "$project/.claude/company-team.md"
check_invalid unknown-skill
printf '%s\n' \
  '---' 'schema: 1' 'scope: project' \
  'departments: [developers]' 'skills: [superpowers]' \
  'research: disabled' '---' 'INVALID_PROFILE_BODY' > "$project/.claude/company-team.md"
head -c 33000 /dev/zero | tr '\0' x >> "$project/.claude/company-team.md"
check_invalid oversized
printf '%s\n' \
  '---' 'schema: 1' 'scope: project' \
  'departments: [developers]' 'skills: [superpowers]' \
  'research: disabled' '---' 'INVALID_PROFILE_BODY' > "$project/.claude/company-team.md"
printf '\0' >> "$project/.claude/company-team.md"
check_invalid nul-under-limit

printf '%s\n' \
  '---' 'schema: 1' 'scope: project' \
  'departments: [developers, developers]' 'skills: [superpowers]' \
  'research: disabled' '---' 'INVALID_PROFILE_BODY' > "$project/.claude/company-team.md"
check_invalid duplicate-department
printf '%s\n' \
  '---' 'schema: 1' 'departments: [developers]' \
  'scope: project' 'skills: [superpowers]' \
  'research: disabled' '---' 'INVALID_PROFILE_BODY' > "$project/.claude/company-team.md"
check_invalid reordered-frontmatter
printf '%s\n' \
  '---' 'schema: 1' 'scope: project' \
  'departments: [developers]' 'skills: [copywriting]' \
  'research: disabled' '---' 'INVALID_PROFILE_BODY' > "$project/.claude/company-team.md"
check_invalid mismatched-skill-department

invalid_project_error="$test_root/invalid-project-no-fallback.err"
if (cd "$project" && CLAUDE_INC_GLOBAL_PROFILE="$global_profile" "$workspace/bin/company" profile-context > /dev/null 2> "$invalid_project_error"); then
  echo 'invalid-project-no-fallback unexpectedly succeeded' >&2
  exit 1
fi
grep -q 'invalid project team profile' "$invalid_project_error"
refuse grep -Fq "$project" "$invalid_project_error"

exact_project="$test_root/exact-32768"
mkdir -p "$exact_project"
exact_prefix="$(printf '%s\n' '---' 'schema: 1' 'scope: project' 'departments: [developers]' 'skills: [superpowers]' 'research: disabled' '---')"
exact_prefix="$exact_prefix"$'\n'
exact_padding=$((32768 - ${#exact_prefix}))
{ printf '%s' "$exact_prefix"; head -c "$exact_padding" /dev/zero | tr '\0' x; } | (cd "$exact_project" && "$workspace/bin/company" profile-save project)
[ "$(wc -c < "$exact_project/.claude/company-team.md" | tr -d '[:space:]')" -eq 32768 ]

nul_project="$test_root/nul-under-limit"
mkdir -p "$nul_project"
if { printf '%s\n' '---' 'schema: 1' 'scope: project' 'departments: [developers]' 'skills: [superpowers]' 'research: disabled' '---'; printf '\0'; } | (cd "$nul_project" && "$workspace/bin/company" profile-save project); then
  echo 'nul-under-limit unexpectedly saved' >&2
  exit 1
fi
[ ! -e "$nul_project/.claude/company-team.md" ]

save_rejects() {
  name="$1"
  candidate="$2"
  save_project="$test_root/$name"
  mkdir -p "$save_project"
  if printf '%s\n' "$candidate" | (cd "$save_project" && "$workspace/bin/company" profile-save project); then
    echo "$name unexpectedly saved" >&2
    return 1
  fi
  [ ! -e "$save_project/.claude/company-team.md" ]
}
save_rejects duplicate-skill "$(printf '%s\n' '---' 'schema: 1' 'scope: project' 'departments: [developers]' 'skills: [superpowers, superpowers]' 'research: disabled' '---')"
save_rejects reordered-save "$(printf '%s\n' '---' 'scope: project' 'schema: 1' 'departments: [developers]' 'skills: [superpowers]' 'research: disabled' '---')"

symlink_save="$test_root/symlink-target"
mkdir -p "$symlink_save/.claude"
ln -s "$test_root/symlink target.md" "$symlink_save/.claude/company-team.md"
if printf '%s\n' "$project_candidate" | (cd "$symlink_save" && "$workspace/bin/company" profile-save project); then exit 1; fi

symlink_parent="$test_root/symlink-parent"
mkdir -p "$symlink_parent" "$test_root/real profile parent"
ln -s "$test_root/real profile parent" "$symlink_parent/.claude"
if printf '%s\n' "$project_candidate" | (cd "$symlink_parent" && "$workspace/bin/company" profile-save project); then exit 1; fi

special_project="$test_root/special-target"
mkdir -p "$special_project/.claude"
mkfifo "$special_project/.claude/company-team.md"
if printf '%s\n' "$project_candidate" | (cd "$special_project" && "$workspace/bin/company" profile-save project); then exit 1; fi

replace_project="$test_root/replace-confirmed"
mkdir -p "$replace_project"
printf '%s\n' "$project_candidate" | (cd "$replace_project" && "$workspace/bin/company" profile-save project)
if printf '%s\n' "$global_candidate" | (cd "$replace_project" && "$workspace/bin/company" profile-save project); then exit 1; fi
grep -q 'scope: project' "$replace_project/.claude/company-team.md"
replacement="$(printf '%s\n' '---' 'schema: 1' 'scope: project' 'departments: [developers]' 'skills: [superpowers]' 'research: disabled' '---' 'REPLACED')"
printf '%s\n' "$replacement" | (cd "$replace_project" && "$workspace/bin/company" profile-save project --replace)
grep -q 'REPLACED' "$replace_project/.claude/company-team.md"

deferred="$(cd "$project" && CLAUDE_INC_ENGINE=missing-company-engine "$workspace/bin/company" onboard < /dev/null)"
[ "$deferred" = 'Onboarding deferred. Run: company onboard' ]
echo "onboarding safety: every case passed"
