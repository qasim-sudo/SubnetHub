# Socket tests 1 to 4

`sockets/server.py` is a TCP server on port 9000. It prints each client's `IP:port` and replies `LOCAL` or `REMOTE`. `sockets/client.py` connects, sends one message, prints the reply and closes.

- **LOCAL**: the client IP is `127.0.0.1` or the server's own LAN IP (`--server-ip`, or `SERVER_IP` from the environment).
- **REMOTE**: any other IP.

## Commands (bash, from the repo root)

First find the server laptop's LAN IP:

```bash
ip -4 addr show | grep inet        # for example 192.168.1.10 on wlan0 / wlp...
LAN_IP=192.168.1.10                # use your own value
```

| Test | On the server laptop | On the client side |
|---|---|---|
| 1 | `uv run python sockets/server.py --host 127.0.0.1 --server-ip $LAN_IP` | same laptop: `uv run python sockets/client.py 127.0.0.1` |
| 2 | `uv run python sockets/server.py --host 127.0.0.1 --server-ip $LAN_IP` | **partner's laptop**: `python sockets/client.py <LAN_IP>` |
| 3 | `uv run python sockets/server.py --host 0.0.0.0 --server-ip $LAN_IP` | same laptop: `uv run python sockets/client.py $LAN_IP` |
| 4 | `uv run python sockets/server.py --host 0.0.0.0 --server-ip $LAN_IP` | **partner's laptop**: `python sockets/client.py <LAN_IP>` |

Stop the server with `Ctrl+C` between tests. The partner only needs Python 3 and the `sockets/client.py` file (no uv, no packages). On Windows use `python` or `py`.

To screenshot the connection with `ss`, make the client stay connected for a while:

```bash
uv run python sockets/client.py $LAN_IP --wait 20
# in a second terminal on the server laptop, while it waits:
ss -tnp | grep 9000
ss -tnlp | grep 9000      # the listening socket
```

If test 4 times out instead of connecting, the server laptop's firewall is blocking port 9000. On Arch with no firewall installed nothing is blocked. If `ufw` or `firewalld` is active, allow 9000 for the test (`sudo ufw allow 9000/tcp`). On Windows, allow Python in Windows Defender Firewall.

## Results measured on the server laptop (tests 1 and 3)

Tests 1 and 3 run on one laptop. Tests 2 and 4 need the partner's laptop on the same Wi-Fi or hotspot, so fill them in the table below on evidence day.

Server laptop LAN IP during this run: `172.16.22.141`.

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

### Automated tests

`tests/test_sockets.py` starts `server.py` in a subprocess and checks test 1, test 3, a REMOTE answer, a clear "Connection refused" message (no traceback), and that the server keeps serving after a client disconnects without sending anything. Run with `uv run pytest tests/test_sockets.py`.

## Results table (official run)

Server: Qasim's laptop, LAN IP `172.21.85.216`. Partner: an Android phone (Termux), IP `172.21.85.73`.
The laptop was connected to the phone's Wi-Fi hotspot. Ports 9000 and 8000 were opened in the laptop's firewall (firewalld) for the test.

| Test | Server binds to | Client connects to | Client runs on | Expected | Client IP the server saw | Reply / result |
|---|---|---|---|---|---|---|
| 1 | 127.0.0.1 | 127.0.0.1 | Qasim's laptop | Connected, LOCAL, 127.0.0.1 | 127.0.0.1 | Connected, LOCAL |
| 2 | 127.0.0.1 | 172.21.85.216 | Phone | Connection refused | (none) | Connection refused |
| 3 | 0.0.0.0 | 172.21.85.216 | Qasim's laptop | Connected, LOCAL, own LAN IP | 172.21.85.216 | Connected, LOCAL |
| 4 | 0.0.0.0 | 172.21.85.216 | Phone | Connected, REMOTE, partner's IP | 172.21.85.73 | Connected, REMOTE |
