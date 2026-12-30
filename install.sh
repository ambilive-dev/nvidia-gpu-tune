#!/bin/bash
# Convenience installer: tuning script, systemd unit, resume hook. Requires sudo.
set -euo pipefail
cd "$(dirname "$0")"
sudo cp nvidia-gpu-tune.py /usr/local/sbin/nvidia-gpu-tune.py
sudo chmod +x /usr/local/sbin/nvidia-gpu-tune.py
sudo cp nvidia-power-limit.service /etc/systemd/system/nvidia-power-limit.service
sudo systemctl daemon-reload
sudo systemctl enable --now nvidia-power-limit.service

# optional but recommended: survive suspend/resume
sudo cp 99-nvidia-gpu-tune /usr/lib/systemd/system-sleep/99-nvidia-gpu-tune
sudo chmod 0755 /usr/lib/systemd/system-sleep/99-nvidia-gpu-tune
sudo touch /var/log/nvidia-gpu-tune-resume.log
echo 'OK: tuning will be applied at boot and after resume.'
