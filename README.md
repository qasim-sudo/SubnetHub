# SubnetHub

**University Subnet Management System**

SubnetHub is a web backend that helps a university manage the IP addresses of its computer labs.

Course project for the Data Communication and Computer Networks Lab, ITU Lahore.
Team: **Ali** and **Qasim**.

> **Status: Phase 1 (Backend, Database & Sockets).** There is no frontend yet. Everything is tested with `curl`, the FastAPI `/docs` page and `pytest`. The Vue 3 frontend and VM deployment come in Phase 2. Nginx, HTTPS, UFW and containers come in Phase 3.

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

## Tech stack

| Layer | Choice |
|---|---|
| Backend | FastAPI (Python 3.12), run with uvicorn on port 8000 |
| Database | PostgreSQL 16 on `127.0.0.1:5432` only, SQLAlchemy ORM + psycopg2-binary |
| Security | PyJWT (HS256) in an httponly cookie, bcrypt, cryptography (Fernet), python-dotenv |
| Sockets | Python `socket` module, TCP port 9000 |
| Tooling | uv, pytest |
| Frontend (Phase 2) | Vue 3 + Vite |

## Ports

| Port | Service | Bound to |
|---|---|---|
| 8000 | FastAPI backend | `0.0.0.0` (reachable from the LAN) |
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

---

## Security notes

- Passwords are hashed with bcrypt.
- The JWT is signed (HS256), lasts 30 minutes, and is sent in an `httponly`, `samesite=strict` cookie. It is **signed, not encrypted**, so it holds no secrets.
- The device MAC address is encrypted at rest with Fernet and decrypted only by the API.
- Secrets live in `.env`, which is never committed.
- The database only listens on `127.0.0.1`.

---

## License

This project is licensed under the [MIT License](LICENSE).
