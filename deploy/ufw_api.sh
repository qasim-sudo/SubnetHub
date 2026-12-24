#!/bin/bash
# Firewall for VM2 (bsai25006-api, 192.168.6.20). Phase 3.
# Run it on VM2 from the VM CONSOLE (not over SSH), because one wrong rule can cut SSH:
#   sudo bash deploy/ufw_api.sh
# Allowed in: 8000 only from VM1 (Nginx), 22 only from the admin IP (our laptop).
# There is NO rule for 5432: PostgreSQL listens on 127.0.0.1 only, and the backend
# reaches it on the same machine, so no packet from outside ever needs to get in.

set -e

ADMIN_IP=192.168.6.1
WEB_VM_IP=192.168.6.10

ufw --force reset

ufw default deny incoming
ufw default allow outgoing

# SSH rule FIRST, before enabling, so we do not lock ourselves out.
ufw allow from $ADMIN_IP to any port 22 proto tcp comment 'SSH from admin laptop only'

# Only Nginx on VM1 may talk to the backend.
ufw allow from $WEB_VM_IP to any port 8000 proto tcp comment 'Backend, only from Nginx on VM1'

ufw --force enable
ufw status verbose
ufw status numbered
