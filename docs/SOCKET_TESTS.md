# Socket tests 1 to 4

`sockets/server.py` is a TCP server on port 9000. It prints each client's `IP:port` and replies `LOCAL` or `REMOTE`. `sockets/client.py` connects, sends one message, prints the reply and closes.

- **LOCAL**: the client IP is `127.0.0.1` or the server's own LAN IP (`--server-ip`, or `SERVER_IP` from the environment).
- **REMOTE**: any other IP.

## Commands (fish shell, from the repo root)

First find the server laptop's LAN IP:

```fish
ip -4 addr show | grep inet        # for example 192.168.1.10 on wlan0 / wlp...
set LAN_IP 192.168.1.10            # use your own value
```

| Test | On the server laptop | On the client side |
|---|---|---|
| 1 | `uv run python sockets/server.py --host 127.0.0.1 --server-ip $LAN_IP` | same laptop: `uv run python sockets/client.py 127.0.0.1` |
| 2 | `uv run python sockets/server.py --host 127.0.0.1 --server-ip $LAN_IP` | **partner's laptop**: `python sockets/client.py <LAN_IP>` |
| 3 | `uv run python sockets/server.py --host 0.0.0.0 --server-ip $LAN_IP` | same laptop: `uv run python sockets/client.py $LAN_IP` |
| 4 | `uv run python sockets/server.py --host 0.0.0.0 --server-ip $LAN_IP` | **partner's laptop**: `python sockets/client.py <LAN_IP>` |

Stop the server with `Ctrl+C` between tests. The partner only needs Python 3 and the `sockets/client.py` file (no uv, no packages). On Windows use `python` or `py`.

To screenshot the connection with `ss`, make the client stay connected for a while:

```fish
uv run python sockets/client.py $LAN_IP --wait 20
# in a second terminal on the server laptop, while it waits:
ss -tnp | grep 9000
ss -tnlp | grep 9000      # the listening socket
```

If test 4 times out instead of connecting, the server laptop's firewall is blocking port 9000. On Arch with no firewall installed nothing is blocked. If `ufw` or `firewalld` is active, allow 9000 for the test (`sudo ufw allow 9000/tcp`). On Windows, allow Python in Windows Defender Firewall.

## Results we measured on the development laptop (simulation)

We have only one laptop while building, so tests 2 and 4 were simulated with a **Docker container** as the "partner PC": `scripts/remote_client_docker.sh socket <LAN_IP>` runs `client.py` inside `python:3.12-slim`. The container has its own IP on Docker's bridge network (`172.17.0.2`), so to the server it really is a different machine.

> **The official evidence for tests 2 and 4 must still be taken from Ali's laptop, connected to Qasim's laptop over the same Wi-Fi or hotspot.** The container is only a way to check the code works before evidence day.

Server laptop LAN IP during the run: `172.16.22.141`.

### Test 1: bind 127.0.0.1, connect to 127.0.0.1, same PC

```text
$ uv run python sockets/client.py 127.0.0.1 --message "test 1"
Connected to 127.0.0.1:9000 from 127.0.0.1:34194
Server replied: LOCAL (server sees you as 127.0.0.1:34194)
```
```text
Server listening on 127.0.0.1:9000
Server LAN IP is 172.16.22.141
Press Ctrl+C to stop.
Connected: client 127.0.0.1:34194
  message from client: test 1
  replied: LOCAL
Client 127.0.0.1:34194 disconnected
```

### Test 2: bind 127.0.0.1, connect to the LAN IP from the "partner" (container)

```text
$ bash scripts/remote_client_docker.sh socket 172.16.22.141 --message "test 2"
Container IP: 172.17.0.2
Connection refused: nothing is listening on 172.16.22.141:9000
(Is the server running? Is it bound to 127.0.0.1 instead of 0.0.0.0?)
```
The server printed nothing: the connection never reached the program. `ss -tnlp` shows why: the server listens on the loopback address only.
```text
LISTEN 0      5          127.0.0.1:9000       0.0.0.0:*    users:(("python",pid=4582,fd=3))
```

### Test 3: bind 0.0.0.0, connect to the LAN IP, same PC

```text
$ uv run python sockets/client.py 172.16.22.141 --message "test 3"
Connected to 172.16.22.141:9000 from 172.16.22.141:38086
Server replied: LOCAL (server sees you as 172.16.22.141:38086)
```
```text
Server listening on 0.0.0.0:9000
Server LAN IP is 172.16.22.141
Press Ctrl+C to stop.
Connected: client 172.16.22.141:38086
  message from client: test 3
  replied: LOCAL
Client 172.16.22.141:38086 disconnected
```

### Test 4: bind 0.0.0.0, connect to the LAN IP from the "partner" (container)

```text
$ bash scripts/remote_client_docker.sh socket 172.16.22.141 --message "test 4" --wait 4
Container IP: 172.17.0.2
Connected to 172.16.22.141:9000 from 172.17.0.2:44890
Server replied: REMOTE (server sees you as 172.17.0.2:44890)
Staying connected for 4 seconds...
```
```text
Connected: client 172.17.0.2:44890
  message from client: test 4
  replied: REMOTE
Client 172.17.0.2:44890 disconnected
```
`ss -tnp` on the server laptop while the client was connected (one connected socket, all four values visible):
```text
ESTAB      0      0      172.16.22.141:9000     172.17.0.2:44890 users:(("python",pid=4709,fd=4))
```

### Automated tests

`tests/test_sockets.py` starts `server.py` in a subprocess and checks test 1, test 3, a REMOTE answer, a clear "Connection refused" message (no traceback), and that the server keeps serving after a client disconnects without sending anything. Run with `uv run pytest tests/test_sockets.py`.

## Table to fill in (official run with two laptops)

| Test | Server binds to | Client connects to | Client runs on | Expected | Client IP the server saw | Reply / result | Screenshot |
|---|---|---|---|---|---|---|---|
| 1 | 127.0.0.1 | 127.0.0.1 | Qasim's laptop | Connected, LOCAL, 127.0.0.1 | | | |
| 2 | 127.0.0.1 | Qasim's LAN IP | Ali's laptop | Connection refused | (none) | | |
| 3 | 0.0.0.0 | Qasim's LAN IP | Qasim's laptop | Connected, LOCAL, own LAN IP | | | |
| 4 | 0.0.0.0 | Qasim's LAN IP | Ali's laptop | Connected, REMOTE, Ali's IP | | | |

Simulated results (one laptop, Docker as partner):

| Test | Client IP the server saw | Reply / result | Matches expected? |
|---|---|---|---|
| 1 | 127.0.0.1 | LOCAL | yes |
| 2 | (none) | Connection refused | yes |
| 3 | 172.16.22.141 (own LAN IP) | LOCAL | yes |
| 4 | 172.17.0.2 (container) | REMOTE | yes |
