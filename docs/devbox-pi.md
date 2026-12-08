# Remote dev box on the Raspberry Pi

The Raspberry Pi 4B at home (`hass`) also works as a remote dev environment. T3 Code (or Orca) on the Mac runs agent threads and worktrees on the Pi, so they do not use the RAM of the Mac.

The Pi also runs Home Assistant and other containers 24/7. The dev box must never affect them, so it runs as a separate user with hard limits.

## How it works

```text
Mac (T3 Code app)                 Raspberry Pi 4B (DietPi, Debian 13, arm64)
-----------------                 ------------------------------------------
ssh devbox-pi  ---- Tailscale --> sshd on 100.70.74.61:2222 (ssh-devbox.service)
T3 Code app    ---- Tailscale --> t3 serve on 100.70.74.61:3773 (t3-devbox.service)
                                    |
                                    +-- devbox.slice: RAM 768M soft / 1G hard, 2 CPUs, low IO priority
                                    +-- user dev, home = /home/dev (10 GB image file)

ssh raspberry-pi-4b (root, port 22) is the admin login. The dev box does not change it.
```

| Part | What it does |
| --- | --- |
| User `dev` | Has no password, no sudo and no `docker` group (the `docker` group gives root access to the containers). |
| `/srv/devbox.img` | A 10 GB ext4 image file, mounted at `/home/dev`. The dev box can never use more than 10 GB of the SD card. |
| `devbox.slice` | A systemd slice with the limits. All dev processes run in it. |
| `ssh-devbox.service` | A second `sshd`, for `dev` only, key only. It listens on the Tailscale address only, not on the LAN. |
| `t3-devbox.service` | The T3 Code server as `dev`. The T3 Code app connects to it, and it starts the agents. |
| `OOMScoreAdjust=500` | When RAM runs out, the kernel kills dev processes before the containers. |

### Why a second `sshd` and not a user slice

DietPi masks `systemd-logind` to save RAM. Without logind:

- There is no user systemd and no linger, so `t3 service install` and `orca serve service install` do not work.
- SSH sessions do not get a `user-<uid>.slice`, so a limit on a user slice has no effect.

A separate `sshd` unit inside `devbox.slice` solves both problems. Every process that `dev` starts over SSH stays in that slice. Without logind, nothing kills processes at logout, so agents continue after a disconnect.

## Daily use

### Log in

```bash
ssh devbox-pi
```

`ssh raspberry-pi-4b` logs in as `root`. As `root` you do not see the dev files or `t3`.

### Where things are (as `dev`)

| What | Path |
| --- | --- |
| Projects that T3 Code clones, and their worktrees | `~/.t3/worktrees/<repo>/` |
| Your own clones | `~/code/` |
| `.env` files for worktrees | `~/envs/<repo>/` |
| Tools | `~/.local/bin/` (`t3`, `claude`, `gh`, `fnm`, `pnpm`), and Node through `fnm` |

### `.env` files in new worktrees

Put the `.env` files of a repo in `~/envs/<repo>/` on the Pi. The name must be the folder name of the main clone. A git `post-checkout` hook links each file into every new worktree and clone.

- The hook comes from `~/.git-template` (`init.templateDir`). git copies it into a repo only at `git clone` or `git init`, so a repo that existed before the setup does not have it.
- A repo that sets its own `core.hooksPath` (Husky, for example) does not run the hook.
- The `.env` files exist only on the Pi. Keep a copy somewhere safe.

### Use it from T3 Code

The T3 Code app on the Mac connects to the T3 server on the Pi at `http://100.70.74.61:3773`.

1. In T3 Code, turn on **Settings > Labs > Linked environments**.
2. Make a pairing code on the Pi. It is valid for 10 minutes. Treat it as a password.

   ```bash
   ssh devbox-pi 't3 pair --label mac-link --ttl 10m'
   ```

3. Link the Pi from the Mac:

   ```bash
   t3 environment link http://100.70.74.61:3773 --access auto --pairing-code <token>
   ```

4. Check with `t3 environment list`.
5. Start a thread and select the Pi environment.

Do not also add the Pi as an "SSH environment" in T3 Code. That starts a second T3 runtime (about 430 MB more), and the RAM limit does not hold two runtimes plus an agent.

To unlink, run `t3 environment unlink` on the Mac, or remove the Mac under **Settings > Sharing & access > Authorized clients** on the Pi.

### Use it from Orca

The Orca server and the T3 server do not fit together in 1 GB. Use one of them.

1. Stop the T3 server: `ssh raspberry-pi-4b 'systemctl disable --now t3-devbox'`.
2. In Orca, open **Settings > SSH > Add Target**, use the host `devbox-pi`, then select it under **Run on**.

Never use `raspberry-pi-4b` (root) as an Orca target. As root, Orca runs outside the RAM limit.

## Limits

These numbers come from the tests on 2026-12-08:

| Item | RAM |
| --- | --- |
| `t3 serve`, idle | about 290 MB RSS (430 MB with its cgroup cache) |
| One `claude` thread (Opus) | about 150 to 300 MB |
| One thread plus the T3 server | reaches the 768 MB soft limit. The kernel then slows the dev processes down, and kills nothing. |

- One agent thread at a time works. Two threads at the same time are slow.
- A dev server such as Next.js (1 to 3 GB) does not fit.
- The Pi has 3.8 GB. Home Assistant and the other containers can use up to about 4.3 GB at their peaks, and zram swap fills the gap. That is why the dev box gets only 1 GB.

## Files in this repo

`remote/devbox-pi/` holds the files that go on the Pi. It is not a stow package, so `bootstrap.sh` does not stow it into the Mac home.

| File in this repo | Path on the Pi |
| --- | --- |
| `etc/systemd/system/devbox.slice` | `/etc/systemd/system/devbox.slice` |
| `etc/systemd/system/ssh-devbox.service` | `/etc/systemd/system/ssh-devbox.service` |
| `etc/systemd/system/t3-devbox.service` | `/etc/systemd/system/t3-devbox.service` |
| `etc/ssh/sshd_devbox_config` | `/etc/ssh/sshd_devbox_config` |
| `etc/fstab.devbox` | One line, appended to `/etc/fstab` |
| `home/dev/devbox-shell.sh` | A block at the top of `/home/dev/.bashrc` and at the end of `/home/dev/.profile` |
| `home/dev/.git-template/hooks/post-checkout` | `/home/dev/.git-template/hooks/post-checkout` (mode 755) |
| `rollback.sh` | Runs from the Mac. It removes the whole setup. |

The Mac side is the `devbox-pi` block in `dotfiles/ssh/.ssh/config` and the key `~/.ssh/devbox_pi_ed25519` (not in this repo).

### Secrets (not in this repo)

| Secret | Where it lives | How to replace it |
| --- | --- | --- |
| Claude subscription token | Pi: `/home/dev/.config/devbox/claude.env` (for shells) and `/home/dev/.config/devbox/systemd.env` (for `t3-devbox`), both mode 600 | Run `claude setup-token` on the Mac, write the new value into both files, then `systemctl restart t3-devbox` |
| GitHub token | Pi: `/home/dev/.config/gh/hosts.yml` | `ssh devbox-pi 'gh auth login --with-token' < token-file` |
| SSH key | Mac: `~/.ssh/devbox_pi_ed25519`, and the public key in `/home/dev/.ssh/authorized_keys` on the Pi | Make a new key and replace the line in `authorized_keys` |

## Operations

Status, as root:

```bash
ssh raspberry-pi-4b 'systemctl status ssh-devbox t3-devbox --no-pager; systemd-cgls -u devbox.slice --no-pager'
```

RAM use and limit events:

```bash
ssh raspberry-pi-4b 'systemctl show devbox.slice -p MemoryCurrent -p MemoryPeak; cat /sys/fs/cgroup/devbox.slice/memory.events'
```

`high` counts the times the kernel slowed the dev processes down. `oom_kill` counts the processes it killed.

T3 server logs: `ssh raspberry-pi-4b 'journalctl -u t3-devbox -n 100 --no-pager'`.

### Change the RAM limit

Edit `devbox.slice` in this repo and on the Pi, then run `systemctl daemon-reload` as root. The new limit applies at once, with no restart. Change it in small steps (for example `MemoryHigh=900M`, `MemoryMax=1.2G`), and watch the containers. More RAM for the dev box means less for Home Assistant at its peaks.

### Updates

- `claude` updates itself.
- Update `t3` with `ssh devbox-pi 'curl -fsSL https://t3.codes/install.sh | sh'`, then `systemctl restart t3-devbox` as root. Keep the Pi and the Mac on the same T3 Code version.
- Update Node with `fnm install --lts && fnm default lts-latest` as `dev`.
- Update `gh` from its GitHub release (`linux_arm64` tarball in `~/.local/opt/`).

## Rebuild from scratch

Use these steps after a new SD card, or after a rollback. Run the root steps over `ssh raspberry-pi-4b`.

1. Root: the image and the mount.

   ```bash
   mkdir -p /srv && fallocate -l 10G /srv/devbox.img && chmod 600 /srv/devbox.img
   mkfs.ext4 -q -m 0 -L devbox /srv/devbox.img
   cp -a /etc/fstab /etc/fstab.devbox-bak
   cat fstab.devbox >> /etc/fstab
   mkdir -p /home/dev && systemctl daemon-reload && mount /home/dev
   ```

2. Root: the user. `usermod -p '*'` is necessary, because `sshd` refuses key logins for a locked account.

   ```bash
   useradd -d /home/dev -M -s /bin/bash -U dev
   usermod -p '*' dev
   cp -a /etc/skel/. /home/dev/ && chown -R dev:dev /home/dev && chmod 750 /home/dev
   ```

3. Root: copy the files from `remote/devbox-pi/etc/` to `/etc/`. Then check them, and start `sshd`:

   ```bash
   sshd -t -f /etc/ssh/sshd_devbox_config
   systemd-analyze verify /etc/systemd/system/devbox.slice /etc/systemd/system/ssh-devbox.service
   systemctl daemon-reload && systemctl enable --now ssh-devbox
   ```

4. Mac: make the key `~/.ssh/devbox_pi_ed25519`. Put its public key in `/home/dev/.ssh/authorized_keys` on the Pi (`.ssh` mode 700, file mode 600, owner `dev`).
5. Gate check: `ssh devbox-pi cat /proc/self/cgroup` must print `0::/devbox.slice/ssh-devbox.service`. If it prints something else, the limits do not apply, so stop and fix this first.
6. `dev`: put the block of `devbox-shell.sh` at the top of `~/.bashrc` and at the end of `~/.profile`. It must come before the "not interactive" return of `.bashrc`, because T3 Code and Orca run commands without an interactive shell.
7. `dev`: install the tools into the home folder:
   - `fnm` with `--install-dir ~/.local/share/fnm --skip-shell`, then `fnm install --lts` and `fnm default lts-latest`.
   - `npm install -g pnpm` (Node 25 and later do not include corepack).
   - `claude` with `curl -fsSL https://claude.ai/install.sh | bash`.
   - `gh` from the `linux_arm64` release tarball, into `~/.local/opt/`, linked from `~/.local/bin/gh`.
   - `t3` with `curl -fsSL https://t3.codes/install.sh | sh`.
8. `dev`: the git setup:

   ```bash
   git config --global init.templateDir ~/.git-template
   git config --global init.defaultBranch main
   git config --global pull.rebase true
   mkdir -p ~/envs ~/code
   ```

   Copy `home/dev/.git-template/hooks/post-checkout` to `~/.git-template/hooks/`, with mode 755.
9. Secrets: write the Claude token into `claude.env` (`export CLAUDE_CODE_OAUTH_TOKEN=...`) and `systemd.env` (`CLAUDE_CODE_OAUTH_TOKEN=...`), both mode 600. Then log in `gh`, and run `gh auth setup-git`.
10. Root: copy `t3-devbox.service`, then `systemctl daemon-reload && systemctl enable --now t3-devbox`.
11. Mac: link the Pi in T3 Code (see "Use it from T3 Code").

## Rollback

```bash
bash ~/dotfiles/remote/devbox-pi/rollback.sh
```

The script:

1. Stops and removes `t3-devbox`, `ssh-devbox` and `devbox.slice`.
2. Unmounts and deletes the image.
3. Restores `/etc/fstab` from `/etc/fstab.devbox-bak`.
4. Removes the user `dev`.
5. Removes `unzip` and `xz-utils`. It does not revert the `liblzma5` upgrade.
6. On the Mac, removes the `devbox-pi` block, the key and the `known_hosts` line.

You can safely run it twice. It uses `~/devbox-pi/backups/ssh_config` (the setup log folder on the Mac, not in this repo) to check the SSH config, and it works without it. After a rollback, revoke the Claude and GitHub tokens.

The full log of the first setup (commands, baseline, checks) is in `~/devbox-pi/` on the Mac.
