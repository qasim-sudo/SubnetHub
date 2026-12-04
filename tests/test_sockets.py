"""Socket tests 1 and 3 on one laptop: start server.py, run client.py, check the reply.

Tests 2 and 4 need another machine; see scripts/remote_client_docker.sh and docs/SOCKET_TESTS.md.
"""

import socket
import subprocess
import sys
import time

import pytest

SERVER_SCRIPT = "sockets/server.py"
CLIENT_SCRIPT = "sockets/client.py"


def find_free_port():
    """Ask the OS for a free TCP port so tests never clash with a running server."""
    temp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    temp_socket.bind(("127.0.0.1", 0))
    port = temp_socket.getsockname()[1]
    temp_socket.close()
    return port


def find_lan_ip():
    """Return this laptop's LAN IP, or None if there is no network."""
    # connect() on UDP sends nothing; it only makes the OS choose the outgoing address.
    udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        udp_socket.connect(("8.8.8.8", 80))
        lan_ip = udp_socket.getsockname()[0]
    except OSError:
        lan_ip = None
    finally:
        udp_socket.close()
    return lan_ip


def wait_for_port(host, port):
    """Wait up to 5 seconds until something listens on host:port."""
    for attempt in range(50):
        try:
            test_socket = socket.create_connection((host, port), timeout=0.2)
            test_socket.close()
            return
        except OSError:
            time.sleep(0.1)
    raise RuntimeError("server did not start")


def start_server(bind_host, port, server_ip):
    command = [sys.executable, "-u", SERVER_SCRIPT, "--host", bind_host,
               "--port", str(port), "--server-ip", server_ip]
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return process


def stop_server(process):
    """Stop the server and return everything it printed."""
    process.terminate()
    output = process.communicate(timeout=5)[0]
    return output


def run_client(host, port):
    command = [sys.executable, CLIENT_SCRIPT, host, "--port", str(port)]
    result = subprocess.run(command, capture_output=True, text=True, timeout=10)
    return result


def test_1_bind_loopback_connect_loopback_is_local():
    port = find_free_port()
    server = start_server("127.0.0.1", port, "192.0.2.1")
    try:
        wait_for_port("127.0.0.1", port)
        result = run_client("127.0.0.1", port)
    finally:
        server_output = stop_server(server)

    assert result.returncode == 0
    assert "LOCAL" in result.stdout
    assert "Connected: client 127.0.0.1:" in server_output


def test_3_bind_all_connect_lan_ip_is_local():
    lan_ip = find_lan_ip()
    if lan_ip is None:
        pytest.skip("no LAN connection on this machine")
    port = find_free_port()
    server = start_server("0.0.0.0", port, lan_ip)
    try:
        wait_for_port(lan_ip, port)
        result = run_client(lan_ip, port)
    finally:
        server_output = stop_server(server)

    assert result.returncode == 0
    assert "LOCAL" in result.stdout
    # The server sees our own LAN IP, not 127.0.0.1.
    assert "Connected: client " + lan_ip + ":" in server_output


def test_same_machine_with_other_ip_is_remote():
    # Simulates a partner PC: the server thinks its own IP is something else,
    # so a client from the LAN IP is treated as another machine.
    lan_ip = find_lan_ip()
    if lan_ip is None:
        pytest.skip("no LAN connection on this machine")
    port = find_free_port()
    server = start_server("0.0.0.0", port, "192.0.2.1")
    try:
        wait_for_port(lan_ip, port)
        result = run_client(lan_ip, port)
    finally:
        stop_server(server)
    assert "REMOTE" in result.stdout


def test_connection_refused_gives_clear_message():
    port = find_free_port()
    result = run_client("127.0.0.1", port)
    assert result.returncode == 1
    assert "Connection refused" in result.stdout
    assert "Traceback" not in result.stderr


def test_server_survives_client_that_disconnects():
    port = find_free_port()
    server = start_server("127.0.0.1", port, "192.0.2.1")
    try:
        wait_for_port("127.0.0.1", port)
        # A rude client: connects and closes without sending anything.
        rude_client = socket.create_connection(("127.0.0.1", port))
        rude_client.close()
        # The server must still answer the next client.
        result = run_client("127.0.0.1", port)
    finally:
        server_output = stop_server(server)
    assert "LOCAL" in result.stdout
    assert "Traceback" not in server_output
