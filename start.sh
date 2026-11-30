#!/bin/bash
set -euo pipefail

mkdir -p /workspace

if [ -n "${PUBLIC_KEY:-}" ]; then
  mkdir -p /root/.ssh
  chmod 700 /root/.ssh
  echo "${PUBLIC_KEY}" > /root/.ssh/authorized_keys
  chmod 600 /root/.ssh/authorized_keys
  # Ensure sshd host keys exist
  if [ ! -f /etc/ssh/ssh_host_rsa_key ]; then
    ssh-keygen -A
  fi
  mkdir -p /var/run/sshd
  /usr/sbin/sshd
fi

# Keep the container alive for interactive / RunPod use
sleep infinity
