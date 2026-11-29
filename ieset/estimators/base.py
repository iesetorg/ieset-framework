"""Shared econometric primitives, covariance estimators, and diagnostic gates."""
from __future__ import annotations

import numpy as np
from scipy import stats

from ..schema import DiagnosticGate


def two_way_demean(
    arr: np.ndarray,
    entity_codes: np.ndarray,
    time_codes: np.ndarray,
    *,
    entity_fe: bool = True,
    time_fe: bool = True,
    tol: float = 1e-10,
    max_iter: int = 200,
) -> np.ndarray:
    """Alternating projections (Frisch-Waugh-Lovell) within transformation.

    Exact for balanced panels in 1 step and converges geometrically for unbalanced
    panels without materialising giant dummy matrices.
    """
    x = np.asarray(arr, dtype=np.float64).copy()
    is_1d = x.ndim == 1
    if is_1d:
        x = x[:, None]

    n_ent = int(entity_codes.max()) + 1 if entity_fe and len(entity_codes) else 0
    n_tim = int(time_codes.max()) + 1 if time_fe and len(time_codes) else 0

    if not entity_fe and not time_fe:
        x -= x.mean(axis=0, keepdims=True)
        return x[:, 0] if is_1d else x

    ent_counts = np.bincount(entity_codes, minlength=n_ent).astype(np.float64) if entity_fe else None
    tim_counts = np.bincount(time_codes, minlength=n_tim).astype(np.float64) if time_fe else None

    for _ in range(max_iter):
        prev = x.copy()
        if entity_fe and ent_counts is not None:
            for j in range(x.shape[1]):
                sums = np.bincount(entity_codes, weights=x[:, j], minlength=n_ent)
                means = np.divide(sums, ent_counts, out=np.zeros_like(sums), where=ent_counts > 0)
                x[:, j] -= means[entity_codes]
        if time_fe and tim_counts is not None:
            for j in range(x.shape[1]):
                sums = np.bincount(time_codes, weights=x[:, j], minlength=n_tim)
                means = np.divide(sums, tim_counts, out=np.zeros_like(sums), where=tim_counts > 0)
                x[:, j] -= means[time_codes]
        if not (entity_fe and time_fe):
            break
        if np.max(np.abs(x - prev)) < tol:
            break

    return x[:, 0] if is_1d else x


def ols_fit(
    y: np.ndarray,
    X: np.ndarray,
    *,
    clusters: np.ndarray | None = None,
    dof_absorb: int = 0,
    hac_lags: int | None = None,
) -> dict:
    """Numerically stable OLS with rank check and cluster-robust / HC3 / Newey-West SEs."""
    n, k = X.shape
    df_resid = n - k - dof_absorb
    if df_resid <= 1:
        raise ValueError(f"Insufficient degrees of freedom: n={n}, k={k}, absorbed={dof_absorb}")

    # Rank / conditioning check via SVD
    svals = np.linalg.svd(X, compute_uv=False)
    rank = int(np.sum(svals > max(n, k) * np.finfo(float).eps * (svals[0] if len(svals) else 1.0)))
    if rank < k:
        raise np.linalg.LinAlgError(f"Design matrix rank-deficient: rank={rank} < k={k}")
    cond = float(svals[0] / svals[-1]) if svals[-1] > 0 else float("inf")

    XtX = X.T @ X
    XtX_inv = np.linalg.inv(XtX)
    beta = XtX_inv @ (X.T @ y)
    resid = y - X @ beta

    if clusters is not None:
        uniq_c, inv_c = np.unique(clusters, return_inverse=True)
        G = len(uniq_c)
        if G < 2:
            raise ValueError("Clustered SE requires >= 2 clusters")
        # Cluster score matrix S[g, :] = sum_{i in g} X_i * e_i
        scores = np.zeros((G, k), dtype=np.float64)
        for j in range(k):
            scores[:, j] = np.bincount(inv_c, weights=X[:, j] * resid, minlength=G)
        meat = scores.T @ scores
        # Cameron-Gelbach-Miller small-sample adjustment
        scale = (G / (G - 1.0)) * ((n - 1.0) / max(df_resid, 1))
        vcov = scale * (XtX_inv @ meat @ XtX_inv)
        df_t = G - 1
    elif hac_lags is not None:
        # Newey-West Bartlett kernel HAC covariance (assumes sorted time series)
        Xe = X * resid[:, None]
        meat = Xe.T @ Xe
        L = max(0, int(hac_lags))
        for lag in range(1, min(L, n - 1) + 1):
            w = 1.0 - lag / (L + 1.0)
            gamma = Xe[lag:].T @ Xe[:-lag]
            meat += w * (gamma + gamma.T)
        scale = n / max(df_resid, 1)
        vcov = scale * (XtX_inv @ meat @ XtX_inv)
        df_t = df_resid
    else:
        # HC3 heteroskedasticity-robust SE
        hat = np.einsum("ij,jk,ik->i", X, XtX_inv, X)
        denom = np.clip(1.0 - hat, 1e-4, None)
        u2 = (resid / denom) ** 2
        meat = (X * u2[:, None]).T @ X
        vcov = XtX_inv @ meat @ XtX_inv
        df_t = df_resid

    se = np.sqrt(np.clip(np.diag(vcov), 0.0, None))
    t_stats = np.divide(beta, se, out=np.full_like(beta, np.nan), where=se > 0)
    p_vals = 2.0 * stats.t.sf(np.abs(t_stats), df=max(df_t, 1))
    t_crit = float(stats.t.ppf(0.975, df=max(df_t, 1)))
    ci_low = beta - t_crit * se
    ci_high = beta + t_crit * se

    ss_res = float(np.sum(resid ** 2))
    ss_tot = float(np.sum((y - y.mean()) ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0

    return {
        "beta": beta,
        "se": se,
        "vcov": vcov,
        "t_stats": t_stats,
        "p_vals": p_vals,
        "ci_low": ci_low,
        "ci_high": ci_high,
        "df_t": int(df_t),
        "r2": float(r2),
        "rank": rank,
        "cond": cond,
        "resid": resid,
    }


def make_common_gates(
    *,
    n_obs: int,
    min_obs: int,
    n_entities: int,
    min_entities: int,
    rank_ok: bool,
    se_ok: bool,
    cond: float | None = None,
) -> list[DiagnosticGate]:
    gates = [
        DiagnosticGate(
            name="min_obs",
            passed=n_obs >= min_obs,
            value=n_obs,
            threshold=f">={min_obs}",
        ),
        DiagnosticGate(
            name="min_entities",
            passed=n_entities >= min_entities,
            value=n_entities,
            threshold=f">={min_entities}",
        ),
        DiagnosticGate(
            name="full_rank",
            passed=rank_ok,
            value="ok" if rank_ok else "rank_deficient",
            threshold="full_rank",
        ),
        DiagnosticGate(
            name="uncertainty_estimable",
            passed=se_ok,
            value="ok" if se_ok else "invalid_se",
            threshold="finite_positive_se",
        ),
    ]
    if cond is not None:
        gates.append(
            DiagnosticGate(
                name="conditioning",
                passed=bool(np.isfinite(cond) and cond < 1e10),
                value=round(float(cond), 2) if np.isfinite(cond) else "inf",
                threshold="<1e10",
            )
        )
    return gates
