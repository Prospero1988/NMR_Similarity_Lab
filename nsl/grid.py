"""Reference-grid linear interpolation without extrapolation or alignment."""
import numpy as np

def checked_axis(x,y):
    x=np.asarray(x,dtype=np.float64);y=np.asarray(y,dtype=np.float64)
    if x.ndim!=1 or y.shape!=x.shape or len(x)<2:raise ValueError('At least two paired 1D points are required.')
    if not np.isfinite(x).all() or not np.isfinite(y).all():raise ValueError('Non-finite axis or intensities.')
    d=np.diff(x)
    if np.all(d<0):x=x[::-1];y=y[::-1];d=-d[::-1]
    if not np.all(d>0):raise ValueError('Axis must be strictly monotonic without duplicate coordinates.')
    return x,y,dict(points=len(x),low=float(x[0]),high=float(x[-1]),increment=float(np.median(d)),
        uniform=bool(np.allclose(d,np.median(d),rtol=1e-6,atol=1e-12)))

def harmonize(spectra,reference_id):
    validated={s.id:checked_axis(s.arrays['ppm'],s.arrays['processed']) for s in spectra}
    if reference_id not in validated:raise ValueError('Select an included grid reference spectrum.')
    low=max(v[0][0] for v in validated.values());high=min(v[0][-1] for v in validated.values())
    ref=validated[reference_id][0];grid=ref[(ref>=low)&(ref<=high)]
    if len(grid)<2:raise ValueError('Spectra do not have a supported common chemical shift range.')
    values={};roundtrips={};diagnostics={}
    for sid,(x,y,diag) in validated.items():
        values[sid]=np.interp(grid,x,y)
        keep=(x>=grid[0])&(x<=grid[-1]);back=np.interp(x[keep],grid,values[sid])
        error=back-y[keep]
        roundtrips[sid]=(x[keep],error)
        diagnostics[sid]={**diag,'roundtrip_n':int(keep.sum()),'roundtrip_rmse':float(np.sqrt(np.mean(error**2))),
                          'roundtrip_max_abs':float(np.max(np.abs(error)))}
    return grid,values,roundtrips,diagnostics

def region_mask(grid,regions,exclusions=(),require_coverage=True):
    mask=np.zeros(len(grid),bool)
    for a,b in regions:
        a,b=sorted((float(a),float(b)))
        if not np.isfinite([a,b]).all() or a>=b:raise ValueError('Invalid ROI boundaries.')
        if require_coverage and (a<grid[0] or b>grid[-1]):raise ValueError(f'Unsupported ROI {a:g}–{b:g} ppm.')
        mask|=(grid>=a)&(grid<=b)
    for a,b in exclusions:mask&=~((grid>=min(a,b))&(grid<=max(a,b)))
    if mask.sum()<2:raise ValueError('The selected region contains fewer than two supported points.')
    return mask

def runs(mask):
    indices=np.flatnonzero(mask)
    return np.split(indices,np.flatnonzero(np.diff(indices)>1)+1) if len(indices) else []

def masked_area(grid,y,mask,absolute=False):
    from scipy.integrate import trapezoid
    return float(sum(trapezoid(np.abs(y[i]) if absolute else y[i],x=grid[i]) for i in runs(mask) if len(i)>1))
