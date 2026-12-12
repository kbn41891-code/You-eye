"""Two independent optimisers (directive Section 11), each maximising a vectorised objective f(X) -> (P,) with X of
shape (P, D) inside box bounds. A physical constraint violation is returned by the objective as -1 and can never win.
Running both on the same budget shows whether a result depends on the search method."""
from __future__ import annotations

import numpy as np


def differential_evolution(f, bounds, pop: int = 16, gens: int = 16, F: float = 0.7, CR: float = 0.9,
                           seed: int = 0):
    """Classic DE/rand/1/bin (Storn & Price, J. Global Optim. 11, 341 (1997)), elitist per member."""
    rng = np.random.default_rng(seed)
    b = np.asarray(bounds, float)
    lo, hi = b[:, 0], b[:, 1]
    d = len(b)
    X = lo + rng.random((pop, d)) * (hi - lo)
    fx = f(X)
    hist = [float(fx.max())]
    for _ in range(gens):
        idx = np.array([rng.choice([j for j in range(pop) if j != i], 3, replace=False) for i in range(pop)])
        mutant = np.clip(X[idx[:, 0]] + F * (X[idx[:, 1]] - X[idx[:, 2]]), lo, hi)
        cross = rng.random((pop, d)) < CR
        cross[np.arange(pop), rng.integers(0, d, pop)] = True
        trial = np.where(cross, mutant, X)
        ft = f(trial)
        better = ft > fx
        X[better], fx[better] = trial[better], ft[better]
        hist.append(float(fx.max()))
    i = int(fx.argmax())
    return X[i], float(fx[i]), hist


def random_search(f, bounds, batch: int = 16, batches: int = 17, seed: int = 1):
    """Uniform random sampling with the same number of evaluations: the baseline any clever optimiser must beat."""
    rng = np.random.default_rng(seed)
    b = np.asarray(bounds, float)
    best_x, best_f = None, -np.inf
    for _ in range(batches):
        X = b[:, 0] + rng.random((batch, len(b))) * (b[:, 1] - b[:, 0])
        fx = f(X)
        i = int(fx.argmax())
        if fx[i] > best_f:
            best_x, best_f = X[i], float(fx[i])
    return best_x, best_f
