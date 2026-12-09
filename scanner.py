#!/usr/bin/env python3
"""Tunnelify Panel — clean-IP scanner (stdlib only).

Measures TCP connect time to a built-in list of Cloudflare IPv4 addresses
on port 443 and returns the fastest ones. A fast TCP handshake is a good
proxy for a "clean" (uncongested, unthrottled) IP for the user's network.

Pure stdlib: socket + concurrent.futures. No external services, no DNS
lookups — the list is literal IPs, so the scan works even when DNS is
unreliable.
"""

import concurrent.futures
import socket
import time

# Cloudflare edge ranges (a spread of well-known anycast blocks).
# These are public anycast IPs, not anyone's private infrastructure.
CLOUDFLARE_IPS = [
    "104.16.0.1", "104.16.1.1", "104.16.2.1", "104.16.3.1",
    "104.17.0.1", "104.17.1.1", "104.17.2.1", "104.17.3.1",
    "104.18.0.1", "104.18.1.1", "104.18.2.1", "104.18.3.1",
    "104.19.0.1", "104.19.1.1", "104.19.2.1", "104.19.3.1",
    "104.20.0.1", "104.20.1.1", "104.20.2.1", "104.20.3.1",
    "104.21.0.1", "104.21.1.1", "104.21.2.1", "104.21.3.1",
    "104.22.0.1", "104.22.1.1", "104.22.2.1", "104.22.3.1",
    "104.24.0.1", "104.24.1.1", "104.24.2.1", "104.24.3.1",
    "104.25.0.1", "104.25.1.1", "104.25.2.1", "104.25.3.1",
    "104.26.0.1", "104.26.1.1", "104.26.2.1", "104.26.3.1",
    "104.27.0.1", "104.27.1.1", "104.27.2.1", "104.27.3.1",
    "104.28.0.1", "104.28.1.1", "104.28.2.1", "104.28.3.1",
    "172.67.0.1", "172.67.1.1", "172.67.2.1", "172.67.3.1",
    "172.64.0.1", "172.64.1.1", "172.64.2.1", "172.64.3.1",
    "188.114.96.1", "188.114.97.1", "188.114.98.1", "188.114.99.1",
    "162.159.0.1", "162.159.1.1", "162.159.2.1", "162.159.3.1",
    "173.245.48.1", "173.245.49.1", "173.245.50.1", "173.245.51.1",
    "103.21.244.1", "103.22.200.1", "103.31.4.1", "141.101.64.1",
    "108.162.192.1", "190.93.240.1", "197.234.240.1", "198.41.128.1",
    "199.27.128.1", "131.0.72.1",
]


def measure(ip, port=443, timeout=3.0):
    """TCP connect time in ms, or None if unreachable/timeout."""
    start = time.monotonic()
    try:
        with socket.create_connection((ip, port), timeout=timeout):
            pass
    except OSError:
        return None
    return round((time.monotonic() - start) * 1000, 1)


def scan(ips=None, port=443, timeout=3.0, workers=32, limit=10):
    """Scan IPs in parallel; return the fastest `limit` as
    [{"ip": ..., "ms": ...}, ...] sorted by ms ascending."""
    ips = list(ips) if ips else list(CLOUDFLARE_IPS)
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        future_to_ip = {ex.submit(measure, ip, port, timeout): ip
                        for ip in ips}
        for fut in concurrent.futures.as_completed(future_to_ip):
            ms = fut.result()
            if ms is not None:
                results.append({"ip": future_to_ip[fut], "ms": ms})
    results.sort(key=lambda r: r["ms"])
    return results[:limit]


def main():
    import json
    print("Scanning Cloudflare IPs (TCP :443, 3s timeout)…")
    results = scan()
    print(json.dumps(results, indent=2))
    if results:
        print(f"\nFastest: {results[0]['ip']} ({results[0]['ms']} ms)")


if __name__ == "__main__":
    main()
