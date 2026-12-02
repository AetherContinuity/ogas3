"""Q-014 poikkeama 1: IPv4-pakotus ja HTTP-uudelleenyritys (ks. poikkeama_1.md).

Ei muuta mittaria, aineistoa, rajoja eikä päätössääntöä. Korvaa vain q013._get-funktion
(jota q013- ja q014-keruu käyttävät) ja ajaa sitten lukitun q014.main():n.
"""
import os
import socket
import sys
import time
import urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import q014  # noqa: E402  (tuo myös q013:n ja q013_poikkeama_1:n)
import q013  # noqa: E402

_alkup_getaddrinfo = socket.getaddrinfo
_alkup_get = q013._get
YRITYKSIA = 6


def _vain_ipv4(*a, **k):
    tulos = [r for r in _alkup_getaddrinfo(*a, **k) if r[0] == socket.AF_INET]
    return tulos or _alkup_getaddrinfo(*a, **k)


def _get(url, data=None, ct=None, timeout=300):
    for i in range(YRITYKSIA):
        try:
            return _alkup_get(url, data, ct, timeout)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or i == YRITYKSIA - 1:
                raise
            syy = f"HTTP {e.code}"
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if i == YRITYKSIA - 1:
                raise
            syy = type(e).__name__
        odotus = 30 * (i + 1)
        print(f"haku {url.split('?')[0]} yritys {i + 1}: {syy}, odotus {odotus} s", flush=True)
        time.sleep(odotus)


def testi():
    kutsut = []

    def feikki(url, data=None, ct=None, timeout=300):
        kutsut.append(url)
        if len(kutsut) < 3:
            raise urllib.error.HTTPError(url, 502, "Bad Gateway", {}, None)
        return b"ok"
    global _alkup_get
    talteen, _alkup_get = _alkup_get, feikki
    vanha_sleep = time.sleep
    time.sleep = lambda s: None
    try:
        assert _get("https://esim.invalid/x") == b"ok" and len(kutsut) == 3
        kutsut.clear()

        def ei_uusita(url, data=None, ct=None, timeout=300):
            kutsut.append(url)
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)
        _alkup_get = ei_uusita
        try:
            _get("https://esim.invalid/y")
            raise AssertionError("404 olisi pitänyt nostaa")
        except urllib.error.HTTPError:
            assert len(kutsut) == 1
    finally:
        _alkup_get, time.sleep = talteen, vanha_sleep
    r = _vain_ipv4("localhost", 80)
    assert r and all(x[0] == socket.AF_INET for x in r)
    print("q014 poikkeama 1 testi OK")


socket.getaddrinfo = _vain_ipv4
q013._get = _get

if __name__ == "__main__":
    if "--testi" in sys.argv:
        testi()
    q014.main()
