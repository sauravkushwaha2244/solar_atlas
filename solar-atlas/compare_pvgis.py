"""Compare 1 kWp of fixed south-facing silicon with PVGIS. Use --refresh to fetch."""
import argparse
import json
import statistics
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
from engine import assess

SITES = [('Jaisalmer',26.92,70.90), ('Pune',18.52,73.86), ('Chennai',13.08,80.27),
         ('Guwahati',26.14,91.74), ('Shimla',31.10,77.17), ('Leh',34.15,77.58),
         ('Mumbai',19.08,72.88), ('Bengaluru',12.97,77.59), ('Delhi',28.61,77.21),
         ('Kolkata',22.57,88.36), ('Hyderabad',17.39,78.49), ('Bhopal',23.26,77.41)]
CACHE = Path(__file__).parent / 'evaluation' / 'pvgis'
URL = 'https://re.jrc.ec.europa.eu/api/v5_3/PVcalc?'


def main(refresh):
    CACHE.mkdir(exist_ok=True)
    errors = []
    print('| City | Atlas mean | PVGIS mean | Difference |')
    print('| --- | ---: | ---: | ---: |')
    for city, lat, lon in SITES:
        tilt = round(lat, 2)
        params = dict(lat=lat, lon=lon, angle=tilt, aspect=0, peakpower=1, loss=14,
                      raddatabase='PVGIS-ERA5', usehorizon=0, pvtechchoice='crystSi',
                      mountingplace='free', outputformat='json')
        path = CACHE / (city + '.json')
        if refresh or not path.exists():
            for attempt in range(3):
                try:
                    with urlopen(URL + urlencode(params), timeout=40) as response:
                        data = json.load(response)
                    assert data['outputs']['totals']['fixed']['E_y'] > 0
                    path.write_text(json.dumps(data, indent=2)+'\n', encoding='utf8')
                    break
                except OSError:
                    if attempt == 2:
                        raise
                    time.sleep(2)
        data = json.loads(path.read_text(encoding='utf8'))
        meta = data['inputs']['meteo_data']
        tilt = data['inputs']['mounting_system']['fixed']['slope']['value']
        ref = data['outputs']['totals']['fixed']['E_y']
        result = assess(dict(lat=lat, lon=lon, tilt=tilt, pr=86, initial_degradation=0,
                             mw=1, price=3.2, connection=.25, opex=5, rate=8, life=25, delay=1))
        years = [val for y, val in zip(result['years'],result['history_mwh'])
                 if meta['year_min'] <= y <= meta['year_max']]
        mine = statistics.mean(years)
        delta = 100*(mine/ref - 1)
        errors.append(delta)
        print(f'| {city} | {mine:.1f} | {ref:.1f} | {delta:+.2f}% |',flush=True)
    print(f'Mean bias {statistics.mean(errors):+.2f}%, MAPE {statistics.mean(map(abs,errors)):.2f}%')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--refresh',action='store_true')
    main(parser.parse_args().refresh)
