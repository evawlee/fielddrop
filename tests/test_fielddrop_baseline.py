from fielddrop import (
    DiscoveryRegistry,
    ControlPlane,
    DescriptionFetcher,
    EventSubscriptions,
    CrossVendorBridge,
)


class TestDiscoveryBasics:

    def test_msearch_response_with_lan_url_succeeds(self):
        r = DiscoveryRegistry()
        ok = r.process_msearch_response(
            {"LOCATION": "http://192.168.1.5:80/desc.xml", "USN": "uuid:abc::svc1", "ST": "upnp:rootdevice"},
            "192.168.1.5",
        )
        assert ok is True
        assert r.size() == 1

    def test_msearch_response_missing_fields_returns_false(self):
        r = DiscoveryRegistry()
        ok = r.process_msearch_response({"USN": "uuid:abc"}, "192.168.1.5")
        assert ok is False

    def test_byebye_removes_service(self):
        r = DiscoveryRegistry()
        r.process_msearch_response(
            {"LOCATION": "http://192.168.1.5:80/desc.xml", "USN": "uuid:abc::svc1", "ST": "upnp:rootdevice"},
            "192.168.1.5",
        )
        ok = r.process_notify_advertisement(
            {"LOCATION": "http://192.168.1.5:80/desc.xml", "USN": "uuid:abc::svc1", "NTS": "ssdp:byebye"},
            "192.168.1.5",
        )
        assert ok is True
        assert r.size() == 0

    def test_lookup_returns_none_for_unknown(self):
        r = DiscoveryRegistry()
        assert r.lookup("uuid:nope") is None

    def test_notify_with_lan_location_registers(self):
        r = DiscoveryRegistry()
        ok = r.process_notify_advertisement(
            {
                "LOCATION": "http://192.168.1.10:80/desc.xml",
                "USN": "uuid:legit::svc1",
                "NT": "upnp:rootdevice",
            },
            "192.168.1.10",
        )
        assert ok is True
        assert r.lookup("uuid:legit::svc1") is not None


class TestControlPlaneBasics:

    def test_add_port_mapping_returns_ok_with_valid_args(self):
        c = ControlPlane()
        result = c.add_port_mapping({
            "NewExternalPort": "8080",
            "NewInternalClient": "192.168.1.50",
            "NewInternalPort": "80",
            "NewProtocol": "TCP",
            "AuthToken": "valid-token",
        })
        assert result["status"] == "ok"

    def test_add_port_mapping_returns_fault_for_missing_args(self):
        c = ControlPlane()
        result = c.add_port_mapping({"NewExternalPort": "8080", "AuthToken": "valid-token"})
        assert result["status"] == "fault"

    def test_set_config_bundle_same_vendor_succeeds(self):
        c = ControlPlane()
        result = c.set_config_bundle("warehouse-pump-001", "warehouse-pump-002", {"x": 1})
        assert result["status"] == "ok"

    def test_reboot_device_same_vendor_succeeds(self):
        c = ControlPlane()
        result = c.reboot_device("fridge-zone-a", "fridge-zone-b")
        assert result["status"] == "ok"

    def test_action_log_appends(self):
        c = ControlPlane()
        c.add_port_mapping({
            "NewExternalPort": "8080",
            "NewInternalClient": "192.168.1.50",
            "NewInternalPort": "80",
            "AuthToken": "valid-token",
        })
        assert len(c.action_log()) == 1

    def test_set_schedule_within_vendor_returns_ok(self):
        c = ControlPlane()
        result = c.set_schedule("fridge-zone-a", "fridge-zone-b", {"hour": 3})
        assert result["status"] == "ok"


class TestDescriptionBasics:

    def test_parse_well_formed_description_extracts_friendly_name(self):
        d = DescriptionFetcher()
        xml = b"""<?xml version="1.0"?>
<root xmlns="urn:schemas-upnp-org:device-1-0">
  <device>
    <deviceType>urn:schemas-upnp-org:device:Basic:1</deviceType>
    <friendlyName>warehouse-pump-controller</friendlyName>
    <manufacturer>NorthAcme</manufacturer>
    <UDN>uuid:abc-123</UDN>
  </device>
</root>"""
        result = d.parse_description(xml)
        assert result["friendly_name"] == "warehouse-pump-controller"
        assert result["manufacturer"] == "NorthAcme"

    def test_parse_malformed_returns_error(self):
        d = DescriptionFetcher()
        result = d.parse_description(b"<not-xml")
        assert "error" in result


class TestEventsBasics:

    def test_subscribe_returns_sid(self):
        e = EventSubscriptions()
        result = e.subscribe({
            "CALLBACK": "<http://192.168.1.50:8080/event>",
            "NT": "upnp:event",
            "TIMEOUT": "Second-1800",
        })
        assert result["status"] == "ok"
        assert result["sid"].startswith("uuid:")

    def test_subscribe_missing_callback_fails(self):
        e = EventSubscriptions()
        result = e.subscribe({"NT": "upnp:event"})
        assert result["status"] == "fault"

    def test_deliver_unknown_sid_fails(self):
        e = EventSubscriptions()
        result = e.deliver_notify("uuid:nonexistent", {"key": "val"})
        assert result["status"] == "fault"

    def test_subscriptions_returns_dict(self):
        e = EventSubscriptions()
        e.subscribe({
            "CALLBACK": "<http://192.168.1.50:8080/event>",
            "NT": "upnp:event",
        })
        assert len(e.subscriptions()) == 1

    def test_subscribe_lan_callback_returns_ok(self):
        e = EventSubscriptions()
        result = e.subscribe({
            "CALLBACK": "<http://192.168.1.50:8080/event>",
            "NT": "upnp:event",
            "TIMEOUT": "Second-1800",
        })
        assert result["status"] == "ok"


class TestBridgeBasics:

    def test_queue_uplink_increments_depth(self):
        b = CrossVendorBridge()
        b.queue_uplink("warehouse", {"event": "test"})
        assert b.uplink_depth() == 1

    def test_queue_uplink_same_vendor_target_succeeds(self):
        b = CrossVendorBridge()
        result = b.queue_uplink("warehouse", {"event": "test", "target_vendor": "warehouse"})
        assert result.get("status") == "queued"
        assert b.uplink_depth() == 1

    def test_same_vendor_pair_is_allowed(self):
        b = CrossVendorBridge()
        assert b.is_pair_allowed("warehouse", "warehouse") is True

    def test_unrelated_vendors_not_allowed(self):
        b = CrossVendorBridge()
        assert b.is_pair_allowed("warehouse", "refrigeration") is False


class TestSingletonNamespace:

    def test_discovery_two_instances_distinct(self):
        a = DiscoveryRegistry()
        b = DiscoveryRegistry()
        assert a is not b

    def test_control_two_instances_distinct(self):
        a = ControlPlane()
        b = ControlPlane()
        assert a is not b

    def test_events_two_instances_distinct(self):
        a = EventSubscriptions()
        b = EventSubscriptions()
        assert a is not b

    def test_two_description_instances_do_not_share_last_parsed(self):
        a = DescriptionFetcher()
        b = DescriptionFetcher()
        xml = b"""<?xml version="1.0"?>
<root xmlns="urn:schemas-upnp-org:device-1-0">
  <device><friendlyName>thing-a</friendlyName></device>
</root>"""
        a.parse_description(xml)
        assert b.last_parsed() == {} or b.last_parsed().get("friendly_name") != "thing-a"
