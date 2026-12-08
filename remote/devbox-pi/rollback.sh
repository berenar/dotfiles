#!/bin/bash
# Reverts everything the devbox-pi setup created. Safe to run twice: each step checks first.
# Runs from the Mac. Pi steps go through `ssh raspberry-pi-4b` (root shell).
# DO NOT run it unless you want to remove the dev box.

set -u

PI_HOST="raspberry-pi-4b"
SSH_CONFIG_LINK="${HOME}/.ssh/config"
KNOWN_HOSTS_FILE="${HOME}/.ssh/known_hosts"
KNOWN_HOSTS_PATTERN='[hass.tail50c5d5.ts.net]:2222'
DEVBOX_KEY="${HOME}/.ssh/devbox_pi_ed25519"
DOCS_BACKUP_DIR="${HOME}/devbox-pi/backups"

say() {
  echo "[rollback] $*"
}

fail() {
  echo "[rollback] ERROR: $*" >&2
  exit 1
}

revert_pi_core() {
  say "Pi: reverting system setup"
  ssh "${PI_HOST}" 'bash -s' <<'REMOTE' || fail "Pi steps failed. Fix the cause and run this script again."
set -u

say() { echo "[pi] $*"; }
die() { echo "[pi] ERROR: $*" >&2; exit 1; }

unit_exists() {
  systemctl cat "$1" >/dev/null 2>&1
}

say "1. stop and disable units"
for unit in t3-devbox.service ssh-devbox.service; do
  if unit_exists "${unit}"; then
    systemctl disable --now "${unit}" || die "cannot stop ${unit}"
    say "stopped and disabled ${unit}"
  else
    say "${unit} not present, skip"
  fi
done

if unit_exists devbox.slice; then
  systemctl stop devbox.slice || die "cannot stop devbox.slice"
  say "stopped devbox.slice"
fi

say "2. remove unit files, slice and sshd config"
for path in \
  /etc/systemd/system/t3-devbox.service \
  /etc/systemd/system/ssh-devbox.service \
  /etc/systemd/system/multi-user.target.wants/ssh-devbox.service \
  /etc/systemd/system/multi-user.target.wants/t3-devbox.service \
  /etc/systemd/system/devbox.slice \
  /etc/ssh/sshd_devbox_config; do
  if [ -e "${path}" ] || [ -L "${path}" ]; then
    rm -f "${path}" || die "cannot remove ${path}"
    say "removed ${path}"
  fi
done

say "3. daemon-reload"
systemctl daemon-reload || die "daemon-reload failed"

say "4. unmount /home/dev"
if findmnt -rn /home/dev >/dev/null 2>&1; then
  if id dev >/dev/null 2>&1; then
    pkill -KILL -u dev 2>/dev/null
    sleep 1
  fi
  umount /home/dev || die "cannot unmount /home/dev (busy?). Stop what uses it and run again."
  say "unmounted /home/dev"
else
  say "/home/dev not mounted, skip"
fi

say "5. remove the devbox line from /etc/fstab"
FSTAB_DEVBOX_REGEX='^/srv/devbox\.img[[:space:]]+/home/dev[[:space:]]'
if grep -qE "${FSTAB_DEVBOX_REGEX}" /etc/fstab; then
  sed -i -E "\\#${FSTAB_DEVBOX_REGEX}#d" /etc/fstab || die "cannot edit /etc/fstab"
  say "removed the devbox line from /etc/fstab"
else
  say "no devbox line in /etc/fstab, skip"
fi
if [ -e /etc/fstab.devbox-bak ]; then
  if cmp -s /etc/fstab /etc/fstab.devbox-bak; then
    say "/etc/fstab is identical to /etc/fstab.devbox-bak"
  else
    say "WARNING: /etc/fstab differs from /etc/fstab.devbox-bak (other edits exist). Not restored. Backup kept."
    KEEP_FSTAB_BACKUP=yes
  fi
  if [ "${KEEP_FSTAB_BACKUP:-no}" = "no" ]; then
    rm -f /etc/fstab.devbox-bak
    say "removed /etc/fstab.devbox-bak"
  fi
fi
systemctl daemon-reload || die "daemon-reload failed"

say "6. delete /srv/devbox.img"
if [ -e /srv/devbox.img ]; then
  for loop_device in $(losetup -j /srv/devbox.img | cut -d: -f1); do
    losetup -d "${loop_device}" || die "cannot detach ${loop_device}"
    say "detached ${loop_device}"
  done
  rm -f /srv/devbox.img || die "cannot delete /srv/devbox.img"
  say "deleted /srv/devbox.img"
else
  say "/srv/devbox.img not present, skip"
fi

say "7. delete user dev and the empty /home/dev"
if findmnt -rn /home/dev >/dev/null 2>&1; then
  die "/home/dev is still mounted, refusing to delete user"
fi
if getent passwd dev >/dev/null; then
  userdel dev || die "cannot delete user dev"
  say "deleted user dev"
else
  say "user dev not present, skip"
fi
if getent group dev >/dev/null; then
  groupdel dev || die "cannot delete group dev"
  say "deleted group dev"
fi
if [ -d /home/dev ]; then
  rmdir /home/dev || die "/home/dev is not empty, check it by hand"
  say "removed /home/dev"
else
  say "/home/dev not present, skip"
fi

say "Pi state after rollback:"
getent passwd dev || echo "user dev: absent"
ls -ld /home/dev /srv/devbox.img 2>&1 | sed 's/^/  /'
systemctl is-active ssh tailscaled docker | sed 's/^/  active: /'
REMOTE
}

remove_ssh_config_block() {
  say "Mac: removing the Host devbox-pi block from the ssh config"
  local config_target
  config_target="$(realpath "${SSH_CONFIG_LINK}" 2>/dev/null)" || fail "cannot resolve ${SSH_CONFIG_LINK}"
  if ! grep -qE '^Host devbox-pi[[:space:]]*$' "${config_target}"; then
    say "no Host devbox-pi block in ${config_target}, skip"
    return 0
  fi
  local scratch_file
  scratch_file="$(mktemp)"
  cp -p "${config_target}" "${DOCS_BACKUP_DIR}/ssh_config.pre-rollback"
  awk '
    function flush() { if (have) print prev; have = 0 }
    /^Host devbox-pi[[:space:]]*$/ { skip = 1; next }
    skip && /^(Host|Match)[[:space:]]/ { skip = 0 }
    skip { next }
    { flush(); prev = $0; have = 1 }
    END {
      if (skip && have && prev ~ /^[[:space:]]*$/) have = 0
      flush()
    }
  ' "${config_target}" > "${scratch_file}" || fail "awk failed"
  cat "${scratch_file}" > "${config_target}" || fail "cannot write ${config_target}"
  rm -f "${scratch_file}"
  say "removed the block from ${config_target}"
  if cmp -s "${config_target}" "${DOCS_BACKUP_DIR}/ssh_config"; then
    say "config is identical to the original backup"
  else
    say "NOTE: config differs from ${DOCS_BACKUP_DIR}/ssh_config (other edits exist). Only the devbox-pi block was removed."
  fi
}

remove_devbox_keys() {
  say "Mac: removing the devbox ssh keys"
  local key_file
  for key_file in "${DEVBOX_KEY}" "${DEVBOX_KEY}.pub"; do
    if [ -e "${key_file}" ]; then
      trash "${key_file}" || fail "cannot trash ${key_file}"
      say "trashed ${key_file}"
    else
      say "${key_file} not present, skip"
    fi
  done
}

remove_known_hosts_entry() {
  say "Mac: removing the ${KNOWN_HOSTS_PATTERN} known_hosts line"
  if [ ! -e "${KNOWN_HOSTS_FILE}" ]; then
    say "no known_hosts file, skip"
    return 0
  fi
  local scratch_file
  scratch_file="$(mktemp)"
  grep -vF -- "${KNOWN_HOSTS_PATTERN} " "${KNOWN_HOSTS_FILE}" > "${scratch_file}"
  if cmp -s "${scratch_file}" "${KNOWN_HOSTS_FILE}"; then
    rm -f "${scratch_file}"
    say "no such line, skip"
    return 0
  fi
  cat "${scratch_file}" > "${KNOWN_HOSTS_FILE}" || fail "cannot write ${KNOWN_HOSTS_FILE}"
  rm -f "${scratch_file}"
  say "removed the line"
}

# =====================================================================
# LATER PHASES
# Later agents: add the revert steps for your phase inside revert_later_phases,
# at the END of its body, with the newest phase FIRST (reverse order).
# This function runs BEFORE the Phase 1 and Phase 2 revert steps, because later
# phases depend on the dev user, the mount and ssh-devbox.service.
# Keep every step safe to run twice: check first, then act.
# Keep the final `main "$@"` line as the last line of the file.
# =====================================================================
revert_later_phases() {
  say "Pi: reverting the t3-devbox service (Phase 4, T3 Code server)"
  ssh "${PI_HOST}" 'bash -s' <<'REMOTE' || fail "Phase 4 t3-devbox revert failed. Fix the cause and run this script again."
set -u

say() { echo "[pi] $*"; }

if systemctl cat t3-devbox.service >/dev/null 2>&1; then
  systemctl disable --now t3-devbox.service || exit 1
  say "stopped and disabled t3-devbox.service"
else
  say "t3-devbox.service not present, skip"
fi
for path in /etc/systemd/system/t3-devbox.service /etc/systemd/system/multi-user.target.wants/t3-devbox.service; do
  if [ -e "${path}" ] || [ -L "${path}" ]; then
    rm -f "${path}" || exit 1
    say "removed ${path}"
  fi
done
systemctl daemon-reload || exit 1
REMOTE

  say "Pi: reverting the apt packages installed by Phase 3 (tools)"
  ssh "${PI_HOST}" 'bash -s' <<'REMOTE' || fail "Phase 3 apt revert failed. Fix the cause and run this script again."
set -u

say() { echo "[pi] $*"; }

for package in unzip xz-utils; do
  if [ "$(dpkg-query -W -f='${Status}' "${package}" 2>/dev/null)" = "install ok installed" ]; then
    apt-get remove -y "${package}" || exit 1
    say "removed apt package ${package}"
  else
    say "apt package ${package} not installed, skip"
  fi
done
REMOTE
}

main() {
  revert_later_phases
  revert_pi_core
  remove_ssh_config_block
  remove_devbox_keys
  remove_known_hosts_entry
  say "done"
}

main "$@"
