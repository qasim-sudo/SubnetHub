#!/bin/bash
# Sends 20 login requests quickly and prints the status code of each one.
# With the rate limit, the first few get 401 (wrong password) and the rest get 429.
# Usage:  bash deploy/test_rate_limit.sh https://192.168.6.10

URL=${1:-https://192.168.6.10}

for i in $(seq 1 20); do
    # -k: our certificate is self-signed. The password is wrong on purpose.
    code=$(curl -sk -o /dev/null -w "%{http_code}" \
        -H "Content-Type: application/json" \
        -d '{"email":"test@example.com","password":"wrong-password"}' \
        "$URL/api/v1/auth/login")
    echo "request $i: $code"
done
