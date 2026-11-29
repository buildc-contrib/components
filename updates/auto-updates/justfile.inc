# Update the system image and Flatpaks
[group('System')]
update:
	#!/usr/bin/bash
	SERVICE="bootc-fetch-apply-updates.service"
	if systemctl is-active --quiet "$SERVICE"; then
		echo "Automatic updates are currently running, use \`journalctl -fexu $SERVICE\` to see logs"
		exit 1
	fi
	echo "==> Updating system image..."
	if command -v rpm-ostree >/dev/null 2>&1 && [ -f /etc/rpm-ostreed.conf ] && \
		grep -qE '^[[:space:]]*LockLayering[[:space:]]*=[[:space:]]*true' /etc/rpm-ostreed.conf; then
		sudo bootc upgrade
	else
		rpm-ostree upgrade
	fi
	echo "==> Updating flatpaks..."
	if flatpak remotes | grep -q system; then
		flatpak update -y
	fi
	if flatpak remotes | grep -q user; then
		flatpak update --user -y
	fi
	echo "Done."
