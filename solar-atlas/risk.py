"""Sensitivity of P50 NPV to independent illustrative assumption shocks."""
import random
import numpy as np
from engine import assess


def monte_carlo(base, n=2000, seed=1):
    assess(base)
    rng = random.Random(seed)
    draws = []
    for _ in range(n):
        sample = dict(base)
        for key, sigma, low, high in [('price', .08, 0, 100), ('connection', .15, 0, 100000),
                                      ('opex', .10, 0, 1000), ('pr', .03, 1, 100)]:
            sample[key] = min(high, max(low, float(base[key])*rng.gauss(1, sigma)))
        draws.append(assess(sample)['npv'])
    counts, edges = np.histogram(draws, bins=20)
    p10, p50, p90 = np.quantile(draws, [.1, .5, .9])
    return dict(n=n, seed=seed, p10=p10, p50=p50, p90=p90,
                loss_prob=sum(x < 0 for x in draws)/n, counts=counts.tolist(), edges=edges.tolist())
