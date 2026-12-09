#!/usr/bin/env bash
# Resolve the GitHub identity for the repo's origin and optionally make it
# the repo-local git identity.
#
#   github-identity.sh          print login, id, noreply email
#   github-identity.sh --set    also write repo-local user.name / user.email
#
# The noreply address is the one GitHub uses to link a commit to a profile
# without publishing a private email: <id>+<login>@users.noreply.github.com.
set -euo pipefail

set_identity=0
if [[ ${1:-} == "--set" ]]; then
  set_identity=1
fi

if ! git rev-parse --git-dir >/dev/null 2>&1; then
  echo "error: not inside a git repository" >&2
  exit 1
fi

remote_url=$(git remote get-url origin 2>/dev/null || true)
if [[ -z $remote_url ]]; then
  echo "error: no 'origin' remote to resolve an identity from" >&2
  exit 1
fi

# github.com only: GitHub Enterprise uses a different noreply domain.
if [[ $remote_url != *github.com* ]]; then
  echo "skip: origin is not github.com ($remote_url)"
  exit 0
fi

if ! gh auth status >/dev/null 2>&1; then
  echo "error: gh is not authenticated; run 'gh auth login'" >&2
  exit 1
fi

login=$(gh api user --jq .login)
id=$(gh api user --jq .id)
# The API returns the profile's display casing; the noreply address is lowercase.
email_login=$(printf '%s' "$login" | tr '[:upper:]' '[:lower:]')
email="${id}+${email_login}@users.noreply.github.com"

echo "login: $login"
echo "id:    $id"
echo "email: $email"

if [[ $set_identity -eq 1 ]]; then
  current_email=$(git config --local --get user.email || true)
  current_name=$(git config --local --get user.name || true)

  # The email is what links a commit to the GitHub profile. The display name
  # is cosmetic, so keep an existing human name rather than overwriting it.
  if [[ $current_email != "$email" ]]; then
    git config --local user.email "$email"
    echo "set: user.email -> $email"
  fi
  if [[ -z $current_name ]]; then
    git config --local user.name "$login"
    echo "set: user.name -> $login"
  fi
fi
