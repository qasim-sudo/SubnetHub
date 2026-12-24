# Break and fix (Phase 3, part 5)

Each of us breaks the VM deployment 3 times, one fault at a time, **from the VM console**
(virt-manager window, not SSH), without telling the other person which fault it is.
The other person finds and fixes it, working **from the bottom of the ladder up**.

No one may use the same fault twice. Write down who broke it, who fixed it, the time it
took and the tools used, in the order they were used (table at the end).

```
3. Application   curl -v, Nginx and backend logs     cert name, JWT secret, DB password, rate limit
2. Transport     ss -tulnp, nc -vz, nmap             bind address, proxy_pass port, firewall rule
1. Link / IP     ping, ip addr, ip route             subnet mask
   start here and move up
```

## Before you start

1. Both VMs work: `curl --cacert web.crt https://bsai25006-web/api/v1/health` gives `"database": true`.
2. The person who breaks it makes a backup of the file they will change, for example
   `sudo cp -p /etc/nginx/sites-available/lab /root/lab.backup`.
3. The person who fixes it starts a timer when they are told "it is broken".

## The fault menu

Ali picks his 3 faults from list A, Qasim picks his 3 from list B. Do them in any order
and keep the choice secret. Each fault was tried once on our VMs (24 Dec 2026) to check
the symptom and the fix. Those test results are under "What we saw".

### List A (Ali breaks, Qasim fixes)

#### A1. Wrong subnet mask on VM2 (layer 1)

Break (VM2 console): in `/etc/netplan/60-lab.yaml` change `192.168.6.20/24` to
`192.168.6.20/30`, then `sudo netplan apply`.

What we saw:
- Laptop: `curl` to VM1 hangs and then times out. The frontend still loads, only `/api/` fails.
- VM1: `ping 192.168.6.20` has 100% packet loss, but `ip neigh` still shows VM2's MAC as REACHABLE.
- VM2: `ip addr` shows `192.168.6.20/30`. A /30 holds only .20 to .23, so .10 is no longer "on-link".
  `ip route get 192.168.6.10` says `via 10.0.2.2 dev enp1s0`: VM2 sends its replies out the
  NAT adapter instead of the lab adapter.
- Surprise: `ping 192.168.6.10` **from VM2** still works, because that ping goes out through the
  NAT adapter and the laptop. This is exactly why you must read `ip route`, not just `ping`.

Fix: put `/24` back in the netplan file, `sudo netplan apply`, check `ip -br addr`.

#### A2. Backend bound to 127.0.0.1 (layer 2)

Break (VM2 console): in `/etc/systemd/system/subnethub.service` change
`--bind 192.168.6.20:8000` to `--bind 127.0.0.1:8000`, then
`sudo systemctl daemon-reload && sudo systemctl restart subnethub`.

What we saw:
- Laptop: `502 Bad Gateway` from Nginx, straight away (no waiting).
- VM1: `ping 192.168.6.20` works. `nc -vz 192.168.6.20 8000` gives **Connection refused**.
  `/var/log/nginx/error.log`: `connect() failed (111: Connection refused) while connecting to upstream`.
- VM2: `systemctl is-active subnethub` says `active` (so "is it running?" is not enough).
  `sudo ss -tlnp | grep 8000` shows `127.0.0.1:8000`: only VM2 itself can connect.

Fix: change the bind back to `192.168.6.20:8000`, daemon-reload, restart, check `ss -tlnp`.

#### A3. JWT secret changed (layer 3)

Break (VM2 console): change the `JWT_SECRET=` line in `/opt/subnethub/.env` to any other
value, then `sudo systemctl restart subnethub`.

What we saw:
- Laptop: health still gives 200 and `database: true`, so the network is fine.
  A user who was logged in now gets `401 {"message": "Invalid login token"}` on `/auth/me`.
  Logging in again works (a new token is signed with the new secret).
- VM2: `journalctl -u subnethub` shows `GET /api/v1/auth/me -> 401`.
  `stat /opt/subnethub/.env` shows the file was changed a minute ago.
- Why: the old cookie was signed with the old secret, so the signature check fails.

Fix: put the original secret back (from the backup or your password manager) and restart.
The old cookie works again.

### List B (Qasim breaks, Ali fixes)

#### B1. Wrong proxy_pass port (layer 2)

Break (VM1 console): in `/etc/nginx/sites-available/lab` change both
`proxy_pass http://api.lab.local:8000;` lines to `:8001`, then
`sudo nginx -t && sudo systemctl reload nginx`.

What we saw:
- Laptop: the frontend loads (200), but every `/api/` request waits 60 seconds and then gives
  **504 Gateway Timeout** (not 502).
- VM1: `ping api.lab.local` works. `nc -vz 192.168.6.20 8000` **succeeds**, so the backend is fine.
  `error.log`: `upstream timed out ... upstream: "http://192.168.6.20:8001/..."`: the port is wrong.
- Why a timeout and not "refused": UFW on VM2 has no rule for 8001, so it drops the packets
  silently. Without the firewall it would be a fast 502.

Fix: change both lines back to `:8000`, `nginx -t`, reload.

#### B2. Firewall rule with the wrong source (layer 2)

Break (VM2 console):
```
sudo ufw delete allow from 192.168.6.10 to any port 8000 proto tcp
sudo ufw allow from 192.168.6.11 to any port 8000 proto tcp
```

What we saw:
- Laptop: `504` after 60 seconds.
- VM1: `ping 192.168.6.20` works, `nc -vz 192.168.6.20 8000` **times out** (dropped, not refused).
- VM2: `ss -tlnp` shows gunicorn on `192.168.6.20:8000` (so the backend is fine).
  `sudo ufw status numbered` shows the rule is for `192.168.6.11`.
  `sudo dmesg | grep 'UFW BLOCK'` shows `SRC=192.168.6.10 DST=192.168.6.20 DPT=8000`.

Fix:
```
sudo ufw status numbered
sudo ufw delete <number of the .11 rule>
sudo ufw allow from 192.168.6.10 to any port 8000 proto tcp comment 'Backend, only from Nginx on VM1'
```

#### B3. Certificate with the wrong name (layer 3)

Break (VM1 console): copy `deploy/make_cert.sh` to `~/deploy/` on VM1 first. Back up
`/etc/nginx/certs/`, then make a certificate for the wrong host
and restart Nginx:
```
sudo cp -rp /etc/nginx/certs /root/certs.backup
sudo bash ~/deploy/make_cert.sh bsai25006-api 192.168.6.20 /etc/nginx/certs
sudo systemctl restart nginx
```
(Use `restart`, not `reload`: after a reload the old workers can keep serving the old
certificate for a short time, which confused our first test.)

What we saw:
- Laptop: `curl --cacert web.crt https://bsai25006-web/...` fails with
  `curl: (60) SSL: no alternative certificate subject name matches target hostname 'bsai25006-web'`.
  With `-k` it still gives 200, so the app and network are fine.
- `openssl s_client -connect 192.168.6.10:443 | openssl x509 -noout -subject -ext subjectAltName`
  shows `CN=bsai25006-api` and `IP Address:192.168.6.20`: the wrong name and IP.

Fix: copy the backup back (`sudo cp -p /root/certs.backup/* /etc/nginx/certs/`),
`sudo nginx -t`, `sudo systemctl restart nginx`.

### Spare faults (if you want to swap one)

- **Wrong DB password** (layer 3): change the password in `DATABASE_URL` in `/opt/subnethub/.env`,
  restart. Health shows `database: false`; the backend log shows the login to PostgreSQL failing.
- **Rate limit too strict** (layer 3): set `rate=1r/m` and `burst=0` in the Nginx file. The first
  login works, the second one at once gives 429. Look at `limit_req` in the config and
  `limiting requests` in `error.log`.
- **Deny before allow** (layer 2): `sudo ufw insert 1 deny 8000/tcp` on VM2. UFW stops at the first
  rule that matches, so the allow for .10 is never reached. `ufw status numbered` shows the order.

## Results table (fill in on the day)

| # | Broken by | Fixed by | Fault | Symptom | Tools used (in order) | Root cause | Fix | Time taken |
|---|---|---|---|---|---|---|---|---|
| 1 | Ali | Qasim | | | | | | |
| 2 | Qasim | Ali | | | | | | |
| 3 | Ali | Qasim | | | | | | |
| 4 | Qasim | Ali | | | | | | |
| 5 | Ali | Qasim | | | | | | |
| 6 | Qasim | Ali | | | | | | |

After each fault: check that health works again through VM1 before the next one starts.
Take a screenshot of the symptom and of the command that showed the cause, for the report.
