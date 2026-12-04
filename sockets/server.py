"""TCP socket server on port 9000 that shows who is connecting.

It prints each client's IP:port and replies LOCAL (same PC) or REMOTE (another PC).
Run:  python sockets/server.py --host 127.0.0.1     or     python sockets/server.py --host 0.0.0.0
"""

import argparse
import os
import socket

DEFAULT_PORT = 9000


def read_arguments():
    """Read the command-line options."""
    parser = argparse.ArgumentParser(description="SubnetHub socket server (who is connecting?)")
    parser.add_argument("--host", default="127.0.0.1",
                        help="address to bind: 127.0.0.1 (this PC only) or 0.0.0.0 (all interfaces)")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="TCP port (default 9000)")
    parser.add_argument("--server-ip", default=os.environ.get("SERVER_IP", ""),
                        help="this laptop's LAN IP (default: the SERVER_IP environment variable)")
    return parser.parse_args()


def get_label(client_ip, server_ip, connection_ip):
    """Return LOCAL if the client is on this PC, otherwise REMOTE."""
    # 127.0.0.1 is the loopback address: the traffic never left this PC.
    if client_ip == "127.0.0.1":
        return "LOCAL"
    # The client used our own LAN IP as its source address, so it is this PC.
    if server_ip != "" and client_ip == server_ip:
        return "LOCAL"
    # If no server IP was given, compare with the address the client connected to.
    if server_ip == "" and client_ip == connection_ip:
        return "LOCAL"
    return "REMOTE"


def handle_client(connection, client_ip, client_port, server_ip):
    """Read messages from one client and answer each one until it disconnects."""
    connection_ip = connection.getsockname()[0]
    label = get_label(client_ip, server_ip, connection_ip)
    # Do not wait forever for a client that connects and says nothing.
    connection.settimeout(60)

    while True:
        data = connection.recv(1024)
        if not data:
            # recv() returns empty bytes when the client closes the connection.
            print("Client " + client_ip + ":" + str(client_port) + " disconnected")
            return
        message = data.decode("utf-8", errors="replace").strip()
        print("  message from client: " + message)

        reply = label + " (server sees you as " + client_ip + ":" + str(client_port) + ")"
        connection.sendall(reply.encode("utf-8"))
        print("  replied: " + label)


def create_listening_socket(host, port):
    """socket() -> bind() -> listen(). This socket only waits for new connections."""
    listening_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    # Allow restarting the server right away on the same port.
    listening_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    listening_socket.bind((host, port))
    listening_socket.listen(5)
    return listening_socket


def main():
    args = read_arguments()
    listening_socket = create_listening_socket(args.host, args.port)
    print("Server listening on " + args.host + ":" + str(args.port))
    if args.server_ip != "":
        print("Server LAN IP is " + args.server_ip)
    print("Press Ctrl+C to stop.")

    try:
        while True:
            # accept() waits for a client, then returns a NEW connected socket.
            connection, address = listening_socket.accept()
            client_ip = address[0]
            client_port = address[1]
            print("Connected: client " + client_ip + ":" + str(client_port))
            try:
                handle_client(connection, client_ip, client_port, args.server_ip)
            except socket.timeout:
                print("Client " + client_ip + " was silent too long, closing")
            except OSError as error:
                # For example the client was killed in the middle of the talk.
                print("Connection problem with " + client_ip + ": " + str(error))
            finally:
                connection.close()
    except KeyboardInterrupt:
        print("\nServer stopped.")
    finally:
        listening_socket.close()


if __name__ == "__main__":
    main()
