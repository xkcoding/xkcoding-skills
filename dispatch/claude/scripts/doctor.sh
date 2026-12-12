#!/usr/bin/env bash
# dispatch plugin environment diagnostic script
# Outputs a JSON report of the tools and environment a dispatch depends on.
#
# Usage: doctor.sh [--executor codex|omp|agy|claude]   (default codex)
# The same file ships in dispatch/codex, dispatch/omp, dispatch/agy and dispatch/claude; only the executor's own
# checks differ.
#
# Read-only: never installs, logs in, or initializes anything.
# Tools are detected by RUNNING their version command, never by `command -v`:
# a shim can resolve on PATH while the real tool does not run.
# Uses bash builtins only, so it still reports correctly on a minimal PATH.

set -uo pipefail

# Versions the driver documentation was verified against (see verified-facts.md)
VERIFIED_OPENSPEC="2.3.0"
VERIFIED_HERDR="0.9.5"
VERIFIED_CODEX="0.173.0"
VERIFIED_OMP="19.4.11"
VERIFIED_AGY="1.5.28"
VERIFIED_CLAUDE="2.1.345"
SANDBOX_RUNTIME="0.0.26"   # pinned in lane-guard/package.json

executor="codex"
while [[ $# -gt 0 ]]; do
  case "$1" in
    --executor)
      if [[ $# -lt 2 ]]; then printf '{"error":"--executor needs a value: codex, omp, agy or claude"}\n'; exit 2; fi
      executor="$2"; shift 2 ;;
    *) printf '{"error":"unknown argument: %s"}\n' "$1"; exit 2 ;;
  esac
done
if [[ "$executor" != "codex" && "$executor" != "omp" && "$executor" != "agy" && "$executor" != "claude" ]]; then
  printf '{"error":"--executor must be codex, omp, agy or claude"}\n'
  exit 2
fi
script_dir="${BASH_SOURCE[0]}"
if [[ "$script_dir" == */* ]]; then script_dir="${script_dir%/*}"; else script_dir="."; fi

# --- Helpers ---

json_str() {
  # Escape special JSON characters
  local val="${1:-}"
  val="${val//\\/\\\\}"
  val="${val//\"/\\\"}"
  val="${val//$'\n'/ }"
  val="${val//$'\r'/}"
  val="${val//$'\t'/ }"
  printf '"%s"' "$val"
}

first_line() {
  local val="${1:-}"
  printf '%s' "${val%%$'\n'*}"
}

# Run "<tool> <args…>" and emit {"ok":bool,"version":str,"error":str}
probe_tool() {
  local out rc
  out=$("$@" 2>&1)
  rc=$?
  if [[ $rc -eq 0 ]]; then
    printf '{"ok":true,"version":%s,"error":""}' "$(json_str "$(first_line "$out")")"
  else
    printf '{"ok":false,"version":"","error":%s}' "$(json_str "exit $rc: $(first_line "$out")")"
  fi
}

# Run a command for its exit status only
quiet() {
  "$@" >/dev/null 2>&1
}

bool() {
  if "$@"; then printf 'true'; else printf 'false'; fi
}

# The sandbox dependency of the lane-guard, installed into this skill directory by setup
probe_sandbox_runtime() {
  local pkg="$script_dir/lane-guard/node_modules/@anthropic-ai/sandbox-runtime/package.json"
  local line ver=""
  if [[ ! -f "$pkg" ]]; then
    printf '{"ok":false,"version":"","error":%s}' "$(json_str "not installed in $script_dir/lane-guard")"
    return
  fi
  while IFS= read -r line; do
    if [[ "$line" =~ \"version\":[[:space:]]*\"([^\"]+)\" ]]; then ver="${BASH_REMATCH[1]}"; break; fi
  done < "$pkg"
  if [[ "$ver" == "$SANDBOX_RUNTIME" ]]; then
    printf '{"ok":true,"version":%s,"error":""}' "$(json_str "$ver")"
  else
    printf '{"ok":false,"version":%s,"error":%s}' "$(json_str "$ver")" "$(json_str "expected $SANDBOX_RUNTIME")"
  fi
}

# State of one herdr integration: current | outdated | missing | unknown (herdr's answer was not understood).
# herdr judges "outdated" by the installed command; an outdated integration still reports.
herdr_integration() {
  local line
  while IFS= read -r line; do
    if [[ "$line" =~ ^[[:space:]]*"$1":[[:space:]]*(current|outdated|not\ installed) ]]; then
      case "${BASH_REMATCH[1]}" in
        "not installed") printf 'missing' ;;
        *) printf '%s' "${BASH_REMATCH[1]}" ;;
      esac
      return
    fi
  done <<< "$(herdr integration status 2>/dev/null)"
  printf 'unknown'
}

# The file herdr installed for one integration (the path in parentheses), or nothing
herdr_integration_file() {
  local line
  while IFS= read -r line; do
    if [[ "$line" =~ ^[[:space:]]*"$1":[[:space:]]*(current|outdated).*\((/[^\(\)]+)\)[[:space:]]*$ ]]; then
      printf '%s' "${BASH_REMATCH[2]}"
      return
    fi
  done <<< "$(herdr integration status 2>/dev/null)"
}

# --- Tools (required: openspec herdr git jq python3 + the executor's own; optional: gh, glab) ---
# gh / glab only matter for opening the review request; pushing a verified lane needs neither.

t_openspec=$(probe_tool openspec --version)
t_herdr=$(probe_tool herdr --version)
t_git=$(probe_tool git --version)
t_jq=$(probe_tool jq --version)
t_python3=$(probe_tool python3 --version)
t_gh=$(probe_tool gh --version)
t_glab=$(probe_tool glab --version)

gh_authenticated=$(bool quiet gh auth status)

# --- The executor (status only; never log in, never print a credential) ---

if [[ "$executor" == "codex" ]]; then
  t_codex=$(probe_tool codex --version)
  codex_logged_in=$(bool quiet codex login status)
elif [[ "$executor" == "claude" ]]; then
  t_claude=$(probe_tool claude --version)
  # Only whether a login is present and of which kind: `claude auth status` also prints the account's e-mail
  # address and organization, which never leave this script.
  claude_logged_in="false"
  claude_auth_method=""
  if quiet claude --version && quiet jq --version; then
    claude_status=$(claude auth status 2>/dev/null)
    claude_logged_in=$(bool quiet jq -e '.loggedIn == true' <<< "$claude_status")
    claude_auth_method=$(jq -r '.authMethod // empty' <<< "$claude_status" 2>/dev/null)
    unset claude_status
  fi
  claude_herdr_integration=$(herdr_integration claude)
  # A claude lane loads no user settings; its policy brings back this hook so herdr learns the session
  claude_herdr_hook=$(herdr_integration_file claude)
  # Claude Code's sandbox runs on macOS and Linux
  claude_platform_ok="false"
  if [[ "${OSTYPE:-}" == darwin* || "${OSTYPE:-}" == linux* ]]; then
    claude_platform_ok="true"
  fi
elif [[ "$executor" == "agy" ]]; then
  t_agy=$(probe_tool agy --version)
  # Sign-in and model, read through slash commands that start no turn and spend no quota. They run in an empty
  # scratch directory: in a repository agy would load its .agents/ configuration, outside any sandbox.
  agy_signed_in="false"
  agy_model=""
  if quiet agy --version && quiet jq --version && scratch=$(mktemp -d 2>/dev/null); then
    agy_signed_in=$(bool quiet sh -c 'cd "$1" && agy -p /usage --output-format json 2>/dev/null | jq -e '"'"'.status == "SUCCESS" and (.response | length) > 0'"'"'' _ "$scratch")
    agy_model=$(cd "$scratch" && agy -p /model --output-format json 2>/dev/null | jq -r '.command.data.id // empty' 2>/dev/null)
    rmdir "$scratch" 2>/dev/null
  fi
  agy_herdr_integration=$(herdr_integration antigravity-cli)
  # agy lanes rely on agy's own terminal sandbox, which runs on macOS and Linux
  agy_platform_ok="false"
  if [[ "${OSTYPE:-}" == darwin* || "${OSTYPE:-}" == linux* ]]; then
    agy_platform_ok="true"
  fi
else
  t_omp=$(probe_tool omp --version)
  t_rg=$(probe_tool rg --version)
  t_npm=$(probe_tool npm --version)
  t_sandbox=$(probe_sandbox_runtime)
  linux="false"
  if [[ "${OSTYPE:-}" == linux* ]]; then
    linux="true"
    t_bwrap=$(probe_tool bwrap --version)
    t_socat=$(probe_tool socat -V)
  fi
  # omp's default model, and whether one of its logged-in providers offers it (nothing about the credential)
  omp_model=""
  omp_model_ready="false"
  if quiet omp --version && quiet jq --version; then
    omp_model=$(omp config get modelRoles --json 2>/dev/null | jq -r '.value.default // empty' 2>/dev/null)
    if [[ -n "$omp_model" ]]; then
      # omp 19 stores the role's thinking level after the model (zhipu-coding-plan/glm-5.4:medium)
      omp_model_id="$omp_model"
      case "${omp_model_id##*:}" in
        off|minimal|low|medium|high|xhigh|max|auto) omp_model_id="${omp_model_id%:*}" ;;
      esac
      omp_model_ready=$(bool quiet sh -c 'omp models --json 2>/dev/null | jq -e --arg m "$1" '"'"'any(.models[]; "\(.provider)/\(.id)" == $m)'"'"'' _ "$omp_model_id")
    fi
  fi
  omp_herdr_integration=$(herdr_integration omp)
fi

# --- herdr pane ---

in_herdr_pane="false"
if [[ "${HERDR_ENV:-}" == "1" && -n "${HERDR_PANE_ID:-}" ]] && quiet herdr agent list; then
  in_herdr_pane="true"
fi

# The server keeps running its old version after the command is updated; lanes live in the server.
herdr_server_version=$(herdr status server --json 2>/dev/null | jq -r 'select(.running == true) | .version // empty' 2>/dev/null)

# --- Repository ---

is_git_repo="false"
is_main_checkout="false"
repo_root=""
current_branch=""
has_origin="false"
has_openspec_dir="false"
codex_skill_tracked="false"
omp_skill_tracked="false"
omp_skill_repo_path=""
claude_skill_tracked="false"
claude_skill_repo_path=""

if repo_root=$(git rev-parse --show-toplevel 2>/dev/null) && [[ -n "$repo_root" ]]; then
  is_git_repo="true"
  git_dir=$(cd "$repo_root" && cd "$(git rev-parse --git-dir 2>/dev/null)" 2>/dev/null && pwd -P)
  common_dir=$(cd "$repo_root" && cd "$(git rev-parse --git-common-dir 2>/dev/null)" 2>/dev/null && pwd -P)
  if [[ -n "$git_dir" && "$git_dir" == "$common_dir" ]]; then
    is_main_checkout="true"
  fi
  current_branch=$(git -C "$repo_root" branch --show-current 2>/dev/null || true)
  has_origin=$(bool quiet git -C "$repo_root" remote get-url origin)
  if [[ -d "$repo_root/openspec" ]]; then
    has_openspec_dir="true"
  fi
  # codex and agy both read .agents/skills
  codex_skill_tracked=$(bool quiet git -C "$repo_root" ls-files --error-unmatch .agents/skills/openspec-apply-change/SKILL.md)
  # a claude lane reads the apply skill by path: .agents/skills or .claude/skills
  claude_skill_tracked="false"
  claude_skill_repo_path=""
  for d in .agents .claude; do
    if quiet git -C "$repo_root" ls-files --error-unmatch "$d/skills/openspec-apply-change/SKILL.md"; then
      claude_skill_tracked="true"
      [[ -z "$claude_skill_repo_path" ]] && claude_skill_repo_path="$d/skills/openspec-apply-change/SKILL.md"
    fi
  done
  # omp discovers .omp/skills, .agents/skills and .claude/skills
  for d in .omp .agents .claude; do
    if quiet git -C "$repo_root" ls-files --error-unmatch "$d/skills/openspec-apply-change/SKILL.md"; then
      omp_skill_tracked="true"
      [[ -z "$omp_skill_repo_path" ]] && omp_skill_repo_path="$d/skills/openspec-apply-change/SKILL.md"
    fi
  done
else
  repo_root=""
fi

# --- OpenSpec apply skill: committed in the repository (a lane checked out from git sees it), else the copy the
# executor loads from the home directory (where `openspec init --scope global` puts it, openspec 2.x) ---

# The SKILL.md in a skill directory, links resolved as lane.py's realpath does, or nothing
skill_file() {
  [[ -f "$1/SKILL.md" ]] || return 1
  if [[ -L "$1/SKILL.md" ]]; then
    readlink -f "$1/SKILL.md" 2>/dev/null
  else
    (cd -P "$1" 2>/dev/null && printf '%s/SKILL.md' "$(pwd -P)")
  fi
}

# Mirrors GUARD_DENY_READ in lane.py: an omp or claude lane cannot read a skill that resolves under one of these
OMP_DENY_READ=(.ssh .aws .gnupg .netrc .docker .kube .azure .config/gcloud .config/gh .config/glab-cli .codex .omp/agent .pi/agent)

# $1 is already resolved, so compare it with the resolved home as well as the spelled one
omp_readable() {
  local d h home_real
  home_real=$(cd -P "$HOME" 2>/dev/null && pwd -P)
  for h in "$HOME" "$home_real"; do
    [[ -n "$h" ]] || continue
    for d in "${OMP_DENY_READ[@]}"; do
      [[ "$1" == "$h/$d" || "$1" == "$h/$d/"* ]] && return 1
    done
  done
  # omp's read splits a target on ";" and ","
  [[ "$1" != *[';,']* ]]
}

apply_source="null"
apply_path=""
case "$executor" in
  codex|agy)
    if [[ "$codex_skill_tracked" == "true" ]]; then
      apply_source="repo"; apply_path=".agents/skills/openspec-apply-change/SKILL.md"
    fi ;;
  omp)
    if [[ "$omp_skill_tracked" == "true" ]]; then
      apply_source="repo"; apply_path="$omp_skill_repo_path"
    fi ;;
  claude)
    if [[ "$claude_skill_tracked" == "true" ]]; then
      apply_source="repo"; apply_path="$claude_skill_repo_path"
    fi ;;
esac
if [[ "$apply_source" == "null" && -n "${HOME:-}" ]]; then
  case "$executor" in
    codex) user_dirs=("$HOME/.agents/skills" "${CODEX_HOME:-$HOME/.codex}/skills") ;;
    agy) user_dirs=("$HOME/.gemini/config/skills") ;;
    omp|claude) user_dirs=("$HOME/.agents/skills" "$HOME/.claude/skills") ;;
  esac
  for d in "${user_dirs[@]}"; do
    if f=$(skill_file "$d/openspec-apply-change") && [[ -n "$f" ]]; then
      if [[ "$executor" != "omp" && "$executor" != "claude" ]] || omp_readable "$f"; then
        apply_source="user"; apply_path="$f"; break
      fi
    fi
  done
fi
if [[ "$apply_source" == "null" ]]; then
  j_apply_skill='{"source": null, "path": null}'
else
  j_apply_skill="{\"source\": \"$apply_source\", \"path\": $(json_str "$apply_path")}"
fi

# --- Report ---

j_pane=$(json_str "${HERDR_PANE_ID:-}")
j_root=$(json_str "$repo_root")
j_branch=$(json_str "$current_branch")
j_server=$(json_str "$herdr_server_version")
j_v_openspec=$(json_str "$VERIFIED_OPENSPEC")
j_v_herdr=$(json_str "$VERIFIED_HERDR")
j_v_codex=$(json_str "$VERIFIED_CODEX")

# printf (a builtin) rather than cat: the report must still print on a minimal PATH
if [[ "$executor" == "claude" ]]; then
printf '%s\n' "{
  \"executor\": \"claude\",
  \"tools\": {
    \"openspec\": $t_openspec,
    \"herdr\": $t_herdr,
    \"claude\": $t_claude,
    \"git\": $t_git,
    \"jq\": $t_jq,
    \"python3\": $t_python3,
    \"gh\": $t_gh,
    \"glab\": $t_glab
  },
  \"required_tools\": [\"openspec\", \"herdr\", \"claude\", \"git\", \"jq\", \"python3\"],
  \"optional_tools\": [\"gh\", \"glab\"],
  \"logins\": {
    \"claude_logged_in\": $claude_logged_in,
    \"claude_auth_method\": $(json_str "$claude_auth_method"),
    \"gh_authenticated\": $gh_authenticated
  },
  \"env\": {
    \"in_herdr_pane\": $in_herdr_pane,
    \"herdr_pane_id\": $j_pane,
    \"herdr_server_version\": $j_server,
    \"sandbox_platform\": $(json_str "${OSTYPE:-unknown}"),
    \"sandbox_platform_supported\": $claude_platform_ok,
    \"herdr_claude_integration\": $(json_str "$claude_herdr_integration"),
    \"herdr_claude_hook\": $(json_str "$claude_herdr_hook")
  },
  \"repo\": {
    \"is_git_repo\": $is_git_repo,
    \"is_main_checkout\": $is_main_checkout,
    \"root\": $j_root,
    \"current_branch\": $j_branch,
    \"has_origin\": $has_origin,
    \"has_openspec_dir\": $has_openspec_dir,
    \"claude_apply_skill_tracked\": $claude_skill_tracked,
    \"apply_skill\": $j_apply_skill
  },
  \"verified_against\": {
    \"openspec\": $j_v_openspec,
    \"herdr\": $j_v_herdr,
    \"claude\": $(json_str "$VERIFIED_CLAUDE")
  }
}"
exit 0
fi

if [[ "$executor" == "agy" ]]; then
printf '%s\n' "{
  \"executor\": \"agy\",
  \"tools\": {
    \"openspec\": $t_openspec,
    \"herdr\": $t_herdr,
    \"agy\": $t_agy,
    \"git\": $t_git,
    \"jq\": $t_jq,
    \"python3\": $t_python3,
    \"gh\": $t_gh,
    \"glab\": $t_glab
  },
  \"required_tools\": [\"openspec\", \"herdr\", \"agy\", \"git\", \"jq\", \"python3\"],
  \"optional_tools\": [\"gh\", \"glab\"],
  \"logins\": {
    \"agy_signed_in\": $agy_signed_in,
    \"agy_model\": $(json_str "$agy_model"),
    \"gh_authenticated\": $gh_authenticated
  },
  \"env\": {
    \"in_herdr_pane\": $in_herdr_pane,
    \"herdr_pane_id\": $j_pane,
    \"herdr_server_version\": $j_server,
    \"sandbox_platform\": $(json_str "${OSTYPE:-unknown}"),
    \"sandbox_platform_supported\": $agy_platform_ok,
    \"herdr_antigravity_integration\": $(json_str "$agy_herdr_integration")
  },
  \"repo\": {
    \"is_git_repo\": $is_git_repo,
    \"is_main_checkout\": $is_main_checkout,
    \"root\": $j_root,
    \"current_branch\": $j_branch,
    \"has_origin\": $has_origin,
    \"has_openspec_dir\": $has_openspec_dir,
    \"agy_apply_skill_tracked\": $codex_skill_tracked,
    \"apply_skill\": $j_apply_skill
  },
  \"verified_against\": {
    \"openspec\": $j_v_openspec,
    \"herdr\": $j_v_herdr,
    \"agy\": $(json_str "$VERIFIED_AGY")
  }
}"
exit 0
fi

if [[ "$executor" == "codex" ]]; then
printf '%s\n' "{
  \"executor\": \"codex\",
  \"tools\": {
    \"openspec\": $t_openspec,
    \"herdr\": $t_herdr,
    \"codex\": $t_codex,
    \"git\": $t_git,
    \"jq\": $t_jq,
    \"python3\": $t_python3,
    \"gh\": $t_gh,
    \"glab\": $t_glab
  },
  \"required_tools\": [\"openspec\", \"herdr\", \"codex\", \"git\", \"jq\", \"python3\"],
  \"optional_tools\": [\"gh\", \"glab\"],
  \"logins\": {
    \"codex_logged_in\": $codex_logged_in,
    \"gh_authenticated\": $gh_authenticated
  },
  \"env\": {
    \"in_herdr_pane\": $in_herdr_pane,
    \"herdr_pane_id\": $j_pane,
    \"herdr_server_version\": $j_server
  },
  \"repo\": {
    \"is_git_repo\": $is_git_repo,
    \"is_main_checkout\": $is_main_checkout,
    \"root\": $j_root,
    \"current_branch\": $j_branch,
    \"has_origin\": $has_origin,
    \"has_openspec_dir\": $has_openspec_dir,
    \"codex_apply_skill_tracked\": $codex_skill_tracked,
    \"apply_skill\": $j_apply_skill
  },
  \"verified_against\": {
    \"openspec\": $j_v_openspec,
    \"herdr\": $j_v_herdr,
    \"codex\": $j_v_codex
  }
}"
exit 0
fi

linux_tools=""
linux_required=""
if [[ "$linux" == "true" ]]; then
  linux_tools=",
    \"bwrap\": $t_bwrap,
    \"socat\": $t_socat"
  linux_required=", \"bwrap\", \"socat\""
fi
printf '%s\n' "{
  \"executor\": \"omp\",
  \"tools\": {
    \"openspec\": $t_openspec,
    \"herdr\": $t_herdr,
    \"omp\": $t_omp,
    \"npm\": $t_npm,
    \"rg\": $t_rg,
    \"sandbox_runtime\": $t_sandbox,
    \"git\": $t_git,
    \"jq\": $t_jq,
    \"python3\": $t_python3,
    \"gh\": $t_gh,
    \"glab\": $t_glab$linux_tools
  },
  \"required_tools\": [\"openspec\", \"herdr\", \"omp\", \"npm\", \"rg\", \"sandbox_runtime\", \"git\", \"jq\", \"python3\"$linux_required],
  \"optional_tools\": [\"gh\", \"glab\"],
  \"logins\": {
    \"omp_model\": $(json_str "$omp_model"),
    \"omp_model_ready\": $omp_model_ready,
    \"gh_authenticated\": $gh_authenticated
  },
  \"env\": {
    \"in_herdr_pane\": $in_herdr_pane,
    \"herdr_pane_id\": $j_pane,
    \"herdr_server_version\": $j_server,
    \"sandbox_platform\": $(json_str "${OSTYPE:-unknown}"),
    \"herdr_omp_integration\": $(json_str "$omp_herdr_integration")
  },
  \"repo\": {
    \"is_git_repo\": $is_git_repo,
    \"is_main_checkout\": $is_main_checkout,
    \"root\": $j_root,
    \"current_branch\": $j_branch,
    \"has_origin\": $has_origin,
    \"has_openspec_dir\": $has_openspec_dir,
    \"omp_apply_skill_tracked\": $omp_skill_tracked,
    \"apply_skill\": $j_apply_skill
  },
  \"verified_against\": {
    \"openspec\": $j_v_openspec,
    \"herdr\": $j_v_herdr,
    \"omp\": $(json_str "$VERIFIED_OMP"),
    \"sandbox_runtime\": $(json_str "$SANDBOX_RUNTIME")
  }
}"
