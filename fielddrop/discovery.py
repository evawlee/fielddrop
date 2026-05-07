from __future__ import annotations

import ipaddress
import time
from urllib.parse import urlparse


_LAN_SUBNETS = ["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"]


def _is_lan_url(url: str) -> bool:
    try:
        host = urlparse(url).hostname or ""
        ip = ipaddress.ip_address(host)
        for net in _LAN_SUBNETS:
            if ip in ipaddress.ip_network(net):
                return True
        return False
    except Exception:
        return False


class DiscoveryRegistry:

    _services: dict = {}
    _seen_at: dict = {}

    def __init__(self):
        pass

    @classmethod
    def reset(cls):
        cls._services = {}
        cls._seen_at = {}

    def process_msearch_response(self, headers: dict, source_ip: str) -> bool:
        location = headers.get("LOCATION", "")
        usn = headers.get("USN", "")
        nt = headers.get("ST", "")

        if not location or not usn:
            return False

        if not _is_lan_url(location):
            return False

        self._services[usn] = {
            "location": location,
            "service_type": nt,
            "source_ip": source_ip,
            "via": "m-search-response",
        }
        self._seen_at[usn] = time.time()
        return True

    def process_notify_advertisement(self, headers: dict, source_ip: str) -> bool:
        location = headers.get("LOCATION", "")
        usn = headers.get("USN", "")
        nt = headers.get("NT", "")
        nts = headers.get("NTS", "")

        if not location or not usn:
            return False

        if nts == "ssdp:byebye":
            self._services.pop(usn, None)
            self._seen_at.pop(usn, None)
            return True

        self._services[usn] = {
            "location": location,
            "service_type": nt,
            "source_ip": source_ip,
            "via": "notify-advertisement",
        }
        self._seen_at[usn] = time.time()
        return True

    def services(self) -> dict:
        return dict(self._services)

    def lookup(self, usn: str) -> dict | None:
        return self._services.get(usn)

    def size(self) -> int:
        return len(self._services)
