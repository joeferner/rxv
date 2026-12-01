#!/usr/bin/env bash
#
# Runs once at container creation, BEFORE the VS Code server installs
# extensions. Docker creates a fresh named volume owned by root:root, and the
# Claude Code extension writes as `vscode`, so the chown has to happen before
# that extension ever starts. postCreateCommand would be too late.

set -euo pipefail

log() { printf '\n\033[1;34m==>\033[0m %s\n' "$*"; }

# --- volume ownership -------------------------------------------------------
for d in "$HOME/.claude" "$HOME/.config/gh"; do
  sudo mkdir -p "$d"
  sudo chown -R "$(id -u):$(id -g)" "$d"
  chmod 700 "$d"
done
log "Claimed persistent volumes for $(id -un)"

# --- git config -------------------------------------------------------------
# ~/.gitconfig-host is the host's ~/.gitconfig, mounted read-only. Include it
# rather than copy it, so edits on the host apply without a rebuild.
GITCONFIG_HOST="$HOME/.gitconfig-host"
if [ -f "$GITCONFIG_HOST" ]; then
  if ! git config --global --get-all include.path 2>/dev/null | grep -qx "$GITCONFIG_HOST"; then
    git config --global --add include.path "$GITCONFIG_HOST"
  fi
  log "Including host git config: $(git config user.name) <$(git config user.email)>"
else
  log "No host git config at $GITCONFIG_HOST — set user.name/user.email by hand"
fi

# --- ssh keys ---------------------------------------------------------------
# ~/.ssh-host is the host's ~/.ssh, mounted read-only (see devcontainer.json).
# Copy rather than symlink: ssh refuses a key that is group- or world-readable,
# and it needs to append to known_hosts. Runs on every create, so rotating a key
# on the host just needs a rebuild.
SSH_HOST_DIR="$HOME/.ssh-host"
SSH_DIR="$HOME/.ssh"

if [ -d "$SSH_HOST_DIR" ] && [ -n "$(ls -A "$SSH_HOST_DIR" 2>/dev/null)" ]; then
  mkdir -p "$SSH_DIR"
  # Merge, not replace: the base image may ship a known_hosts worth keeping.
  if [ -f "$SSH_HOST_DIR/known_hosts" ]; then
    cat "$SSH_DIR/known_hosts" "$SSH_HOST_DIR/known_hosts" 2>/dev/null \
      | sort -u > "$SSH_DIR/known_hosts.merged"
    mv "$SSH_DIR/known_hosts.merged" "$SSH_DIR/known_hosts"
  fi
  find "$SSH_HOST_DIR" -maxdepth 1 -type f ! -name known_hosts \
    -exec cp -f {} "$SSH_DIR/" \;
  chmod 700 "$SSH_DIR"
  find "$SSH_DIR" -maxdepth 1 -type f -exec chmod 600 {} \;
  find "$SSH_DIR" -maxdepth 1 -name '*.pub' -exec chmod 644 {} \;
  [ -f "$SSH_DIR/known_hosts" ] && chmod 644 "$SSH_DIR/known_hosts"
  log "Installed SSH keys from host: $(find "$SSH_DIR" -maxdepth 1 -name 'id_*' ! -name '*.pub' -printf '%f ' 2>/dev/null)"
else
  log "No host SSH keys found at $SSH_HOST_DIR — git push over SSH will fail"
fi
