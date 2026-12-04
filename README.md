# SubnetHub

**University Subnet Management and Network Access Control System**

SubnetHub is a web backend that helps a university manage the IP addresses of its computer labs and control which lab computers can reach certain resources.

Course project for the Data Communication and Computer Networks Lab, ITU Lahore.
Team: **Ali** and **Qasim**.

> **Status: Phase 1 (Backend, Database & Sockets).** There is no frontend yet. Everything is tested with `curl`, the FastAPI `/docs` page and `pytest`. The Vue 3 frontend and VM deployment come in Phase 2. Nginx, HTTPS, UFW and Docker for the whole stack come in Phase 3.

---

## The idea

Every computer on a network needs an IP address. A university has many labs, and each lab has many computers. When these addresses are tracked by hand or in spreadsheets, things go wrong. Two computers end up with the same IP, new lab networks clash with old ones, and nobody knows which address belongs to whom.

SubnetHub puts all of this in one place. It also lets admins say things like *"only Lab 3 computers can open the lab server"* and keeps a record of every attempt.

---

## What it does

### 1. IP address management (IPAM)

- Admins create **labs** and give each lab an IPv4 **subnet** (for example `192.168.30.0/24`).
- SubnetHub works out the subnet details with Python's `ipaddress` module: network address, broadcast address, subnet mask, usable host range and how many addresses are free.
- It blocks mistakes: overlapping subnets, a gateway outside its subnet, or one IP given to two devices.
- Students register their devices. The device **MAC address is encrypted in the database** (Fernet).
- Students **request an IP** for a device in a lab. When an admin approves, SubnetHub **picks the next free IP**, skipping the network, broadcast, gateway and reserved addresses.
- IPs can be **released and reused**. Every allocation and release is kept in the **allocation history**.

### 2. Network access control (application level)

- Admins add **network resources** (for example "Lab 3 file server" or "Exam page").
- For each resource they add **access policies**: an allowed IP or CIDR range, an on/off switch, and an optional time window (for example 09:00 to 12:00).
- When someone opens a protected resource, SubnetHub reads the **client IP of the TCP connection**:
  - IP matches an enabled policy (and the time window) → **200 OK**
  - anything else → **403 Forbidden** (default deny)
- **Every decision is saved in the access log** with the IP, resource, result and reason.

> SubnetHub controls access only to resources served through this app. It is not a firewall and does not change routers, switches or lab computers. DHCP, VLANs, IPv6 and packet sniffing are out of scope.

### 3. Socket programs: who is connecting?

`sockets/server.py` is a TCP server on port 9000. It prints the client's `IP:port` and replies `LOCAL` or `REMOTE`. `sockets/client.py` connects to it. They are used for the four socket tests in the Phase 1 brief.

---

## Who uses it

| Role | What they can do |
|---|---|
| **user** (student / lab staff) | Register, log in, register devices, request IPs, see their own requests and IPs, release their own IP |
| **admin** | Manage labs and subnets, reserve addresses, approve or reject requests, release IPs, manage resources and policies, read allocation history and access logs |

---

## Tech stack

| Layer | Choice |
|---|---|
| Backend | FastAPI (Python 3.12), run with uvicorn on port 8000 |
| Database | PostgreSQL 16 on `127.0.0.1:5432` only, SQLAlchemy ORM + psycopg2-binary |
| Security | PyJWT (HS256) in an httponly cookie, bcrypt, cryptography (Fernet), python-dotenv |
| Sockets | Python `socket` module, TCP port 9000 |
| Tooling | uv, pytest, Docker (only to run PostgreSQL locally) |
| Frontend (Phase 2) | Vue 3 + Vite |

---

## Ports

| Port | Service | Bound to |
|---|---|---|
| 8000 | FastAPI backend | `0.0.0.0` (reachable from the LAN) |
| 9000 | Socket server | `127.0.0.1` or `0.0.0.0` (depends on the test) |
| 5432 | PostgreSQL | `127.0.0.1` only (refused from other PCs) |

---

## Quick start

The exact commands are filled in once the code is written. See `docs/` for the full guide.

```fish
# 1. Start PostgreSQL 16 (bound to 127.0.0.1 only)
docker compose up -d db

# 2. Install Python packages
uv sync

# 3. Create your .env from the example and fill in the secrets
cp .env.example .env

# 4. Create the tables and the first admin
uv run python -m scripts.init_db
uv run python -m scripts.create_admin

# 5. Run the backend
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Then open `http://127.0.0.1:8000/docs`.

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
