"""DOSY Lab dispersive tail basis adapted from bin/core.py (MIT).

This is a presaturation model, not a validated WATERGATE correction. Explicit
analyst confirmation, centre and peak-free masks on both sides are required.
"""
import numpy as np
from .processing import baseline_mask

def baseline_fit_with_tail(ppm, real, regions, degree, center):
    if center is None or not np.isfinite(center):raise ValueError('Enter the solvent centre in ppm.')
    core, reach = .15, 1.5
    mask=baseline_mask(ppm,regions)
    if any(min(a,b)<center+core and max(a,b)>center-core for a,b in regions):
        raise ValueError('Baseline mask crosses the solvent core (±0.15 ppm).')
    for lo,hi in ((center-reach,center-core),(center+core,center+reach)):
        if np.count_nonzero(mask&(ppm>=lo)&(ppm<=hi))<2:
            raise ValueError('Select peak-free baseline on both solvent wings, 0.15–1.50 ppm from centre.')
    x=2*(ppm-(ppm.min()+ppm.max())/2)/np.ptp(ppm)
    distance=ppm-center
    tail=distance/np.maximum(np.abs(distance),core)**2
    full=np.column_stack((np.polynomial.legendre.legvander(x,degree),tail))
    design=full[mask];condition=float(np.linalg.cond(design))
    if mask.sum()<=full.shape[1] or not np.isfinite(condition) or condition>1e10:
        raise ValueError('Insufficient or unstable solvent-tail baseline mask.')
    coefficients=np.linalg.lstsq(design,real[:,mask].T,rcond=None)[0].T
    return coefficients@full.T,dict(condition=condition,points=int(mask.sum()),coefficients=coefficients.tolist(),
        fit_range_ppm=[float(ppm[mask].min()),float(ppm[mask].max())],solvent_tail_center_ppm=center,
        solvent_core_halfwidth_ppm=core,model='DOSY Lab presaturation dispersive tail; WATERGATE suitability analyst-confirmed only')
