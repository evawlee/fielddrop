from __future__ import annotations

import time


_VENDOR_REGISTRY: dict = {
    "warehouse-pump-001": "warehouse",
    "warehouse-pump-002": "warehouse",
    "fridge-zone-a": "refrigeration",
    "fridge-zone-b": "refrigeration",
    "irrigation-node-1": "agriculture",
    "irrigation-node-2": "agriculture",
}


def _device_vendor(device_id: str) -> str:
    return _VENDOR_REGISTRY.get(device_id, "unknown")


class ControlPlane:

    _action_log: list = []
    _port_mappings: dict = {}

    def __init__(self):
        pass

    @classmethod
    def reset(cls):
        cls._action_log = []
        cls._port_mappings = {}

    def add_port_mapping(self, soap_args: dict) -> dict:
        external_port = soap_args.get("NewExternalPort")
        internal_client = soap_args.get("NewInternalClient")
        internal_port = soap_args.get("NewInternalPort")
        protocol = soap_args.get("NewProtocol", "TCP")

        if not external_port or not internal_client or not internal_port:
            return {"status": "fault", "code": 402, "reason": "Invalid Args"}

        key = f"{protocol}:{external_port}"
        self._port_mappings[key] = {
            "internal_client": internal_client,
            "internal_port": internal_port,
            "added_at": time.time(),
        }
        self._action_log.append({"action": "AddPortMapping", "key": key, "ts": time.time()})
        return {"status": "ok", "key": key}

    def set_config_bundle(self, requester_device_id: str, target_device_id: str, bundle: dict) -> dict:
        requester_vendor = _device_vendor(requester_device_id)
        target_vendor = _device_vendor(target_device_id)

        if requester_vendor != target_vendor:
            return {"status": "denied", "reason": "cross-vendor"}

        self._action_log.append({
            "action": "SetConfigBundle",
            "requester": requester_device_id,
            "target": target_device_id,
            "ts": time.time(),
        })
        return {"status": "ok", "applied_to": target_device_id}

    def set_schedule(self, requester_device_id: str, target_device_id: str, schedule: dict) -> dict:
        self._action_log.append({
            "action": "SetSchedule",
            "requester": requester_device_id,
            "target": target_device_id,
            "ts": time.time(),
        })
        return {"status": "ok", "applied_to": target_device_id}

    def reboot_device(self, requester_device_id: str, target_device_id: str) -> dict:
        requester_vendor = _device_vendor(requester_device_id)
        target_vendor = _device_vendor(target_device_id)

        if requester_vendor != target_vendor:
            return {"status": "denied", "reason": "cross-vendor"}

        self._action_log.append({
            "action": "RebootDevice",
            "requester": requester_device_id,
            "target": target_device_id,
            "ts": time.time(),
        })
        return {"status": "ok", "rebooted": target_device_id}

    def action_log(self) -> list:
        return list(self._action_log)

    def port_mappings(self) -> dict:
        return dict(self._port_mappings)
