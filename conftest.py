import pytest

from fielddrop import (
    DiscoveryRegistry,
    ControlPlane,
    DescriptionFetcher,
    EventSubscriptions,
    CrossVendorBridge,
)


_RESET_CLASSES = (
    DiscoveryRegistry,
    ControlPlane,
    DescriptionFetcher,
    EventSubscriptions,
    CrossVendorBridge,
)


@pytest.fixture(autouse=True)
def _reset_singletons():
    for cls in _RESET_CLASSES:
        cls.reset()
    yield
    for cls in _RESET_CLASSES:
        cls.reset()
