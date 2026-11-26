"""Perform browser policy checks at the connection boundary."""

import socket

import pytest

from features.browser_pilot import browser_network


def test_public_resolver_rejects_non_public_addresses_and_pins_normal_answers(monkeypatch: pytest.MonkeyPatch) -> None:
    addresses = ["93.184.216.34"]

    def answers(*_args, **_kwargs):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (a, 443)) for a in addresses]

    monkeypatch.setattr(socket, "getaddrinfo", answers)
    assert browser_network.allowed_addresses("docs.example", 443, None, True) == ["93.184.216.34"]
    addresses.append("10.0.0.10")
    assert browser_network.allowed_addresses("docs.example", 443, None, True) == []
    assert browser_network.allowed_addresses("127.0.0.1", 8080, None, True) == []
    assert browser_network.allowed_addresses("docs.example", 443, None, False) == []


def test_development_destination_is_scoped_to_the_selected_loopback_endpoint() -> None:
    dev = browser_network.development_destination("http://localhost:3100/docs")
    assert dev == ("localhost", 3100)
    assert browser_network.allowed_addresses("localhost", 3100, dev, False) == ["127.0.0.1", "::1"]
    assert browser_network.allowed_addresses("localhost", 3101, dev, False) == []
    assert browser_network.allowed_addresses("docs.example", 443, dev, True) == []
