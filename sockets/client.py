"""TCP socket client: connects to the SubnetHub socket server and prints its reply.

Run:  python sockets/client.py 127.0.0.1
      python sockets/client.py 192.168.1.10 --message "hi from Ali" --wait 20
"""

import argparse
import socket
import sys
import time

DEFAULT_PORT = 9000


def read_arguments():
    """Read the command-line options."""
    parser = argparse.ArgumentParser(description="SubnetHub socket client")
    parser.add_argument("host", help="server IP to connect to, for example 127.0.0.1")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="TCP port (default 9000)")
    parser.add_argument("--message", default="hello from client", help="text to send")
    parser.add_argument("--wait", type=int, default=0,
                        help="seconds to stay connected after the reply (to run ss -tnp)")
    return parser.parse_args()


def connect_or_exit(host, port):
    """Connect to the server. On failure print a clear message (no traceback) and exit."""
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client_socket.settimeout(5)
    address_text = host + ":" + str(port)
    try:
        client_socket.connect((host, port))
    except ConnectionRefusedError:
        print("Connection refused: nothing is listening on " + address_text)
        print("(Is the server running? Is it bound to 127.0.0.1 instead of 0.0.0.0?)")
        sys.exit(1)
    except socket.timeout:
        print("Timed out connecting to " + address_text + " (firewall?)")
        sys.exit(1)
    except OSError as error:
        print("Could not connect to " + address_text + ": " + str(error))
        sys.exit(1)
    return client_socket


def main():
    args = read_arguments()
    client_socket = connect_or_exit(args.host, args.port)

    # getsockname() is our own end of the connection: our IP and the port the OS picked.
    my_address = client_socket.getsockname()
    print("Connected to " + args.host + ":" + str(args.port)
          + " from " + my_address[0] + ":" + str(my_address[1]))

    try:
        client_socket.sendall(args.message.encode("utf-8"))
        reply = client_socket.recv(1024).decode("utf-8", errors="replace")
        print("Server replied: " + reply)
        if args.wait > 0:
            print("Staying connected for " + str(args.wait) + " seconds...")
            time.sleep(args.wait)
    except OSError as error:
        print("Connection problem: " + str(error))
        sys.exit(1)
    finally:
        client_socket.close()


if __name__ == "__main__":
    main()
