# Phase 3: draft answers (rewrite them in your own words)

The numbers here come from our own outputs on 24 Dec 2026.

## Security

**Q1. TLS version, cipher suite, certificate.**
`curl -v` and `openssl s_client` both show **TLS 1.3** with the cipher suite
**TLS_AES_256_GCM_SHA384** (AES-256 in GCM mode, SHA-384 for the handshake hashes); the key
exchange was x25519. Certificate: subject `CN=bsai25006-web`, issuer `CN=bsai25006-web`
(the same, because it is self-signed), SAN `DNS:bsai25006-web, IP Address:192.168.6.10`,
valid from 13 Dec 2026 06:44:54 GMT to 13 Dec 2027 06:44:54 GMT (365 days).

**Q2. Why the browser warns; what a CA adds.**
A browser trusts a certificate only if it is signed by a Certificate Authority that is already
in its trust store. Ours is signed by its own key, so the browser cannot tell it apart from a
certificate an attacker made. The encryption is the same either way; what is missing is proof
of **who** is on the other end. A CA checks that the person asking for the certificate really
controls the name, and then signs it. Browsers trust the CA, so they trust the certificate.
We get the same effect by hand when we give curl `--cacert web.crt`.

**Q3. The plain-HTTP hop from VM1 to VM2.**
Anyone who can see the lab network between the VMs (for example with ARP spoofing) can read
everything: the email and password in the login request, the JWT in the Cookie header, the
MAC addresses in the API responses. They can also **change** requests and responses, because
plain HTTP has no integrity check. The Secure flag still works because it is a rule for the
**browser**: only send this cookie over HTTPS. The browser only talks to VM1, and that leg is
HTTPS. Nginx then forwards the cookie in plain text, which the flag cannot stop. To protect the
hop: run TLS on it as well (`proxy_pass https://...` with `proxy_ssl_verify on` and a trusted
certificate for VM2), or put the two VMs on a private link such as a VPN.

**Q4. Port 80.**
We **redirect** (301 to `https://`). Users who type the address without `https://` still reach
the site, and Nginx sends no page and no API answer over port 80, just the redirect. The cookie
has the Secure flag, so the browser never sends it on that first plain request. (The first
request itself is still plain; HSTS would fix that, but it is not part of this phase.)

**Q5. deny vs reject; reply packets; rule order.**
`ufw deny` **drops** the packet and sends nothing back, so the client waits until it times out
and nmap reports the port as **filtered**. `ufw reject` sends an answer (a TCP reset, or an ICMP
"port unreachable"), so the client fails at once and nmap reports **closed**. Deny tells an
attacker less and makes scans slower; reject is friendlier for our own debugging.
No rule is needed for reply packets because UFW is **stateful**: connection tracking remembers
connections that we started, and packets that belong to them (ESTABLISHED, RELATED) are
accepted before our rules are checked. Rule order matters because UFW checks the rules from the
top and uses the **first** one that matches. A `deny 8000` placed above `allow from
192.168.6.10 to port 8000` blocks Nginx too.

**Q6. Database port: closed before UFW, filtered after.**
PostgreSQL listens only on `127.0.0.1:5432`, so nothing listens on `192.168.6.20:5432`.
Before UFW the packet reaches VM2's TCP stack, which answers with a reset (RST): nmap shows
**closed**. After UFW the packet is dropped by the firewall before it reaches the TCP stack,
so there is no answer at all: nmap shows **filtered**.

**Q7. Why keep both the 127.0.0.1 binding and no firewall rule.**
Each one is enough alone, but either one can fail: someone changes `listen_addresses` to `*`,
or someone runs `ufw disable` while debugging. With both, one mistake still does not expose the
database. This is **defence in depth** (layered security), and it also follows **least
privilege**: only the backend on the same machine needs the database, so nothing else gets a path.

## Docker

**Q8. Names work on a user-defined network but not on the default bridge.**
On a user-defined network Docker runs a small DNS server for the containers (`127.0.0.11`,
seen in `/etc/resolv.conf` inside the web container). It answers with the IP of the container
or service with that name, so `getent hosts api` gives `172.28.0.3`. The default `bridge`
network is the old design and has no such DNS: containers there only get IPs. Our test
`docker run --rm busybox nslookup api` (default bridge) gave NXDOMAIN.

**Q9. What NAT does to a packet arriving on port 443 of the host.**
The packet arrives with destination `192.168.6.30:443`. In the `nat` table's PREROUTING chain,
the DOCKER chain matches it and does **DNAT**: it rewrites the destination to `172.28.0.10:443`
(the web container). The host then routes it over the `br-...` bridge to the container. The
source address is not changed, so Nginx and the backend still see the laptop's `192.168.6.1`
(our whoami showed it). Connection tracking remembers the change, so the replies get their
source changed back to `192.168.6.30:443` on the way out. Ports 8000 and 5432 have no DNAT
rule, so nothing from outside can reach them.

## Comparison: two VMs vs Docker

| Aspect | Two VMs (Phase 2–3) | Docker containers |
|---|---|---|
| IP assignment | We wrote static IPs (`192.168.6.10`, `.20`) by hand in netplan. | Docker gives each container an IP from `172.28.0.0/24` (we fixed web at `.10` in the compose file). |
| Name resolution | We added `api.lab.local` to VM1's `/etc/hosts` by hand. | Docker's DNS on lab-net resolves the service names `api` and `db` automatically. |
| Isolation / firewalling | Each VM has its own kernel, and UFW controls which ports each one accepts. | Containers share the Docker VM's kernel; only the published port 443 is reachable from outside, and UFW is not used because Docker's iptables rules go around it. |
| How a port is exposed | A service listens on the VM's address (gunicorn on `192.168.6.20:8000`) and UFW allows it. | `ports: "443:443"` adds a DNAT rule from the host's port 443 to the container's port 443. |
| Start-up time and resources | Each VM boots in about 9 s (`systemd-analyze`) and needs its own OS; VM2 uses 450 MB RAM. | `docker compose up` answers health after 7.4 s on an already running VM; the three containers use about 163 MB together (4 + 138 + 21 MB). |
