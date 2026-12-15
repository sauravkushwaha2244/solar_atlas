"""India-wide solar resource, fixed-tilt PV yield and project cash flows."""

import calendar
import csv
import gzip
import json
from pathlib import Path

import numpy as np

from finance import field, financial_assessment, net_generation_factor

ROOT = Path(__file__).resolve().parent


def grid(name):
    with gzip.open(ROOT / 'data' / f'{name}.csv.gz', 'rt', newline='') as file:
        rows = csv.reader(file)
        months = next(rows)[2:]
        years = tuple(int(month[:4]) for month in months[::12])
        expected = [f'{year}-{month:02}' for year in years for month in range(1, 13)]
        if not years or years != tuple(range(years[0], years[-1] + 1)) or months != expected:
            raise ValueError(f'{name}: expected consecutive complete calendar years')
        table = np.array(list(rows), dtype=float)
    if (not np.isfinite(table).all() or (table[:, 2:] == -999).any()
            or len(np.unique(table[:, :2], axis=0)) != len(table)):
        raise ValueError(f'{name}: invalid archive')
    return table[:, :2], table[:, 2:].reshape(-1, len(years), 12), years


solar_xy, sun, YEARS = grid('ALLSKY_SFC_SW_DWN')
diffuse_xy, diffuse, diffuse_years = grid('ALLSKY_SFC_SW_DIFF')
temp_xy, temp, temp_years = grid('T2M')
if YEARS != temp_years or YEARS != diffuse_years or not np.array_equal(solar_xy, diffuse_xy):
    raise ValueError('Solar and temperature archives need matching years and GHI/DHI grid cells')

MONTH_DAYS = np.array([[calendar.monthrange(year, month)[1] for month in range(1, 13)]
                       for year in YEARS])
metrics_file = ROOT / 'data' / 'validation.json'
metrics = json.loads(metrics_file.read_text(encoding='utf-8')) if metrics_file.is_file() else {}
if metrics.get('archive_years') != list(YEARS):
    metrics = {}


def nearest(points, lat, lon):
    distance = ((points[:, 0] - lon) * np.cos(np.radians(lat)))**2 + (points[:, 1] - lat)**2
    return int(np.argmin(distance))


def pv_day(ghi, dhi, air, lat, day_of_year, mw, pr, tilt=None):
    """Estimate daily MWh from daily kWh/m² and mean air temperature.

    The beam ratio uses solar geometry integrated over the sunlit day. Sky
    diffuse is isotropic and ground reflectance is fixed at 0.20.
    """
    tilt = np.radians(abs(lat) if tilt is None else tilt)
    latitude = np.radians(lat)
    declination = np.radians(23.45) * np.sin(2 * np.pi * (284 + np.asarray(day_of_year)) / 365)
    hour_angles = np.radians(np.arange(-179.5, 180, 1))
    sin_declination = np.sin(declination)[..., None]
    cos_declination = np.cos(declination)[..., None]
    cos_hour = np.cos(hour_angles)
    horizontal = np.sin(latitude) * sin_declination + np.cos(latitude) * cos_declination * cos_hour
    plane_latitude = latitude - tilt
    incidence = np.sin(plane_latitude) * sin_declination + np.cos(plane_latitude) * cos_declination * cos_hour
    sunlit = horizontal > 0
    beam_ratio = np.where(sunlit, np.maximum(incidence, 0), 0).sum(axis=-1) / np.maximum(horizontal, 0).sum(axis=-1)
    dhi = np.clip(dhi, 0, ghi)
    poa = (ghi - dhi) * beam_ratio + dhi * (1 + np.cos(tilt)) / 2 + ghi * 0.20 * (1 - np.cos(tilt)) / 2
    hours = sunlit.sum(axis=-1) / 15
    # Energy-weighted irradiance for a sinusoidal daylight profile.
    effective_wm2 = 1000 * poa / hours * np.pi**2 / 8
    cell = air + (45 - 20) / 800 * effective_wm2
    temperature_factor = np.maximum(0, 1 - 0.0035 * (cell - 25))
    return poa * mw * pr * temperature_factor, poa, temperature_factor


def site_yield(lat, lon, mw, pr, tilt=None):
    s = nearest(solar_xy, lat, lon)
    t = nearest(temp_xy, lat, lon)
    # Mid-month solar geometry. Actual calendar days are applied to each year.
    days = np.array([15, 46, 74, 105, 135, 166, 196, 227, 258, 288, 319, 349])
    daily, poa, thermal = pv_day(sun[s], diffuse[s], temp[t], lat, days, mw, pr, tilt)
    return s, t, daily, poa, thermal


def assess(v):
    lat = field(v, 'lat', 6, 38)
    lon = field(v, 'lon', 67, 98)
    mw = field(v, 'mw', 0.001, 50000)
    pr = field(v, 'pr', 1, 100) / 100
    tilt = field(v, 'tilt', 0, 90) if v.get('tilt') is not None else lat
    s, t, daily, poa, thermal = site_yield(lat, lon, mw, pr, tilt)
    history = np.sum(daily * MONTH_DAYS, axis=1) * net_generation_factor(v)
    p90, p50 = np.quantile(history, [0.1, 0.5])
    return dict(
        lat=lat, lon=lon, cell=solar_xy[s].tolist(), years=YEARS, tilt=round(tilt, 2),
        history=sun[s].tolist(), temperature=temp[t].tolist(),
        prediction=sun[s].mean(axis=0).round(3).tolist(),
        tilted=poa.mean(axis=0).round(3).tolist(),
        temperature_factor=thermal.mean(axis=0).round(4).tolist(),
        mwh=round(p50, 1), p90_mwh=round(p90, 1),
        history_mwh=history.round(1).tolist(), metrics=metrics,
        **financial_assessment(v, float(p50), float(p90), pr),
    )

