#!/usr/bin/env bash
#
# Runs once when the dev container is created.

set -euo pipefail

log() { printf '\n\033[1;34m==>\033[0m %s\n' "$*"; }

# --- dependencies -----------------------------------------------------------
# Into .venv on the bind-mounted repo, from uv.lock, exactly as CI installs them.
log "Installing dependencies (uv sync --locked)"
uv sync --locked

# --- git blame --------------------------------------------------------------
# Skip formatting-only commits (the ruff reformat) in `git blame`, as GitHub
# already does. Repo-local, so it doesn't touch the host's git config.
git config blame.ignoreRevsFile .git-blame-ignore-revs

# --- verify git push will work ----------------------------------------------
# origin is an SSH remote; on-create.sh installed the host's keys into ~/.ssh.
# GitHub exits non-zero on `ssh -T` even when auth succeeds, so match the
# greeting rather than the status code.
log "Checking GitHub SSH auth"
if ! ls "$HOME"/.ssh/id_* >/dev/null 2>&1; then
  echo "  No SSH key in ~/.ssh: the host's ~/.ssh holds none. git push will fail."
elif ssh -o StrictHostKeyChecking=accept-new -o ConnectTimeout=10 \
       -o BatchMode=yes -T git@github.com 2>&1 | grep -q "successfully authenticated"; then
  log "GitHub SSH auth OK — git push will work"
else
  cat <<'EOF'
  A key is present but GitHub did not accept it without prompting. Either the
  key is not on your GitHub account (`gh ssh-key list`), or it has a passphrase,
  in which case push still works and just asks for it. To be asked only once:

    eval "$(ssh-agent -s)" && ssh-add ~/.ssh/id_ed25519
EOF
fi

log "Dev container ready"
printf '  python  %s\n' "$(uv run python --version | cut -d' ' -f2)"
printf '  uv      %s\n' "$(uv --version | cut -d' ' -f2)"
printf '  ruff    %s\n' "$(uv run ruff --version | cut -d' ' -f2)"
