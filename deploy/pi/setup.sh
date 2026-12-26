#!/usr/bin/env bash
# Set up a rover's Pi: start on power-up, fixed USB names, clean shutdown and
# a synced clock. README.md says what each part does.
#
#   sudo deploy/pi/setup.sh
#   sudo BASE_STATION=192.168.1.10 deploy/pi/setup.sh   # take the time from the base station too
#
# You can run it again. It overwrites what it installed, except
# /etc/twinrover/twinrover.env, which holds your settings.
#
# DESTDIR=/tmp/x installs the files under /tmp/x and changes nothing else, for the tests.
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo="$(cd "$here/../.." && pwd)"
dest="${DESTDIR:-}"
user="${SUDO_USER:-$(id -un)}"

# systemd and sed would misread a path with a space, & or % in it.
if [[ ! "$repo" =~ ^[A-Za-z0-9/._+-]+$ ]]; then
  echo "move the repo to a path with only letters, digits and / . _ + -: $repo" >&2
  exit 1
fi

if [ -z "$dest" ]; then
  [ "$(id -u)" -eq 0 ] || { echo "run it with sudo" >&2; exit 1; }
  [ "$user" != root ] || { echo "run it with sudo from the user that built ros2_ws, not as root" >&2; exit 1; }
  [ -f "$repo/ros2_ws/install/setup.bash" ] || { echo "build ros2_ws first (ros2_ws/README.md)" >&2; exit 1; }
  apt-get install -y chrony
fi

put() {   # put SOURCE TARGET: install one file, readable by all
  install -D -m 644 "$here/$1" "$dest$2"
  echo "installed $2"
}

put 99-twinrover.rules /etc/udev/rules.d/99-twinrover.rules
put journald.conf /etc/systemd/journald.conf.d/twinrover.conf
if [ -n "${BASE_STATION:-}" ]; then
  install -d "$dest/etc/chrony/sources.d"
  echo "server $BASE_STATION iburst prefer" > "$dest/etc/chrony/sources.d/twinrover.sources"
  echo "installed /etc/chrony/sources.d/twinrover.sources"
  put chrony.conf /etc/chrony/conf.d/twinrover.conf
fi
put twinrover-poweroff.path /etc/systemd/system/twinrover-poweroff.path
put twinrover-poweroff.service /etc/systemd/system/twinrover-poweroff.service
put twinrover-clock.service /etc/systemd/system/twinrover-clock.service
put tmpfiles.conf /etc/tmpfiles.d/twinrover.conf
sed -i "s|@USER@|$user|" "$dest/etc/tmpfiles.d/twinrover.conf"
put twinrover.service /etc/systemd/system/twinrover.service
sed -i -e "s|@USER@|$user|" -e "s|@REPO@|$repo|" "$dest/etc/systemd/system/twinrover.service"
if [ -e "$dest/etc/twinrover/twinrover.env" ]; then
  echo "kept /etc/twinrover/twinrover.env"
else
  put twinrover.env /etc/twinrover/twinrover.env
fi

[ -z "$dest" ] || exit 0

usermod -aG dialout "$user"
udevadm control --reload
udevadm trigger --subsystem-match=tty
systemd-tmpfiles --create /etc/tmpfiles.d/twinrover.conf
systemctl daemon-reload
systemctl restart chrony systemd-journald
systemctl enable twinrover.service twinrover-poweroff.path
echo
echo "Check /etc/twinrover/twinrover.env, then reboot."
