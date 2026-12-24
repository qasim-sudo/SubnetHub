#!/bin/bash
# Makes a self-signed certificate for Nginx (Phase 3).
# Usage:  bash make_cert.sh <hostname> <ip> <output folder>
#   VM1:        sudo bash deploy/make_cert.sh bsai25006-web 192.168.6.10 /etc/nginx/certs
#   Docker VM:  bash deploy/make_cert.sh bsai25006-docker 192.168.6.30 docker/certs
# It writes web.crt (the certificate, can be shared) and web.key (the private key, keep it secret).

set -e

if [ $# -ne 3 ]; then
    echo "Usage: bash make_cert.sh <hostname> <ip> <output folder>"
    exit 1
fi

HOST_NAME=$1
HOST_IP=$2
OUT_DIR=$3

mkdir -p "$OUT_DIR"

# -x509: make a certificate directly (self-signed, no CA)
# -nodes: do not put a password on the key, so Nginx can start by itself
# CN = the hostname, SAN = the hostname and the IP (browsers and curl check the SAN)
openssl req -x509 -newkey rsa:2048 -sha256 -days 365 -nodes \
    -keyout "$OUT_DIR/web.key" -out "$OUT_DIR/web.crt" \
    -subj "/CN=$HOST_NAME" \
    -addext "subjectAltName=DNS:$HOST_NAME,IP:$HOST_IP"

chmod 600 "$OUT_DIR/web.key"
echo "Made $OUT_DIR/web.crt and $OUT_DIR/web.key for $HOST_NAME ($HOST_IP)"
