from __future__ import annotations

import secrets
import time
from urllib.parse import urlparse


class EventSubscriptions:

    _subscriptions: dict = {}
    _delivery_log: list = []

    def __init__(self):
        pass

    @classmethod
    def reset(cls):
        cls._subscriptions = {}
        cls._delivery_log = []

    def subscribe(self, headers: dict) -> dict:
        callback = headers.get("CALLBACK", "").strip("<>")
        nt = headers.get("NT", "")
        timeout_str = headers.get("TIMEOUT", "Second-1800")

        if not callback or nt != "upnp:event":
            return {"status": "fault", "code": 412}

        try:
            timeout_seconds = int(timeout_str.replace("Second-", ""))
        except ValueError:
            timeout_seconds = 1800

        sid = "uuid:" + secrets.token_hex(8)
        self._subscriptions[sid] = {
            "callback": callback,
            "service": headers.get("SID-SERVICE", "default"),
            "expires_at": time.time() + timeout_seconds,
        }
        return {"status": "ok", "sid": sid, "timeout": f"Second-{timeout_seconds}"}

    def deliver_notify(self, sid: str, event_payload: dict) -> dict:
        sub = self._subscriptions.get(sid)
        if sub is None:
            return {"status": "fault", "code": 412, "reason": "no subscription"}

        if time.time() > sub["expires_at"]:
            self._subscriptions.pop(sid, None)
            return {"status": "fault", "code": 412, "reason": "expired"}

        callback = sub["callback"]
        delivery = {
            "sid": sid,
            "callback": callback,
            "payload_keys": list(event_payload.keys()),
            "ts": time.time(),
        }
        self._delivery_log.append(delivery)
        return {"status": "ok", "delivered_to": callback}

    def subscriptions(self) -> dict:
        return dict(self._subscriptions)

    def delivery_log(self) -> list:
        return list(self._delivery_log)
