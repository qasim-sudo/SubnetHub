# SubnetHub

**University Subnet Management System**

SubnetHub is a web app that helps a university manage the IP addresses of its computer labs.

Course project for the Data Communication and Computer Networks Lab, ITU Lahore.
Team: **Ali** and **Qasim**.

> **Status: Phase 3 (Network Security, Docker & Submission).** Phase 1 built the backend, database and socket programs. Phase 2 added the Vue 3 frontend and ran the app on two VMs. Phase 3 locks the VMs down (HTTPS, login rate limit, UFW) and runs the same app in Docker on a third VM.

---

## The idea

Every computer on a network needs an IP address. A university has many labs, and each lab has many computers. When these addresses are tracked by hand or in spreadsheets, things go wrong: two computers end up with the same IP, new lab networks clash with old ones, and nobody knows which address belongs to whom.

SubnetHub keeps all of this in one place.

---

## What it does

### 1. IP address management

- Admins create **labs** and give each lab an IPv4 **subnet** (for example `10.10.1.0/24`).
- SubnetHub works out the subnet details with Python's `ipaddress` module: network address, broadcast address, subnet mask, usable host range, and how many addresses are used and free.
- It blocks mistakes: overlapping subnets, a gateway outside its subnet, or one IP given to two devices.
- Users register their devices. The device **MAC address is encrypted in the database** (Fernet).
- Users **request an IP** for a device in a lab. When an admin approves, SubnetHub **picks the next free IP**, skipping the network, broadcast and gateway addresses.
- IPs can be **released**, and a released IP is given out again later.

### 2. Socket programs: who is connecting?

`sockets/server.py` is a TCP server on port 9000. It prints the client's `IP:port` and replies `LOCAL` or `REMOTE`. `sockets/client.py` connects to it. They are used for the four socket tests in the Phase 1 brief (see `docs/SOCKET_TESTS.md`).

The backend has the same idea in `GET /api/v1/whoami`.

---

## Who uses it

| Role | What they can do |
|---|---|
| **user** | Register, log in, change password, register devices, request IPs, see their own requests and IPs, release their own IP |
| **admin** | Everything a user can do, plus manage labs and subnets, approve or reject requests and release any IP |

## Main endpoints (all under `/api/v1`)

| Area | Endpoints |
|---|---|
| System | `GET /health`, `GET /whoami` |
| Auth | `POST /auth/register`, `POST /auth/login`, `POST /auth/logout`, `GET /auth/me`, `PUT /auth/password` |
| Labs (admin changes) | `GET /labs`, `GET /labs/{id}`, `POST /labs`, `PUT /labs/{id}`, `DELETE /labs/{id}` |
| Subnets (admin changes) | `GET /subnets`, `GET /subnets/{id}`, `POST /subnets`, `PATCH /subnets/{id}`, `DELETE /subnets/{id}` |
| Devices | `GET /devices`, `GET /devices/{id}`, `POST /devices`, `DELETE /devices/{id}` |
| IP requests | `GET /ip-requests`, `POST /ip-requests`, `PATCH /ip-requests/{id}/approve` (admin), `PATCH /ip-requests/{id}/reject` (admin) |
| Allocations | `GET /allocations`, `POST /allocations/{id}/release` |

Every response uses one JSON format: `{"success": true, "data": ..., "message": ...}` or `{"success": false, "error": {"code": ..., "message": ...}}`. Not logged in gives **401**, logged in but not allowed gives **403**, bad input gives **400**.

---

## Frontend pages

| Page | Who | What it does |
|---|---|---|
| Status | everyone | server, database online/offline, your connection (local/remote) |
| Log in, Register | everyone | sign in, create an account |
| Devices | user | the form (name, type, MAC) and the list of your devices with their IPs |
| Request IP | user | ask for an IP for a device in a lab; see your requests and their status |
| My IPs | user | your allocated IPs; release one |
| Labs | logged in (admin can edit) | labs and subnets with used/free; admin creates labs and subnets |
| Approve | admin | approve (next free IP) or reject (with a note) IP requests |
| Account | logged in | your details, change password, log out |

The login token is an HttpOnly cookie, so the frontend never sees it; it asks `GET /api/v1/auth/me` who is logged in. The dark/light theme choice is the only thing saved in the browser.

## Tech stack

| Layer | Choice |
|---|---|
| Backend | FastAPI (Python 3.12), run with uvicorn on port 8000 |
| Database | PostgreSQL 16 on `127.0.0.1:5432` only, SQLAlchemy ORM + psycopg2-binary |
| Security | PyJWT (HS256) in an httponly cookie, bcrypt, cryptography (Fernet), python-dotenv |
| Sockets | Python `socket` module, TCP port 9000 |
| Frontend | Vue 3 + Vite, vue-router, plain `fetch` (relative `/api/v1/...` URLs) |
| Servers (Phase 2) | Nginx on VM1; gunicorn with uvicorn workers under systemd on VM2 |
| Security (Phase 3) | Self-signed TLS (TLS 1.2/1.3 only), Nginx `limit_req` on login, UFW on both VMs |
| Containers (Phase 3) | Docker Engine + Compose: `nginx:stable`, `python:3.12-slim`, `postgres:16` |
| Tooling | uv, pytest, npm |

## Ports

| Port | Service | Bound to |
|---|---|---|
| 80 | Nginx on VM1 (Phase 3: only a 301 redirect to HTTPS) | all interfaces of VM1 |
| 443 | Nginx with TLS (Phase 3, VM1 and the web container) | VM1; Docker VM (the only published port) |
| 8000 | FastAPI backend | laptop: `0.0.0.0`; VM2: `192.168.6.20` (gunicorn) |
| 9000 | Socket server | `127.0.0.1` or `0.0.0.0` (depends on the test) |
| 5432 | PostgreSQL | `127.0.0.1` only (refused from other PCs) |

---

## Quick start

Tested on Arch Linux with bash. You need `uv` and PostgreSQL 16 running on this laptop.

### 1. PostgreSQL 16 (once)

PostgreSQL 16 comes from the AUR package `postgresql16`. It installs to `/opt/postgresql16` and only listens on `localhost` by default.

```bash
yay -S postgresql16
sudo -iu postgres /opt/postgresql16/bin/initdb --locale=C.UTF-8 --encoding=UTF8 \
  -D /var/lib/postgres/data16 --auth-local=peer --auth-host=scram-sha-256
sudo systemctl enable --now postgresql16

# Make the app's database user (CREATEDB is needed because the tests make their own database)
sudo -iu postgres /opt/postgresql16/bin/psql -c "CREATE ROLE subnethub WITH LOGIN PASSWORD 'pick-a-password' CREATEDB;"
sudo -iu postgres /opt/postgresql16/bin/psql -c "CREATE DATABASE subnethub OWNER subnethub;"
```

### 2. The project

```bash
uv sync                                     # install Python packages
cp .env.example .env                        # then edit .env:
uv run python -m scripts.setup_db keys      #   paste JWT_SECRET and FERNET_KEY into .env,
                                            #   put your password in DATABASE_URL, set SERVER_IP
uv run python -m scripts.setup_db tables    # create the tables
uv run python -m scripts.setup_db admin     # create the first admin (asks for email and password)
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Then open `http://127.0.0.1:8000/docs`.

### Tests

```bash
uv run pytest
```

The tests use their own database, `subnethub_test`, so your real data is never touched.

### Useful PostgreSQL commands

```bash
sudo systemctl stop postgresql16     # /health now shows "database": false
sudo systemctl start postgresql16    # and true again
ss -tlnp | grep 5432                 # PostgreSQL listens on 127.0.0.1 only
```

### 3. The frontend

Needs Node.js and npm. Keep the backend running (step 2), then:

```bash
cd frontend
npm install
npm run dev          # open http://localhost:5173
```

`frontend/vite.config.js` forwards every `/api` request to `http://127.0.0.1:8000`, so the frontend uses relative URLs and needs no CORS. For the VMs, make the production build:

```bash
npm run build        # creates frontend/dist
```

---

## Phase 2: deployment on two VMs

XX = last two digits of the lower roll number (BSAI25**006**), so the lab network is `192.168.6.0/24`.

| VM | Hostname | Lab IP | Runs |
|---|---|---|---|
| VM1 | `bsai25006-web` | `192.168.6.10/24` | Nginx on port 80 + the built frontend |
| VM2 | `bsai25006-api` | `192.168.6.20/24` | backend (gunicorn) on `192.168.6.20:8000` + PostgreSQL 16 on `127.0.0.1:5432` |
| Laptop (host) | - | `192.168.6.1` | browser, `curl`, `scp` |

The browser only talks to VM1. Nginx serves the frontend and forwards every `/api/` request to VM2 (`api.lab.local:8000`).

### Both VMs

- Ubuntu Server 24.04 (it ships PostgreSQL 16), no desktop.
- Two adapters: **NAT** (internet, only for `apt install`) and **host-only** on `192.168.6.0/24` (host = `.1`, hypervisor DHCP off).
- Static IP on the host-only adapter, no gateway. Check the adapter name with `ip link` (often `enp0s8`), then `/etc/netplan/60-lab.yaml`:

```yaml
network:
  version: 2
  ethernets:
    enp0s8:
      dhcp4: false
      addresses: [192.168.6.20/24]   # 192.168.6.10/24 on VM1
```

```bash
sudo chmod 600 /etc/netplan/60-lab.yaml && sudo netplan apply
sudo hostnamectl set-hostname bsai25006-api     # bsai25006-web on VM1
```

### VM2: backend + database

```bash
sudo apt update && sudo apt install -y postgresql git curl
curl -LsSf https://astral.sh/uv/install.sh | sudo env UV_INSTALL_DIR=/usr/local/bin sh

# The app runs as its own user from /opt/subnethub
sudo useradd --system --home-dir /opt/subnethub --shell /usr/sbin/nologin subnethub
sudo mkdir /opt/subnethub && sudo chown subnethub:subnethub /opt/subnethub
sudo -u subnethub git clone https://github.com/qasim-sudo/SubnetHub.git /opt/subnethub
cd /opt/subnethub && sudo -u subnethub uv sync --no-dev

# Database user and database
sudo -u postgres psql -c "CREATE ROLE subnethub WITH LOGIN PASSWORD 'pick-a-password';"
sudo -u postgres psql -c "CREATE DATABASE subnethub OWNER subnethub;"
```

PostgreSQL must listen only on localhost and accept the app user only from `127.0.0.1` with a password:

- `/etc/postgresql/16/main/postgresql.conf`: `listen_addresses = 'localhost'` (the default)
- `/etc/postgresql/16/main/pg_hba.conf`: add above the other `host` lines:
  `host    subnethub    subnethub    127.0.0.1/32    scram-sha-256`
- `sudo systemctl reload postgresql`

Settings, tables, admin and the service:

```bash
sudo -u subnethub cp .env.example .env && sudo chmod 600 .env
sudo -u subnethub .venv/bin/python -m scripts.setup_db keys
sudo -u subnethub nano .env     # paste the keys, put the password in DATABASE_URL, SERVER_IP=192.168.6.20
sudo -u subnethub .venv/bin/python -m scripts.setup_db tables
sudo -u subnethub .venv/bin/python -m scripts.setup_db admin

sudo cp deploy/subnethub.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now subnethub
sudo ss -tulnp                  # backend on 192.168.6.20:8000, PostgreSQL on 127.0.0.1:5432
```

### VM1: Nginx + frontend

```bash
sudo apt update && sudo apt install -y nginx
echo "192.168.6.20  api.lab.local" | sudo tee -a /etc/hosts
sudo mkdir -p /var/www/app
```

From the laptop, copy the build and the Nginx config (`user` = your VM1 login):

```bash
cd frontend && npm run build
ssh user@192.168.6.10 mkdir -p /tmp/app
scp -r dist/* user@192.168.6.10:/tmp/app/
scp ../deploy/nginx-lab.conf user@192.168.6.10:/tmp/
```

Then on VM1:

```bash
sudo cp -r /tmp/app/* /var/www/app/
sudo cp /tmp/nginx-lab.conf /etc/nginx/sites-available/lab
sudo ln -s /etc/nginx/sites-available/lab /etc/nginx/sites-enabled/lab
sudo rm /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx
```

### Checks

```bash
curl http://192.168.6.10/api/v1/health      # VM2's hostname and "database": true
curl http://192.168.6.10/api/v1/whoami      # client_ip 192.168.6.10 (Nginx), x_real_ip 192.168.6.1 (laptop)
sudo journalctl -u subnethub -n 20          # on VM2: "(client 192.168.6.10, X-Real-IP 192.168.6.1)"
```

Open `http://192.168.6.10` on the laptop: log in, add a device, see it in the list. Reboot VM2 and check that the backend and PostgreSQL come back by themselves.

---

## Phase 3: security and Docker

Network: VM1 `bsai25006-web` 192.168.6.10, VM2 `bsai25006-api` 192.168.6.20,
Docker VM `bsai25006-docker` 192.168.6.30, laptop (admin IP) 192.168.6.1.
The files are in `deploy/` (VMs) and `docker/` (containers).

### HTTPS on VM1

```bash
sudo bash deploy/make_cert.sh bsai25006-web 192.168.6.10 /etc/nginx/certs   # on VM1
sudo cp deploy/nginx-lab.conf /etc/nginx/sites-available/lab
sudo nginx -t && sudo systemctl reload nginx
```

On VM2: set `COOKIE_SECURE=true` in `/opt/subnethub/.env`, copy the new `deploy/subnethub.service`
(it has `--forwarded-allow-ips=192.168.6.10`), then
`sudo systemctl daemon-reload && sudo systemctl restart subnethub`.

The config also has the login rate limit (5 per minute, burst 3, answer 429).
Test it with `bash deploy/test_rate_limit.sh https://192.168.6.10`.

### Firewall

From each VM's **console** (not SSH): `sudo bash deploy/ufw_web.sh` on VM1 and
`sudo bash deploy/ufw_api.sh` on VM2. Both add the SSH rule (admin IP only) before enabling.

### Docker VM

Install Docker Engine (not Docker Desktop) from Docker's apt repository, and do not enable UFW
there. Then, with the repo on the Docker VM:

```bash
cd frontend && npm run build && cd ..          # or copy frontend/dist from the laptop
bash deploy/make_cert.sh bsai25006-docker 192.168.6.30 docker/certs
cp docker/.env.example docker/.env             # fill in real values
cd docker
docker compose up -d --build
docker compose exec api python -m scripts.setup_db admin
curl -k https://localhost/api/v1/health
```

Only port 443 is published. If you rebuild only the api container and get a 502, run
`docker compose restart web` (Nginx looks up the name `api` when it starts).

Evidence steps: `docs/PHASE3_EVIDENCE.md`. Break and fix: `docs/BREAK_AND_FIX.md`.
Answers: `docs/PHASE3_ANSWERS.md`.

---

## Security notes

- Passwords are hashed with bcrypt.
- The JWT is signed (HS256), lasts 30 minutes, and is sent in an `httponly`, `samesite=strict` cookie. It is **signed, not encrypted**, so it holds no secrets.
- The device MAC address is encrypted at rest with Fernet and decrypted only by the API.
- Secrets live in `.env`, which is never committed.
- The database only listens on `127.0.0.1`.
- Phase 3: HTTPS only (port 80 redirects), the cookie gets the `Secure` flag, login is rate limited by Nginx,
  UFW allows only 443/80 on VM1 and 8000 from VM1 on VM2, SSH only from the admin IP.
- In Docker only port 443 is published; the backend and database are reachable only on `lab-net`.

---

## License

This project is licensed under the [MIT License](LICENSE).
