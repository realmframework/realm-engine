"""Perform browser policy checks at the connection boundary."""

import socket
from types import SimpleNamespace

import pytest

from features.browser_pilot import browser_network, cdp_private, cdp_ws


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


@pytest.mark.parametrize("proxy_verified", [True, False])
def test_protected_context_releases_a_tab_only_after_proxy_verification(monkeypatch: pytest.MonkeyPatch, proxy_verified: bool) -> None:
    calls: list[tuple[str, dict[str, object]]] = []
    monkeypatch.setattr(cdp_private, "browser_channel", lambda _pid: "browser")
    monkeypatch.setattr(cdp_private, "page_channel", lambda _pid, target: target)

    def send(_channel, commands, **_kwargs):
        calls.extend(commands)
        return [{"browserContextId": "protected", "targetId": "probe"}]

    def verify(_navigate):
        if not proxy_verified:
            raise RuntimeError("The proxy could not be verified.")

    def verify_tab(_pid, _probe, params, check):
        assert params["browserContextId"] == "protected"
        check(None)
        return "verified-tab"

    monkeypatch.setattr(cdp_private, "verify_tab_proxy", verify_tab)
    proxy = "socks5://127.0.0.1:3000"
    result = cdp_private.create_protected_cdp_target(1, SimpleNamespace(cdp_send_batch=send), proxy=proxy, verify_proxy=verify)
    assert calls[0] == ("Target.createBrowserContext", {"disposeOnDetach": True, "proxyServer": proxy, "proxyBypassList": "<-loopback>"})
    if proxy_verified:
        assert result == ("verified-tab", "verified-tab", "protected")
    else:
        assert result == ("", "", "")
        assert calls[-1] == ("Target.disposeBrowserContext", {"browserContextId": "protected"})


def test_regular_tab_cannot_fall_back_to_chromium_default_context(monkeypatch: pytest.MonkeyPatch) -> None:
    sent = []
    monkeypatch.setattr(cdp_ws, "browser_channel", lambda _pid: "browser")
    monkeypatch.setattr(cdp_ws, "cdp_send_batch", lambda _channel, commands: sent.extend(commands) or [{"targetId": "next"}])
    assert cdp_ws.create_context_tab(1, "") == ("", "")
    assert sent == []
    assert cdp_ws.create_context_tab(1, "protected")[1] == "next"
    assert sent == [("Target.createTarget", {"url": "about:blank", "browserContextId": "protected"})]
