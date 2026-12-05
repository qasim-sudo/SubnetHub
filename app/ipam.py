"""Subnet math with Python's ipaddress module (IPAM = IP Address Management).

These functions do not touch the database. They raise ValueError with a clear
message when something is wrong, and the routes turn that into a 400.
"""

import ipaddress

SMALLEST_PREFIX = 16  # /16 is the biggest network we accept (65,534 hosts)
LARGEST_PREFIX = 30   # /30 is the smallest network we accept (2 hosts)


def parse_subnet_cidr(cidr_text):
    """Turn "10.10.1.0/24" into a network object, or raise ValueError."""
    cidr_text = cidr_text.strip()
    try:
        # strict=True: the address must be the network address (host bits all zero).
        network = ipaddress.ip_network(cidr_text, strict=True)
    except ValueError:
        # Try again without strict, to give a helpful hint like "did you mean 192.168.1.0/24?"
        try:
            fixed = ipaddress.ip_network(cidr_text, strict=False)
        except ValueError:
            raise ValueError(cidr_text + " is not a valid CIDR. Example: 10.10.1.0/24")
        raise ValueError(cidr_text + " has host bits set. Did you mean " + str(fixed) + "?")

    if network.version != 4:
        raise ValueError("Only IPv4 subnets are supported")
    if network.prefixlen < SMALLEST_PREFIX or network.prefixlen > LARGEST_PREFIX:
        raise ValueError("Prefix must be between /16 and /30")
    return network


def parse_ip(ip_text):
    """Turn "10.10.1.5" into an IPv4 address object, or raise ValueError."""
    try:
        address = ipaddress.ip_address(ip_text.strip())
    except ValueError:
        raise ValueError(ip_text + " is not a valid IP address")
    if address.version != 4:
        raise ValueError("Only IPv4 addresses are supported")
    return address


def check_host_in_network(network, ip_text):
    """Raise ValueError unless ip_text is a usable host address inside network."""
    address = parse_ip(ip_text)
    if address not in network:
        raise ValueError(ip_text + " is not inside " + str(network))
    if address == network.network_address:
        raise ValueError(ip_text + " is the network address, it cannot be used")
    if address == network.broadcast_address:
        raise ValueError(ip_text + " is the broadcast address, it cannot be used")
    return address


def find_overlap(network, existing_cidrs):
    """Return the first existing CIDR that overlaps the new network, or None."""
    for cidr in existing_cidrs:
        other = ipaddress.ip_network(cidr)
        if network.overlaps(other):
            return cidr
    return None


def subnet_details(cidr, gateway, allocated_count, reserved_count):
    """All the numbers an admin wants to see about one subnet."""
    network = ipaddress.ip_network(cidr)
    # Usable hosts = all addresses minus the network and broadcast addresses.
    total_usable = network.num_addresses - 2
    first_usable = network.network_address + 1
    last_usable = network.broadcast_address - 1
    # The gateway takes one usable address too.
    free = total_usable - 1 - allocated_count - reserved_count
    return {
        "network_address": str(network.network_address),
        "broadcast_address": str(network.broadcast_address),
        "netmask": str(network.netmask),
        "prefix_length": network.prefixlen,
        "first_usable": str(first_usable),
        "last_usable": str(last_usable),
        "total_usable": total_usable,
        "gateway": gateway,
        "allocated": allocated_count,
        "reserved": reserved_count,
        "free": free,
    }


def find_next_free_ip(cidr, gateway, used_ips):
    """Return the first usable IP in the subnet that is not taken, or None if full."""
    network = ipaddress.ip_network(cidr)
    # hosts() already skips the network and broadcast addresses.
    for host in network.hosts():
        ip_text = str(host)
        # Skip the gateway, it is never given to a device.
        if ip_text == gateway:
            continue
        if ip_text in used_ips:
            continue
        return ip_text
    return None
