from types import SimpleNamespace
from urllib.error import HTTPError
from unittest.mock import Mock

import pytest

import server
import terrain


@pytest.fixture(autouse=True)
def clear_samples(monkeypatch):
    terrain._sample.cache_clear()
    monkeypatch.setattr(terrain, 'sleep', lambda delay: None)
    yield
    terrain._sample.cache_clear()


def request(query='lat=18.52&lon=73.86'):
    handler = SimpleNamespace(path='/api/terrain?' + query,
                              emit=lambda data, status=200: (status, data))
    return server.Web.do_GET(handler)


def test_primary_and_cache(monkeypatch):
    fetch = Mock(return_value={'elevation': [560, 562, 556, 561]})
    monkeypatch.setattr(terrain, '_fetch', fetch)
    assert request() == (200, dict(elevation=560, slope=0.6, source='Open-Meteo'))
    assert request()[0] == 200
    assert fetch.call_count == 1


@pytest.mark.parametrize('first', [HTTPError('private', 429, 'limit', {}, None),
                                   TimeoutError(), {'elevation': [1, 2, 3, None]},
                                   {'elevation': [1, 2, 3]}])
def test_fallback(monkeypatch, first, capsys):
    backup = dict(status='OK', results=[dict(elevation=z) for z in [10, 10, 10, 10]])
    fetch = Mock(side_effect=[first, backup])
    monkeypatch.setattr(terrain, '_fetch', fetch)
    assert request() == (200, dict(elevation=10, slope=0, source='Open Topo Data (SRTM 90 m)'))
    assert 'opentopodata.org' in fetch.call_args.args[0]
    log = capsys.readouterr().out
    assert 'Open-Meteo' in log and '18.52' not in log and 'private' not in log


def test_transient_retry(monkeypatch):
    fetch = Mock(side_effect=[HTTPError('', 503, '', {}, None), {'elevation': [0]*4}])
    monkeypatch.setattr(terrain, '_fetch', fetch)
    assert request()[1]['source'] == 'Open-Meteo'
    assert fetch.call_count == 2


def test_outage_is_not_cached(monkeypatch):
    fetch = Mock(side_effect=[TimeoutError(), {'status': 'ERROR'}, {'elevation': [1]*4}])
    monkeypatch.setattr(terrain, '_fetch', fetch)
    assert request()[0] == 503
    assert request()[0] == 200


def test_invalid_coordinates(monkeypatch):
    fetch = Mock()
    monkeypatch.setattr(terrain, '_fetch', fetch)
    for query in ['', 'lat=nan&lon=80', 'lat=27&lon=99', 'lat=4&lon=80']:
        assert request(query)[0] == 400
    fetch.assert_not_called()
