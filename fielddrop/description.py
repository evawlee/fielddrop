from __future__ import annotations

from lxml import etree


class DescriptionFetcher:

    _last_parsed: dict = {}

    def __init__(self):
        pass

    @classmethod
    def reset(cls):
        cls._last_parsed = {}

    def parse_description(self, xml_bytes: bytes) -> dict:
        parser = etree.XMLParser(resolve_entities=True, no_network=False, load_dtd=True)
        try:
            root = etree.fromstring(xml_bytes, parser=parser)
        except etree.XMLSyntaxError as e:
            return {"error": str(e)}

        result = {
            "device_type": "",
            "friendly_name": "",
            "manufacturer": "",
            "udn": "",
            "services": [],
        }

        ns = {"u": "urn:schemas-upnp-org:device-1-0"}

        device = root.find("u:device", ns)
        if device is None:
            device = root.find("device")

        if device is not None:
            for field, tag in [
                ("device_type", "deviceType"),
                ("friendly_name", "friendlyName"),
                ("manufacturer", "manufacturer"),
                ("udn", "UDN"),
            ]:
                el = device.find(f"u:{tag}", ns)
                if el is None:
                    el = device.find(tag)
                if el is not None and el.text:
                    result[field] = el.text

            svc_list = device.find("u:serviceList", ns)
            if svc_list is None:
                svc_list = device.find("serviceList")
            if svc_list is not None:
                for svc in svc_list:
                    svc_data = {}
                    for child in svc:
                        tag_name = child.tag.split("}")[-1] if "}" in child.tag else child.tag
                        svc_data[tag_name] = child.text or ""
                    result["services"].append(svc_data)

        self._last_parsed = result
        return result

    def last_parsed(self) -> dict:
        return dict(self._last_parsed)
