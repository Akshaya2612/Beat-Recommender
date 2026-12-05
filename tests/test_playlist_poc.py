from types import SimpleNamespace

from hitradar import playlist_poc as P


def test_poc_logic():
    P.self_check()


def test_llm_parse_and_fallback():
    ok = SimpleNamespace(content=[SimpleNamespace(text='{"activity":"run","pace_min_per_km":5.5,"minutes":null,"distance_km":10,"families":["pop","nope"],"clean":true}')])
    bad = SimpleNamespace(content=[SimpleNamespace(text="no idea")])
    mk = lambda r: SimpleNamespace(messages=SimpleNamespace(create=lambda **k: r))
    r = P.parse_with_llm("ten k at five thirty", mk(ok))
    assert r["minutes"] == 55 and r["families"] == ["pop"] and r["clean"]
    assert P.parse_with_llm("5:30/km", mk(bad))["pace"] == 5.5
