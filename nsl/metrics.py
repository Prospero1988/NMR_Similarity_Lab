"""Float64 similarity metrics. Undefined values are None with explicit reasons."""
import numpy as np

def metrics(x,y,denominator):
    x=np.asarray(x,dtype=np.float64);y=np.asarray(y,dtype=np.float64)
    if x.ndim!=1 or y.shape!=x.shape or len(x)<2:raise ValueError('Metrics require at least two paired spectral points.')
    if not np.isfinite(x).all() or not np.isfinite(y).all():raise ValueError('Metrics require finite intensities.')
    d=y-x;xm=x-x.mean();ym=y-y.mean();nx=np.linalg.norm(x);ny=np.linalg.norm(y)
    vx=np.linalg.norm(xm);vy=np.linalg.norm(ym);why={}
    pearson=float(np.clip(np.dot(xm/vx,ym/vy),-1,1)) if vx>0 and vy>0 else None
    cosine=float(np.clip(np.dot(x/nx,y/ny),-1,1)) if nx>0 and ny>0 else None
    if pearson is None:why['pearson']='Zero variance'
    if cosine is None:why['cosine']='Zero norm'
    mad=float(np.mean(np.abs(d)));rmse=float(np.sqrt(np.mean(d*d)))
    pct=100*mad/denominator if np.isfinite(denominator) and denominator>0 else None
    if pct is None:why['mad_pct']='Zero or invalid designated reference range'
    return dict(n=len(x),pearson=pearson,cosine=cosine,rmse=rmse,mad=mad,mad_pct=pct,
                denominator=float(denominator),undefined=why,sse=float(np.dot(d,d)),sae=float(np.abs(d).sum()))

def summary(rows):
    result={'pairs':len(rows)}
    for key in ('pearson','cosine','rmse','mad','mad_pct'):
        a=np.array([r[key] for r in rows if r[key] is not None],dtype=float)
        result[key]=dict(n=len(a),minimum=float(a.min()) if len(a) else None,maximum=float(a.max()) if len(a) else None,
            mean=float(a.mean()) if len(a) else None,median=float(np.median(a)) if len(a) else None,
            sd=float(a.std(ddof=1)) if len(a)>1 else None)
    return result
