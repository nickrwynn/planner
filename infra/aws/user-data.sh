#!/bin/bash
# Lightsail cloud-init bootstrap for StudyFlows (Ubuntu 24.04).
# Installs Docker Engine and the Compose plugin, then writes the marker
# that scripts/aws-lightsail-up.ps1 probes over SSH.
# The marker lives outside /opt/studyflows so a first clone into that
# directory is not blocked by a non-empty tree.
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive

install_docker() {
  apt-get update
  apt-get install -y --no-install-recommends ca-certificates curl git gnupg
  install -m 0755 -d /etc/apt/keyrings
  if [ ! -f /etc/apt/keyrings/docker.gpg ]; then
    curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
    chmod a+r /etc/apt/keyrings/docker.gpg
  fi
  . /etc/os-release
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu ${VERSION_CODENAME} stable" \
    > /etc/apt/sources.list.d/docker.list
  apt-get update
  apt-get install -y --no-install-recommends docker-ce docker-ce-cli containerd.io docker-compose-plugin
  systemctl enable --now docker
}

if ! command -v docker >/dev/null 2>&1; then
  install_docker
fi

if ! docker compose version >/dev/null 2>&1; then
  install_docker
fi

usermod -aG docker ubuntu || true
mkdir -p /opt/studyflows /var/lib/studyflows
chown ubuntu:ubuntu /opt/studyflows
touch /var/lib/studyflows/bootstrap-docker-ready
chown ubuntu:ubuntu /var/lib/studyflows/bootstrap-docker-ready
