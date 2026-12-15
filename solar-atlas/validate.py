"""Reproduce out-of-sample weather scores and the measured plant comparison."""

import json

import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge

from engine import MONTH_DAYS, ROOT, YEARS, grid, nearest, site_yield, solar_xy, sun, temp, temp_xy


def scores(actual, ml, baseline):
    ml_mae = float(np.mean(np.abs(actual - ml)))
    baseline_mae = float(np.mean(np.abs(actual - baseline)))
    return dict(ml_mae=round(ml_mae, 4), baseline_mae=round(baseline_mae, 4),
                skill=round(1 - ml_mae / baseline_mae, 4), samples=actual.size)


def temporal_features(history):
    monthly = history.mean(axis=1)
    overall = np.broadcast_to(monthly.mean(axis=1, keepdims=True), monthly.shape)
    return np.stack([monthly, history[:, -1] - monthly, overall], axis=-1)


def rolling_origin():
    predictors = [None] + [temporal_features(sun[:, :end]).reshape(-1, 3)
                          for end in range(1, len(YEARS))]
    folds = []
    # Each target and every feature in the training set predates the test year.
    for end in range(10, len(YEARS)):
        x = np.concatenate(predictors[1:end])
        y = sun[:, 1:end].transpose(1, 0, 2).ravel()
        actual = sun[:, end].ravel()
        predicted = Ridge(alpha=10).fit(x, y).predict(predictors[end])
        baseline = predictors[end][:, 0]
        folds.append((actual, predicted, baseline))
    aggregate = scores(*(np.concatenate(column) for column in zip(*folds)))
    return dict(model='Ridge', baseline='Site monthly mean using prior years',
                test_years=list(YEARS[10:]), **aggregate)


def spatial_blocks():
    # Entire 4° × 4° blocks are withheld. A one-cell buffer removes
    # immediate neighbors of test cells from the training sets.
    blocks = np.floor((solar_xy - [67, 6]) / 4).astype(int)
    groups = (blocks[:, 0] % 2) * 2 + blocks[:, 1] % 2
    delta = solar_xy[:, None, :] - solar_xy[None, :, :]
    adjacent = (np.abs(delta) <= 1).all(axis=2)
    distance = (delta[:, :, 0] * np.cos(np.radians(solar_xy[:, 1:2])))**2 + delta[:, :, 1]**2
    temperatures = temp[[nearest(temp_xy, lat, lon) for lon, lat in solar_xy]].mean(axis=1)
    cloud_xy, cloud, cloud_years = grid('CLOUD_AMT')
    aerosol_xy, aerosol, aerosol_years = grid('AOD_55')
    elevation = np.loadtxt(ROOT / 'data' / 'SOLAR_ELEVATION.csv', delimiter=',', skiprows=1)
    if (cloud_years != YEARS or aerosol_years != YEARS or not np.array_equal(cloud_xy, solar_xy)
            or not np.array_equal(aerosol_xy, solar_xy) or not np.array_equal(elevation[:, :2], solar_xy)
            or not np.isfinite(elevation[:, 2]).all()):
        raise ValueError('Spatial predictors must match the solar grid and years')
    feature_names = ['longitude', 'latitude', 'season sine', 'season cosine',
                     'T2M climatology', 'grid elevation', 'cloud cover', 'aerosol optical depth']
    season = np.arange(12) * 2 * np.pi / 12
    features = np.stack([
        np.broadcast_to(solar_xy[:, 0:1], temperatures.shape),
        np.broadcast_to(solar_xy[:, 1:2], temperatures.shape),
        np.broadcast_to(np.sin(season), temperatures.shape),
        np.broadcast_to(np.cos(season), temperatures.shape),
        temperatures,
        np.broadcast_to(elevation[:, 2:3], temperatures.shape),
        cloud.mean(axis=1),
        aerosol.mean(axis=1),
    ], axis=-1)
    target = sun.mean(axis=1)
    folds = []
    for group in np.unique(groups):
        test = groups == group
        train = ~adjacent[:, test].any(axis=1)
        model = HistGradientBoostingRegressor(max_iter=150, max_leaf_nodes=23, random_state=0)
        model.fit(features[train].reshape(-1, len(feature_names)), target[train].ravel())
        distances = distance[test][:, train]
        neighbors = np.argpartition(distances, 3, axis=1)[:, :4]
        weights = 1 / np.take_along_axis(distances, neighbors, axis=1)
        reference_cells = np.flatnonzero(train)[neighbors]
        baseline = (target[reference_cells] * weights[..., None]).sum(axis=1) / weights.sum(axis=1)[:, None]
        predicted = model.predict(features[test].reshape(-1, len(feature_names)))
        folds.append((target[test].ravel(), predicted, baseline.ravel()))
    aggregate = scores(*(np.concatenate(column) for column in zip(*folds)))
    return dict(model='Histogram gradient boosting', baseline='Inverse-distance weighted four closest training cells',
                features=feature_names,
                block_degrees=4, buffer_degrees=1, folds=len(folds), **aggregate)


def plant_calibration():
    # Published gross output from the SJVN project page and annual reports.
    measured = {2017: 6566, 2018: 7396.999, 2022: 8749, 2023: 8842, 2024: 8760}
    lat, lon = 23.90562, 71.19841  # Charanka park, not surveyed array coordinates.
    _, _, daily, _, _ = site_yield(lat, lon, 5.6, .78)
    monthly = daily * MONTH_DAYS
    records = []
    for year, actual in measured.items():
        index = YEARS.index(year)
        modeled = monthly[index, 3:].sum() + monthly[index + 1, :3].sum()
        records.append((year, actual, float(modeled)))
    train = records[:-2]
    factor = sum(actual * model for _, actual, model in train) / sum(model**2 for _, _, model in train)
    test = records[-2:]
    return dict(
        plant='SJVN Charanka Solar Power Station', capacity_mw=5.6,
        training_fy=[f'{year}–{str(year + 1)[-2:]}' for year, _, _ in train],
        factor=round(factor, 4),
        holdout=[
            dict(fy=f'{year}–{str(year + 1)[-2:]}', measured_mwh=actual,
                 modeled_mwh=round(model, 1), calibrated_mwh=round(model * factor, 1))
            for year, actual, model in test
        ],
        holdout_mae_mwh=round(float(np.mean([abs(actual - model) for _, actual, model in test])), 1),
        calibrated_mae_mwh=round(float(np.mean([abs(actual - model * factor) for _, actual, model in test])), 1),
    )


if __name__ == '__main__':
    report = dict(archive_years=list(YEARS), temporal=rolling_origin(),
                  spatial=spatial_blocks(), plant=plant_calibration())
    destination = ROOT / 'data' / 'validation.json'
    temporary = destination.with_suffix('.tmp')
    temporary.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    temporary.replace(destination)
    print(json.dumps(report, indent=2))
