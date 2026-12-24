# Phase 3 evidence: what to capture and how

Every screenshot must show the machine's name in the prompt (`strawhat@bsai25006-web`,
`...-api`, `...-docker`, or the laptop). "Laptop" means the host PC at `192.168.6.1`,
which is also our admin IP and the "third machine" for nmap.

One-time on the laptop, so names work without `--resolve` (needs sudo):

```
echo "192.168.6.10  bsai25006-web"    | sudo tee -a /etc/hosts
echo "192.168.6.30  bsai25006-docker" | sudo tee -a /etc/hosts
scp strawhat@192.168.6.10:/etc/nginx/certs/web.crt ~/web.crt
scp strawhat@192.168.6.30:subnethub/docker/certs/web.crt ~/docker.crt
```

`web.crt` is the public certificate, so it is fine to copy. Never copy `web.key`.

## A. Security on the VMs

### 1. TLS (laptop)

```
curl -vk https://192.168.6.10/api/v1/health
openssl s_client -connect 192.168.6.10:443 </dev/null
curl -v --cacert ~/web.crt https://bsai25006-web/api/v1/health
```

Show: `SSL connection using TLSv1.3 / TLS_AES_256_GCM_SHA384`, `subject: CN=bsai25006-web`,
`issuer: CN=bsai25006-web` (self-signed: subject = issuer), the start and expire dates,
`subjectAltName ... matches`, `verify result: 0` with `--cacert`, and `HTTP/1.1 200`.
Also run `curl https://192.168.6.10/api/v1/health` (no `-k`, no `--cacert`) to show error 60:
the laptop does not trust the certificate until we give it `web.crt`.

TLS versions: `curl -k --tlsv1.2 --tls-max 1.2 https://192.168.6.10/` works, because 1.2 is allowed.
Port 80: `curl -I http://192.168.6.10/devices` shows `301 Moved Permanently` to `https://`.

### 2. Cookie flags (laptop + browser)

```
curl -v --cacert ~/web.crt -c jar.txt -H "Content-Type: application/json" \
  -d '{"email":"<user email>","password":"<password>"}' https://bsai25006-web/api/v1/auth/login
```

Show the `set-cookie:` line: `HttpOnly; ... SameSite=strict; Secure`. Blur the token value.
Then in Firefox or Chrome open `https://192.168.6.10`, log in, press F12 → Storage (Firefox) or
Application (Chrome) → Cookies, and screenshot the `access_token` row with the HttpOnly,
Secure and SameSite columns.

### 3. Rate limit (laptop, then VM1)

```
bash deploy/test_rate_limit.sh https://192.168.6.10
```

Wait one minute after any other login first. Show 4 × `401` (wrong password on purpose),
then `429` for the rest. Then on VM1:

```
sudo tail -20 /var/log/nginx/access.log | grep auth/login
sudo grep "limiting requests" /var/log/nginx/error.log | tail -3
```

Show the same 401s and 429s in the access log, and `limiting requests ... by zone "login"`.

### 4. App block vs firewall block (laptop)

```
curl -k -w "\nHTTP %{http_code}\n" https://192.168.6.10/api/v1/labs
curl -m 5 http://192.168.6.20:8000/api/v1/labs; echo "exit code $status"
```

(`$status` is fish. In bash use `$?`.)
The first is the app saying no: an instant `401` in our JSON format. The second is the
firewall saying no: no answer at all, curl gives up after 5 s (exit code 28).

### 5. Firewall (both VMs + laptop)

Before enabling UFW (if you redo it), and after:

```
nmap -Pn -p 22,80,443,8000,5432 192.168.6.10        # laptop
nmap -Pn -p 22,80,443,8000,5432 192.168.6.20        # laptop
sudo ufw status verbose                              # VM1 and VM2
sudo ufw status numbered                             # VM1 and VM2
```

Before: closed ports say `closed` (the VM answers with a reset). After: they say `filtered`
(UFW drops the packet, so no answer). Save both `ufw status` outputs as text files for the ZIP.

Firewall test table (each line is one `nc -vz -w 3 <ip> <port>` on the "From" machine):

| Test | From | To | Command | Expected |
|---|---|---|---|---|
| HTTPS request | Laptop | VM1:443 | `curl --cacert ~/web.crt https://bsai25006-web/api/v1/health` | Allowed |
| API connection | Laptop | VM2:8000 | `nc -vz -w 3 192.168.6.20 8000` | Blocked (timed out) |
| API connection | VM1 | VM2:8000 | `nc -vz -w 3 192.168.6.20 8000` | Allowed (succeeded) |
| Database | Laptop | VM2:5432 | `nc -vz -w 3 192.168.6.20 5432` | Not reachable |
| Database | VM1 | VM2:5432 | `nc -vz -w 3 192.168.6.20 5432` | Not reachable |
| Database | VM2 | localhost:5432 | `nc -vz -w 3 127.0.0.1 5432` | Allowed |
| Other port | Laptop | VM1:8080 | `nc -vz -w 3 192.168.6.10 8080` | Blocked (timed out) |

## B. Docker (on bsai25006-docker unless it says laptop)

### 6. Containers and network

```
cd ~/subnethub/docker
docker compose ps
docker network ls
docker network inspect lab-net
```

Show: three containers, only web has `0.0.0.0:443->443/tcp`. `lab-net` is a bridge with
subnet `172.28.0.0/24`, gateway `172.28.0.1`, and the IP of each container
(web is fixed at `172.28.0.10`).

### 7. Name resolution

```
docker exec subnethub-web-1 getent hosts api
docker exec subnethub-web-1 getent hosts db
docker exec subnethub-web-1 cat /etc/resolv.conf
docker run --rm busybox nslookup api
```

Show: `api` and `db` turn into their lab-net IPs, through Docker's DNS server `127.0.0.11`.
The last command runs a container on the **default** bridge, where the name `api` is unknown
(NXDOMAIN). That is the answer to Q8.

### 8. Bridge and NAT

```
ip -br addr
sudo iptables -t nat -L DOCKER -n -v
```

Show: `br-...` with `172.28.0.1/24` (the lab-net bridge, the containers' gateway) and the rule
`DNAT tcp dpt:443 to:172.28.0.10:443`. Run one `curl` from the laptop and run the iptables
command again: the `pkts` counter goes up.

### 9. Ports that are not published

On the Docker VM and from the laptop:

```
curl -k https://localhost/api/v1/health                 # Docker VM: "database": true
nc -vz -w 3 192.168.6.30 8000                           # Docker VM and laptop: refused
nc -vz -w 3 192.168.6.30 5432                           # Docker VM and laptop: refused
nmap -Pn -p 22,80,443,8000,5432 192.168.6.30            # laptop: only 22 and 443 open
```

Note for the report: the Docker VM itself can still reach `172.28.0.3:8000`, because the VM is
the bridge's gateway. No other machine can: the laptop has no route to `172.28.0.0/24`.

### 10. Same tests on Docker (laptop)

```
curl -v --cacert ~/docker.crt https://bsai25006-docker/api/v1/health
bash deploy/test_rate_limit.sh https://192.168.6.30
```

Then log in (cookie flags), call `DELETE /api/v1/labs/999` as a normal user (403) and without
the cookie (401), exactly as in steps 2 and 4.

### 11. Start-up time and resources

```
cd ~/subnethub/docker && docker compose down && time docker compose up -d
docker stats --no-stream
docker images
```

On VM1 and VM2: `systemd-analyze` and `free -m`. These numbers go in the comparison table.

## C. Break and fix

See `docs/BREAK_AND_FIX.md`. For every fault: a screenshot of the symptom, of the command that
showed the cause, and of the check after the fix. Fill in the results table.
