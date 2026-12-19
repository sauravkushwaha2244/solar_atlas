import io
import json
import threading
from urllib.request import urlopen, Request
from urllib.error import HTTPError

import pytest
import numpy as np
import engine
from engine import assess
from risk import monte_carlo
import server

BASE = dict(lat=23.9, lon=71.2, mw=1, price=3.2, connection=.25, opex=5, rate=8, life=25, delay=1, pr=78)


def test_npv_is_zero_at_breakeven_tariff():
    r = assess(BASE)
    assert assess(dict(BASE, price=r['breakeven_tariff']))['npv'] == pytest.approx(0, abs=1e-6)


def test_p90_is_below_p50():
    r = assess(BASE)
    assert r['p90_mwh'] < r['mwh'] and r['p90_npv'] < r['npv']


def test_npv_rises_with_tariff():
    assert assess(dict(BASE, price=3.5))['npv'] > assess(BASE)['npv']


@pytest.mark.parametrize('bad', [dict(lat=5), dict(debt_share=50, life=10, debt_years=12),
                                 dict(curtailment=101), dict(pr=float('nan'))])
def test_invalid_inputs_raise(bad):
    with pytest.raises(ValueError):
        assess(dict(BASE, **bad))


def test_debt():
    assert assess(BASE)['debt'] is None
    data = dict(BASE, debt_share=50, debt_years=12)
    debt = assess(data)['debt']
    annual = debt['dscr_annual']
    assert len(annual) == 12 and debt['dscr_min'] == min(annual)
    assert annual[debt['dscr_year']-1] == min(annual)
    assert debt['dscr_avg'] == pytest.approx(sum(annual)/12)
    assert assess(dict(data,price=4))['debt']['dscr_min'] > min(annual)


def test_archive():
    assert engine.YEARS == tuple(range(2001, 2026))
    assert engine.sun.shape == engine.diffuse.shape == (992,25,12)
    assert engine.temp.shape == (3185,25,12)
    assert np.array_equal(engine.solar_xy, engine.diffuse_xy)


def test_curtailment():
    for key in ('mwh','p90_mwh'):
        assert assess(dict(BASE,curtailment=20))[key] == pytest.approx(.8*assess(BASE)[key], abs=.1)


def test_risk():
    a = monte_carlo(BASE, 32)
    assert a == monte_carlo(BASE, 32)
    assert sum(a['counts']) == 32 and a['p10'] <= a['p50'] <= a['p90']
    assert monte_carlo(dict(BASE,price=0), 10)['loss_prob'] == 1


@pytest.mark.parametrize('answer,expected', [
    ('The archive covers 2001 through 2025. [1]', 'accepted'),
    ('No citation.', 'unsupported'), ('Wrong source. [99]', 'unsupported'),
    ('999999 MW [1]', 'unsupported'), ('<think>draft</think> [1]', 'thinking')])
def test_model(monkeypatch, answer, expected):
    monkeypatch.setenv('SOLAR_LLM_URL','http://localhost/mock')
    payload = dict(choices=[dict(message=dict(content=answer), finish_reason='stop')])
    monkeypatch.setattr(server, 'urlopen', lambda *a,**k: io.BytesIO(json.dumps(payload).encode()))
    info = {}
    reply = server.reply('Which years does the NASA POWER archive cover?', BASE, '', diagnostics=info)
    assert info['status'] == expected
    assert (reply['answer'] == answer) == (expected == 'accepted')


def test_offline(monkeypatch):
    monkeypatch.delenv('SOLAR_LLM_URL',raising=False)
    monkeypatch.setattr(server,'urlopen',lambda *a,**k: pytest.fail('Unexpected call'))
    info = {}
    reply = server.reply('What is the project IRR?', BASE, '', diagnostics=info)
    assert info['status']=='disabled' and '[1]' in reply['answer']


def test_http(monkeypatch, capsys):
    with server.ThreadingHTTPServer(('127.0.0.1',0),server.Web) as http:
        thread = threading.Thread(target=http.serve_forever,daemon=True)
        thread.start()
        try:
            origin = 'http://127.0.0.1:' + str(http.server_port)
            with urlopen(origin+'/health?lat=private') as r:
                assert r.status == 200 and r.read()==b'ok'
            monkeypatch.setattr(server,'limited',lambda ip: True)
            for req in [origin+'/api/news', Request(origin+'/api/assess', data=b'{}')]:
                with pytest.raises(HTTPError) as err:
                    urlopen(req)
                assert err.value.code == 429
        finally:
            http.shutdown()
            thread.join()
    logs = capsys.readouterr().out
    assert 'private' not in logs
    assert [json.loads(line)['status'] for line in logs.splitlines()] == [200,429,429]


def test_limiter(monkeypatch):
    monkeypatch.setattr(server,'hits',server.OrderedDict())
    clock = iter([0, 1, 2, 61])
    monkeypatch.setattr(server,'monotonic',lambda: next(clock))
    assert not server.limited('a',1)
    assert server.limited('a',1)
    assert not server.limited('b',1)
    assert not server.limited('a',1)
