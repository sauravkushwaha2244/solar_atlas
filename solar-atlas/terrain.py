"""Four-point terrain screening. Keep samples from a single elevation model."""
from functools import lru_cache
from http.client import HTTPException
import json
import math
from threading import Lock
from time import monotonic, sleep
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class TerrainUnavailable(Exception):
    pass


_lookup_lock = Lock()
_last_backup = -float('inf')


def _fetch(url):
    req = Request(url, headers={'User-Agent': 'SuryaAtlas/1.0', 'Accept': 'application/json'})
    with urlopen(req, timeout=4) as response:
        return json.load(response)


def _primary(points):
    query = urlencode({key: ','.join(f'{point[i]:.6f}' for point in points)
                       for i, key in enumerate(('latitude', 'longitude'))}, safe=',')
    return _fetch('https://api.open-meteo.com/v1/elevation?' + query)['elevation']


def _backup(points):
    global _last_backup
    # Serialize requests to the public SRTM service and space them a second apart.
    remaining = 1.05 - (monotonic() - _last_backup)
    if remaining > 0:
        sleep(remaining)
    _last_backup = monotonic()
    locations = '|'.join(f'{lat:.6f},{lon:.6f}' for lat, lon in points)
    data = _fetch('https://api.opentopodata.org/v1/srtm90m?' + urlencode({'locations': locations}))
    if data['status'] != 'OK':
        raise ValueError('SRTM lookup failed')
    return [row['elevation'] for row in data['results']]


@lru_cache(maxsize=2048)
def _sample(lat, lon):
    dy = .00225
    dx = dy / math.cos(math.radians(lat))
    points = [(lat + dy, lon), (lat - dy, lon), (lat, lon + dx), (lat, lon - dx)]
    for source, lookup in [('Open-Meteo', _primary), ('Open Topo Data (SRTM 90 m)', _backup)]:
        for attempt in range(2 if lookup is _primary else 1):
            try:
                samples = lookup(points)
                if not isinstance(samples, list) or len(samples) != 4 or not all(
                    type(z) in (int, float) and -500 <= z <= 9000 for z in samples
                ):
                    raise ValueError('Missing or invalid elevations')
                n, s, e, w = samples
                slope = math.degrees(math.atan(math.hypot(n - s, e - w) / 500))
                return dict(slope=round(slope, 1), elevation=round(sum(samples) / 4), source=source)
            except (OSError, HTTPException, ValueError, KeyError, TypeError) as exc:
                status = exc.code if isinstance(exc, HTTPError) else None
                print(json.dumps(dict(event='terrain_lookup', provider=source,
                                      error=type(exc).__name__, status=status)), flush=True)
                if attempt or lookup is _backup or status not in (502, 503, 504):
                    break
                sleep(.25)
    raise TerrainUnavailable()


def terrain(lat, lon):
    # Collapse simultaneous requests for the same point and bound the wait for busy sites.
    if not _lookup_lock.acquire(timeout=5):
        raise TerrainUnavailable()
    try:
        return _sample(round(lat, 6), round(lon, 6))
    finally:
        _lookup_lock.release()
