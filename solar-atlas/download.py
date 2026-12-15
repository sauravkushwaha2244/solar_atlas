"""Download a 25-year, common CERES/MERRA-2 archive from NASA POWER."""
import argparse, csv, gzip, json, math, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlencode
from urllib.request import urlopen
ROOT = Path(__file__).resolve().parent
PARAMETERS = ['ALLSKY_SFC_SW_DWN', 'ALLSKY_SFC_SW_DIFF', 'T2M', 'CLOUD_AMT', 'AOD_55']
START_YEAR, END_YEAR = 2001, 2025
MONTHS = [f'{year}-{month:02}' for year in range(START_YEAR, END_YEAR + 1)
          for month in range(1, 13)]
def tile(job):
    variable, west, south = job
    args = dict(parameters=variable, community='RE', start=START_YEAR, end=END_YEAR, format='JSON')
    args.update({'longitude-min':west,'longitude-max':min(west+8,98),'latitude-min':south,'latitude-max':min(south+8,38)})
    url='https://power.larc.nasa.gov/api/temporal/monthly/regional?'+urlencode(args)
    for attempt in range(4):
        try:
            with urlopen(url,timeout=90) as res: return variable,json.load(res)['features']
        except Exception:
            if attempt==3: raise
            time.sleep(3*(attempt+1))
if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('parameters', nargs='*', metavar='PARAMETER',
                        help='download only the named parameters (default: all)')
    selected = parser.parse_args().parameters or PARAMETERS
    if not set(selected) <= set(PARAMETERS):
        parser.error('supported parameters: ' + ', '.join(PARAMETERS))
    jobs=[(p,w,s) for p in dict.fromkeys(selected) for w in range(67,98,8) for s in range(6,38,8)]
    grids={p:{} for p in selected}
    elevation = {}
    with ThreadPoolExecutor(3) as pool:
        for p,features in pool.map(tile,jobs):
            for f in features:
                x,y,z=f['geometry']['coordinates']
                values=f['properties']['parameter'][p]
                grids[p][(x,y)]=[values[month.replace('-', '')] for month in MONTHS]
                if p == 'CLOUD_AMT':
                    elevation[(x, y)] = z
    with TemporaryDirectory(dir=ROOT/'data') as staging:
        for p, grid in grids.items():
            if not grid or any(value == -999 or not math.isfinite(value)
                               for series in grid.values() for value in series):
                raise ValueError(f'{p} contains missing data')
            with gzip.open(Path(staging)/f'{p}.csv.gz', 'wt', newline='') as out:
                writer = csv.writer(out)
                writer.writerow(['longitude','latitude',*MONTHS])
                for (lon,lat), values in sorted(grid.items()):
                    writer.writerow([lon,lat,*values])
        if elevation:
            with (Path(staging)/'SOLAR_ELEVATION.csv').open('w', newline='') as out:
                writer = csv.writer(out)
                writer.writerow(['longitude', 'latitude', 'elevation_m'])
                writer.writerows((lon, lat, value) for (lon, lat), value in sorted(elevation.items()))
            (Path(staging)/'SOLAR_ELEVATION.csv').replace(ROOT/'data'/'SOLAR_ELEVATION.csv')
        for p, grid in grids.items():
            (Path(staging)/f'{p}.csv.gz').replace(ROOT/'data'/f'{p}.csv.gz')
            print(p, len(grid), 'cells;', len(MONTHS), 'months', flush=True)
