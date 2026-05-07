from __future__ import annotations

import time


class CrossVendorBridge:

    _uplink_queue: list = []
    _allowed_pairs: list = []

    def __init__(self):
        pass

    @classmethod
    def reset(cls):
        cls._uplink_queue = []
        cls._allowed_pairs = []

    def queue_uplink(self, vendor: str, payload: dict) -> dict:
        entry = {
            "vendor": vendor,
            "payload": payload,
            "queued_at": time.time(),
        }
        self._uplink_queue.append(entry)
        return {"status": "queued", "depth": len(self._uplink_queue)}

    def allow_pair(self, vendor_a: str, vendor_b: str) -> None:
        self._allowed_pairs.append((vendor_a, vendor_b))

    def is_pair_allowed(self, vendor_a: str, vendor_b: str) -> bool:
        if vendor_a == vendor_b:
            return True
        for a, b in self._allowed_pairs:
            if (a == vendor_a and b == vendor_b) or (a == vendor_b and b == vendor_a):
                return True
        return False

    def uplink_depth(self) -> int:
        return len(self._uplink_queue)
