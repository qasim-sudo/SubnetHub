#!/bin/bash
# Firewall for VM1 (bsai25006-web, 192.168.6.10). Phase 3.
# Run it on VM1 from the VM CONSOLE (not over SSH), because one wrong rule can cut SSH:
#   sudo bash deploy/ufw_web.sh
# Allowed in: 443 from anywhere, 80 from anywhere (only to send the 301 redirect),
# 22 only from the admin IP (our laptop). Everything else coming in is dropped.

set -e

ADMIN_IP=192.168.6.1

# Start from a clean set of rules.
ufw --force reset

# Drop every new connection coming in, allow everything going out.
# Reply packets for connections we started are allowed automatically (UFW tracks them).
ufw default deny incoming
ufw default allow outgoing

# SSH rule FIRST, before enabling, so we do not lock ourselves out.
ufw allow from $ADMIN_IP to any port 22 proto tcp comment 'SSH from admin laptop only'

# HTTPS for everyone, and HTTP only so Nginx can answer with the 301 redirect.
ufw allow 443/tcp comment 'HTTPS (Nginx)'
ufw allow 80/tcp comment 'HTTP, only redirects to HTTPS'

ufw --force enable
ufw status verbose
ufw status numbered
