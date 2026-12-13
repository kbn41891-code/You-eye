"""Reflection at a flat interface between two transparent media: the normal-incidence formula vs the full Fresnel
equations (unpolarised light) with Snell refraction and total internal reflection."""
from __future__ import annotations

import math

from ..models import POSITIVE_INPUTS, Check, Model, register

POSITIVE_INPUTS.update({"n_incident", "n_transmitted"})
_N = {"n_incident": ("1", "refractive index on the incoming side (air 1.000, water 1.333)"),
      "n_transmitted": ("1", "refractive index on the far side (glass ~1.5)")}
_ANGLE = {"incidence_angle": ("rad", "angle from the surface normal")}


def fresnel_rs_rp(n1: float, n2: float, theta: float) -> tuple[float, float, float]:
    """(R_s, R_p, refraction angle); total internal reflection gives (1, 1, pi/2)."""
    s = n1 / n2 * math.sin(theta)
    if s >= 1:
        return 1.0, 1.0, math.pi / 2
    tt = math.asin(s)
    ci, ct = math.cos(theta), math.cos(tt)
    rs = (n1 * ci - n2 * ct) / (n1 * ci + n2 * ct)
    rp = (n2 * ci - n1 * ct) / (n2 * ci + n1 * ct)
    return rs * rs, rp * rp, tt


def _normal(x):
    r = ((x["n_incident"] - x["n_transmitted"]) / (x["n_incident"] + x["n_transmitted"])) ** 2
    return {"reflectance": r, "transmittance": 1 - r}


def _fresnel(x):
    rs, rp, tt = fresnel_rs_rp(x["n_incident"], x["n_transmitted"], x["incidence_angle"])
    r = (rs + rp) / 2
    return {"reflectance": r, "transmittance": 1 - r, "refraction_angle": tt}


def _lossless():
    return Check("non-absorbing, smooth interface", None,
                 "not checkable from inputs: metals and absorbing media need complex indices; rough surfaces scatter")


def _normal_checks(x, y):
    if "incidence_angle" not in x:
        return [Check("near-normal incidence", None, "not checkable: incidence_angle not given"), _lossless()]
    full = _fresnel(x)["reflectance"]
    err = abs(y["reflectance"] - full) / full if full > 0 else 0.0
    return [Check("near-normal incidence (within 5 % of the full Fresnel result)", err < 0.05,
                  f"angle {math.degrees(x['incidence_angle']):.3g} deg: normal formula off by {err * 100:.3g} %"),
            _lossless()]


def _fresnel_checks(x, y):
    n1, n2, th = x["n_incident"], x["n_transmitted"], x["incidence_angle"]
    out = [Check("angle between 0 and 90 deg", 0 <= th < math.pi / 2, f"{math.degrees(th):.4g} deg")]
    if y["refraction_angle"] < math.pi / 2:
        # independent energy check: transmitted power from the amplitude coefficients t_s, t_p
        tt, ci = y["refraction_angle"], math.cos(th)
        ct = math.cos(tt)
        ts, tp = 2 * n1 * ci / (n1 * ci + n2 * ct), 2 * n1 * ci / (n2 * ci + n1 * ct)
        t = n2 * ct / (n1 * ci) * (ts * ts + tp * tp) / 2
        resid = abs(y["reflectance"] + t - 1)
        out.append(Check("energy conserved (R + T = 1 from the amplitude coefficients)", bool(resid < 1e-12),
                         f"residual {resid:.1e}", "conservation"))
    else:
        crit = math.degrees(math.asin(n2 / n1))
        out.append(Check("total internal reflection", True, f"beyond the critical angle {crit:.4g} deg: all light "
                         "reflected (an evanescent wave leaks if another medium is within ~a wavelength)"))
    return out + [_lossless()]


_ASSUME = ["flat interface, plane wave", "isotropic, non-magnetic media", "unpolarised light"]
register(Model(
    "reflectance_normal", "reflectance", "optics", "Reflectance at normal incidence",
    "R = ((n1 - n2) / (n1 + n2))^2;  T = 1 - R", _N, {"reflectance": "1", "transmittance": "1"}, _normal,
    _normal_checks, _ASSUME + ["light arrives along the normal"],
    "Fresnel (1823); Hecht, Optics, 5th ed., sec. 4.6 (reflectance at normal incidence)",
    params={"also_needs": ["incidence_angle"]}))
register(Model(
    "reflectance_fresnel", "reflectance", "optics", "Reflectance, full Fresnel equations with Snell's law",
    "n1 sin(ti) = n2 sin(tt);  r_s = (n1 cos ti - n2 cos tt)/(n1 cos ti + n2 cos tt);  "
    "r_p = (n2 cos ti - n1 cos tt)/(n2 cos ti + n1 cos tt);  R = (r_s^2 + r_p^2)/2", _N | _ANGLE,
    {"reflectance": "1", "transmittance": "1", "refraction_angle": "rad"}, _fresnel, _fresnel_checks, _ASSUME,
    "Fresnel (1823); Hecht, Optics, 5th ed., sec. 4.6 (Fresnel equations, Brewster and critical angles)"))
