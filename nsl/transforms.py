"""Explicit analytical scaling and bounded rigid shift estimation."""
import numpy as np
from scipy.signal import correlate,correlation_lags
from scipy.optimize import minimize_scalar
from .grid import masked_area,region_mask

NORMALIZATIONS=('none','maximum','l2','absolute_area','roi_integral','tsp','least_squares','pqn')
ALIGNMENTS=('none','global','local')

def instrumental_correction(y,metadata,enabled=False):
    if not enabled:return np.array(y,copy=True),dict(status='unvalidated; not applied')
    if metadata.get('receiver_gain_correction_applied'):raise ValueError('Duplicate receiver gain correction prevented.')
    raise ValueError('JEOL receiver gain conversion and stored-data compensation are unvalidated. Instrumental correction is unavailable.')

def normalize(grid,reference,y,method,mask,*,tsp_validated=False):
    if method not in NORMALIZATIONS:raise ValueError('Unknown normalization method.')
    if mask.sum()<2:raise ValueError('Insufficient normalization points.')
    x=reference[mask];v=y[mask]
    if method=='none':factor=1.
    elif method=='maximum':factor=np.max(np.abs(x))/np.max(np.abs(v)) if np.max(np.abs(v))>0 else np.nan
    elif method=='l2':factor=np.linalg.norm(x)/np.linalg.norm(v) if np.linalg.norm(v)>0 else np.nan
    elif method=='absolute_area':
        target=masked_area(grid,reference,mask,True);value=masked_area(grid,y,mask,True);factor=target/value if value>0 else np.nan
    elif method in ('roi_integral','tsp'):
        if method=='tsp' and not tsp_validated:raise ValueError('Confirm TSP concentration, signal integrity, acquisition and matrix suitability.')
        target=masked_area(grid,reference,mask);value=masked_area(grid,y,mask);factor=target/value if value>0 and target>0 else np.nan
    elif method=='least_squares':factor=np.dot(x,v)/np.dot(v,v) if np.dot(v,v)>0 else np.nan
    else:
        # Quotients only where the reference is informative; threshold is numerical, not analytical acceptance.
        threshold=np.max(np.abs(x))*1e-8
        valid=(np.abs(x)>threshold)&(v*x>0)
        q=v[valid]/x[valid]
        factor=1/np.median(q) if len(q)>=3 and np.median(q)>0 else np.nan
    if not np.isfinite(factor) or factor<=0:raise ValueError('Invalid or unstable non-positive normalization factor.')
    scaled=y*factor
    return scaled,dict(method=method,factor=float(factor),n=int(mask.sum()),
        fitting_domain_ppm=[float(grid[mask][0]),float(grid[mask][-1])],
        residual_rmse=float(np.sqrt(np.mean((scaled[mask]-x)**2))),intercept=0.)

def estimate_shift(grid,reference,y,mask,maximum):
    """Return shift ADDED to the comparison ppm axis; y_aligned(p)=y(p-shift).

    Cross-correlation on a uniform grid, with quadratic sub-grid peak estimate.
    All candidates use the same fitting mask trimmed by the requested bound.
    """
    if maximum<0 or not np.isfinite(maximum):raise ValueError('Maximum shift must be finite and non-negative.')
    step=float(np.median(np.diff(grid)))
    if not np.allclose(np.diff(grid),step,rtol=1e-5,atol=1e-12):raise ValueError('Alignment requires a uniform common grid.')
    bound=int(np.floor(maximum/step))
    if maximum==0:return 0.,dict(shift_ppm=0.,bound_ppm=maximum,subgrid=False)
    if bound<1:raise ValueError('Shift bound is smaller than one grid increment; increase FFT size or bound.')
    fit=mask&(grid>=grid[0]+maximum)&(grid<=grid[-1]-maximum)
    if fit.sum()<8:raise ValueError('Insufficient supported alignment points.')
    # Zero outside the fit domain; subtract fit-domain means before correlation.
    a=np.where(fit,reference-reference[fit].mean(),0.);b=np.where(fit,y-y[fit].mean(),0.)
    if np.linalg.norm(a)==0 or np.linalg.norm(b)==0:raise ValueError('Shift is undefined in a flat alignment domain.')
    corr=correlate(a,b,mode='full',method='fft');lags=correlation_lags(len(a),len(b))
    valid=np.flatnonzero(np.abs(lags)<=bound);k=valid[np.argmax(corr[valid])];lag=float(lags[k]);sub=False
    at_bound=abs(lag)==bound
    if not at_bound and 0<k<len(corr)-1:
        curvature=corr[k-1]-2*corr[k]+corr[k+1]
        if curvature<0:
            delta=.5*(corr[k-1]-corr[k+1])/curvature
            if abs(delta)<=1:lag+=float(delta);sub=True
    shift=float(np.clip(lag*step,-maximum,maximum))
    # Refine the correlation using the same physical fitting points for every
    # candidate. This avoids the zero-padding/mean-edge bias of a masked FFT
    # correlation and provides a justified sub-grid estimate.
    xx=reference[fit];xx=xx-xx.mean();nx=np.linalg.norm(xx);positions=grid[fit]
    def objective(s):
        yy=np.interp(positions-s,grid,y);yy-=yy.mean();ny=np.linalg.norm(yy)
        return -float(np.dot(xx/nx,yy/ny)) if ny>0 else 1.
    lo=max(-maximum,shift-2*step);hi=min(maximum,shift+2*step)
    refined=minimize_scalar(objective,bounds=(lo,hi),method='bounded',options={'xatol':step*1e-6})
    if refined.success:
        candidates=[(float(refined.x),float(refined.fun)),(lo,objective(lo)),(hi,objective(hi))]
        shift=min(candidates,key=lambda v:v[1])[0];sub=abs(shift/step-round(shift/step))>1e-5
    at_bound=abs(shift)>=maximum-step*.05
    return shift,dict(shift_ppm=shift,bound_ppm=maximum,subgrid=sub,at_bound=at_bound,n=int(fit.sum()),
        direction='add shift to comparison chemical shift coordinates')

def shifted(grid,y,shift):
    return np.interp(grid-shift,grid,y,left=np.nan,right=np.nan)
