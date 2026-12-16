"""GUI-independent comparison engine with explicit domains and replicate hierarchy."""
from __future__ import annotations
from dataclasses import dataclass,field
from itertools import combinations
from collections import defaultdict
from copy import deepcopy
import numpy as np
from .models import now
from .grid import harmonize,region_mask,runs
from .metrics import metrics,summary
from .transforms import normalize,estimate_shift,shifted,instrumental_correction

@dataclass
class Analysis:
    fingerprint:str
    at:str=field(default_factory=now)
    grid:np.ndarray=field(default_factory=lambda:np.array([]))
    rows:list=field(default_factory=list)
    summaries:list=field(default_factory=list)
    interpolation:list=field(default_factory=list)
    transformations:list=field(default_factory=list)
    qc:list=field(default_factory=list)
    modes:dict=field(default_factory=dict)
    labels:dict=field(default_factory=dict)
    reference:str=''
    reference_values:np.ndarray|None=None
    axes:dict=field(default_factory=dict)
    configuration:dict=field(default_factory=dict)
    attribution:list=field(default_factory=list)

def preparation_arrays(spectra,values):
    buckets=defaultdict(list)
    for s in spectra:buckets[(s.group_id,s.preparation)].append(values[s.id])
    return {f'prep:{g}:{p}':np.mean(a,axis=0) for (g,p),a in buckets.items()}

def group_arrays(spectra,preps):
    return {f'group:{gid}':np.mean([a for key,a in preps.items() if key.startswith(f'prep:{gid}:')],axis=0)
            for gid in dict.fromkeys(s.group_id for s in spectra)}

def _qc(result,severity,code,text):result.qc.append(dict(severity=severity,code=code,message=text))

def analyze(project):
    p=deepcopy(project);result=Analysis(p.fingerprint(),configuration=p.settings.copy())
    spectra=[s for s in p.spectra if s.include]
    if len(spectra)<2:raise ValueError('Include at least two spectra.')
    if any(not s.group_id or not s.preparation.strip() for s in spectra):raise ValueError('Assign each spectrum to a group and preparation.')
    group_map={g.id:g for g in p.groups}
    if any(s.group_id not in group_map for s in spectra):raise ValueError('Spectrum points to a missing group.')
    conditions={(group_map[s.group_id].condition,group_map[s.group_id].concentration) for s in spectra}
    if len(conditions)>1 and not p.settings['cross_conditions_confirmed']:
        raise ValueError('Different conditions/concentrations: explicitly confirm the cross-condition comparison.')
    grid_id=p.settings['grid_reference_id'] or spectra[0].id
    grid,original,roundtrips,axes=harmonize(spectra,grid_id);result.grid=grid;result.axes=axes
    preps=preparation_arrays(spectra,original);groups=group_arrays(spectra,preps)
    for s in spectra:result.labels[s.id]=s.name
    for key in preps:result.labels[key]=group_map[key.split(':')[1]].name+' / '+key.split(':',2)[2]
    for key in groups:result.labels[key]=group_map[key.split(':')[1]].name+' mean'
    reference_kind=p.settings['reference_kind'];reference_id=p.settings['reference_id']
    reference_key=f'group:{reference_id}' if reference_kind=='group' else reference_id
    candidates={**original,**groups}
    if reference_key not in candidates:raise ValueError('Select an included reference spectrum or group.')
    reference=candidates[reference_key];result.reference=reference_key;result.reference_values=reference.copy()
    exclusions=[(r.low,r.high) for r in p.rois if r.enabled and r.kind=='exclude']
    atomic={r.name:[(r.low,r.high)] for r in p.rois if r.enabled and r.kind=='analysis'}
    if len(atomic)!=len([r for r in p.rois if r.enabled and r.kind=='analysis']):raise ValueError('Use unique ROI names.')
    if not atomic:raise ValueError('Enable at least one analytical ROI.')
    regions=dict(atomic)
    for name,ids in p.combined.items():
        bounds=[(r.low,r.high) for r in p.rois if r.id in ids and r.enabled and r.kind=='analysis']
        if bounds:regions[name]=bounds
    masks={}
    for name,bounds in regions.items():
        try:masks[name]=region_mask(grid,bounds,exclusions)
        except ValueError as exc:_qc(result,'error','ROI_COVERAGE',f'{name}: {exc}')
    if not masks:raise ValueError('No fully supported analytical ROI remains. Review ROI coverage.')
    allmask=np.logical_or.reduce(list(masks.values()))
    maxshift=float(p.settings['max_shift_ppm'])
    # Every mode uses identical boundary-supported points, including unaligned A/B.
    supported=(grid>=grid[0]+maxshift)&(grid<=grid[-1]-maxshift) if p.settings['alignment']!='none' else np.ones(len(grid),bool)
    masks={name:mask&supported for name,mask in masks.items()}
    if any(mask.sum()<2 for mask in masks.values()):raise ValueError('Alignment support removes a complete ROI.')
    norm_regions=p.settings['normalization_regions'] or list(sum([bounds for name,bounds in atomic.items() if name in masks],[]))
    norm_exclusions=exclusions+p.settings['normalization_exclusions']
    norm_method=p.settings['normalization']
    if norm_method=='tsp':norm_regions=[p.settings['tsp_region']]
    norm_error=None
    try:normmask=region_mask(grid,norm_regions,norm_exclusions)
    except ValueError as exc:normmask=allmask.copy();norm_error=str(exc)
    level=p.settings['transform_level']
    if level not in ('spectrum','preparation','group'):raise ValueError('Unknown transformation level.')
    units=original if level=='spectrum' else preps if level=='preparation' else groups
    for s in spectra:instrumental_correction(original[s.id],s.metadata,p.settings.get('instrumental_correction',False))
    _qc(result,'warning','GAIN_UNVALIDATED','Receiver gain conversion and acquisition-level compensation are unvalidated; no instrumental intensity correction applied.')
    _qc(result,'info','ORDER',f'Order: JDF → apodisation/FFT → phase → explicit baseline/referencing → reference-grid interpolation → {level}-level analytical normalization → rigid alignment → technical/preparation/group averaging as applicable. Referencing is performed in processing before interpolation.')
    _qc(result,'info','DENOMINATOR','All modes use the same original processed reference amplitude range on the same supported ROI points. No baseline intercept is fitted.')
    _qc(result,'info','PRESET','Semaglutide ROI preset originates from WET180; WATERGATE applicability requires analyst review.')
    hashes=[s.metadata.get('source_sha256') for s in spectra if s.metadata.get('source_sha256')]
    if len(set(hashes))<len(hashes):_qc(result,'warning','DUPLICATE','Identical source SHA256 appears more than once; no spectrum was excluded.')
    for gid in dict.fromkeys(s.group_id for s in spectra):
        n=sum(key.startswith(f'prep:{gid}:') for key in preps)
        if n<3:_qc(result,'warning','REPLICATES',f'{group_map[gid].name}: {n} independent preparation(s); descriptive variability is limited.')
    for s in spectra:
        if not s.preparation_confirmed:_qc(result,'warning','PREPARATION',f'{s.name}: independent preparation assignment requires confirmation.')
        if not s.metadata.get('referencing_confirmed'):_qc(result,'warning','REFERENCING',f'{s.name}: chemical shift referencing has not been confirmed.')
        if not s.options.get('baseline_enabled'):_qc(result,'info','BASELINE',f'{s.name}: no baseline subtraction applied; inspect residual baseline.')
        if s.options.get('baseline_solvent_tail'):_qc(result,'warning','SOLVENT_MODEL',f'{s.name}: inherited presaturation-tail correction enabled; WATERGATE suitability is analyst-assessed, not laboratory-validated.')
    for key in ('recvr_gain','scans','x_acq_duration','x_sweep','x_points','x_freq','temp_get','digital_filter','relaxation_delay','irr_mode'):
        vals=[s.metadata.get('parameters',{}).get(key,{}).get('value') for s in spectra]
        if any(v is None for v in vals):_qc(result,'warning','METADATA_MISSING',f'{key}: missing in at least one spectrum.')
        if len(set(map(str,vals)))>1:_qc(result,'warning','ACQUISITION_DIFF',f'{key} differs between spectra: '+', '.join(map(str,vals)))
    for s in spectra:
        rx,error=roundtrips[s.id]
        for region,bounds in {'Global':[(grid[0],grid[-1])],**regions}.items():
            try:rmask=region_mask(rx,bounds,exclusions,False)
            except ValueError:continue
            e=error[rmask]
            result.interpolation.append(dict(spectrum=s.name,id=s.id,region=region,n=len(e),rmse=float(np.sqrt(np.mean(e*e))),max_abs=float(np.max(np.abs(e)))))
    denom={}
    for name,mask in masks.items():
        dm=mask
        if p.settings['denominator_policy']=='historical_aromatic' and 'aromatic' in name.lower():
            dm=region_mask(grid,[p.settings['historical_aromatic']],exclusions)&supported
        denom[name]=float(np.ptp(reference[dm]))
    for mode,do_norm,do_align in [('A',False,False),('B',True,False),('C',False,True),('D',True,True)]:
        transformed={};records=[]
        try:
            if do_norm and norm_error:raise ValueError(norm_error)
            for key,y in units.items():
                z,rec=normalize(grid,reference,y,norm_method if do_norm else 'none',normmask,tsp_validated=p.settings['tsp_validated'])
                transformed[key]=z;records.append(dict(mode=mode,entity=key,label=result.labels[key],scope=level,region='Global',**rec,shift_ppm=0.))
            if do_align and p.settings['alignment']=='global':
                for key,z in list(transformed.items()):
                    shift,diag=estimate_shift(grid,reference,z,allmask,maxshift)
                    transformed[key]=shifted(grid,z,shift)
                    rec=next(r for r in records if r['entity']==key);rec.update(diag)
                    fit=allmask&supported
                    rec['alignment_rmse_before']=float(np.sqrt(np.mean((z[fit]-reference[fit])**2)))
                    rec['alignment_rmse_after']=float(np.sqrt(np.mean((transformed[key][fit]-reference[fit])**2)))
                    if diag.get('at_bound'):_qc(result,'warning','SHIFT_BOUND',f'Mode {mode}, {rec["label"]}: shift estimate reaches the configured bound.')
            result.transformations.extend(records)
        except ValueError as exc:
            _qc(result,'error',f'MODE_{mode}',str(exc));result.modes[mode]={'error':str(exc)};continue
        mode_regions={}
        local_cache={}
        if do_align and p.settings['alignment']=='local':
            # One rigid shift per user ROI, estimated using surrounding spectral data.
            try:
                for name,bounds in atomic.items():
                    if name not in masks:continue
                    fitbounds=[(max(grid[0],a-maxshift),min(grid[-1],b+maxshift)) for a,b in bounds]
                    fitmask=region_mask(grid,fitbounds,exclusions)
                    local_cache[name]={}
                    for key,z in transformed.items():
                        shift,diag=estimate_shift(grid,reference,z,fitmask,maxshift)
                        local_cache[name][key]=shifted(grid,z,shift)
                        comparemask=masks[name]
                        result.transformations.append(dict(mode=mode,entity=key,label=result.labels[key],scope=level,region=name,method='local rigid alignment',factor=1.,
                            alignment_rmse_before=float(np.sqrt(np.mean((z[comparemask]-reference[comparemask])**2))),
                            alignment_rmse_after=float(np.sqrt(np.mean((local_cache[name][key][comparemask]-reference[comparemask])**2))),**diag))
            except ValueError as exc:
                _qc(result,'error',f'MODE_{mode}',str(exc));result.modes[mode]={'error':str(exc)};continue
        for name,mask in masks.items():
            current=transformed
            segment_ids=np.full(len(grid),-1,dtype=int)
            if local_cache:
                current={key:np.full(len(grid),np.nan) for key in transformed}
                # Priority follows stored atomic ROI order; overlap is assigned once, never summed.
                assigned=np.zeros(len(grid),bool)
                for i,(atomic_name,bounds) in enumerate(atomic.items()):
                    if atomic_name not in local_cache:continue
                    part=region_mask(grid,bounds,exclusions)&mask&~assigned
                    if not part.any():continue
                    for key in current:current[key][part]=local_cache[atomic_name][key][part]
                    segment_ids[part]=i;assigned|=part
                if np.any(mask&~assigned):raise ValueError('Local ROI segments do not cover the requested analytical domain.')
            else:
                for i,index in enumerate(runs(mask)):segment_ids[index]=i
            if level=='spectrum':
                sp=current;pp=preparation_arrays(spectra,sp);gg=group_arrays(spectra,pp)
            elif level=='preparation':
                sp=original;pp=current;gg=group_arrays(spectra,pp)
            else:sp=original;pp=preps;gg=current
            entities={**sp,**pp,**gg}
            if any(not np.isfinite(a[mask]).all() for a in entities.values()):raise ValueError('Transformation produced unsupported ROI intensities.')
            variabilities={}
            for key in gg:
                gid=key.split(':')[1];stack=np.array([v for k,v in pp.items() if k.startswith(f'prep:{gid}:')])
                variabilities[key]=dict(n=len(stack),sd=np.std(stack,axis=0,ddof=1) if len(stack)>1 else None,
                    minimum=np.min(stack,axis=0),maximum=np.max(stack,axis=0),median=np.median(stack,axis=0))
            if level=='group' and (do_norm or do_align):
                # Original preparation variability cannot be drawn around a
                # transformed group mean as though it had been transformed.
                variabilities={}
            mode_regions[name]=dict(mask=mask,segments=segment_ids,values=entities,variability=variabilities,
                denominator=denom[name],local_segments=bool(local_cache),
                original_entities=list(sp) if level!='spectrum' else [])
            def add(kind,a,b):
                unchanged=level=='group' and not a.startswith('group:') and not b.startswith('group:') or level=='preparation' and a in sp and b in sp
                row=dict(mode=mode,region=name,kind=kind,x=a,y=b,x_label=result.labels[a],y_label=result.labels[b],
                    normalization=norm_method if do_norm and not unchanged else 'none',alignment=p.settings['alignment'] if do_align and not unchanged else 'none',scope=level,
                    denominator_policy=p.settings['denominator_policy'],**metrics(entities[a][mask],entities[b][mask],denom[name]))
                result.rows.append(row);return row
            for a,b in combinations(gg,2):
                residual=(gg[b]-gg[a]);total_sse=float(np.sum(residual[mask]**2));total_sae=float(np.sum(np.abs(residual[mask])));assigned=np.zeros(len(grid),bool)
                for component,bounds in atomic.items():
                    if component not in masks:continue
                    part=masks[component]&mask&~assigned
                    if not part.any():continue
                    sse=float(np.sum(residual[part]**2));sae=float(np.sum(np.abs(residual[part])))
                    result.attribution.append(dict(mode=mode,region=name,component=component,x_label=result.labels[a],y_label=result.labels[b],n=int(part.sum()),
                        sse=sse,sae=sae,sse_percent=100*sse/total_sse if total_sse>0 else None,sae_percent=100*sae/total_sae if total_sae>0 else None))
                    assigned|=part
            for a,b in combinations(sp,2):add('individual',a,b)
            for gid in dict.fromkeys(s.group_id for s in spectra):
                keys=[k for k in pp if k.startswith(f'prep:{gid}:')]
                rows=[add('within_preparation',a,b) for a,b in combinations(keys,2)]
                result.summaries.append(dict(mode=mode,region=name,group=group_map[gid].name,n_preparations=len(keys),**summary(rows)))
            for a,b in combinations(gg,2):
                if b==reference_key:a,b=b,a
                add('group_mean',a,b)
            for a,b in combinations(pp,2):
                if a.split(':')[1]!=b.split(':')[1]:add('between_preparation',a,b)
            if reference_key in entities:
                for key in sp:
                    if key!=reference_key:add('reference_vs_all',reference_key,key)
            # Flag relative interpolation error without inventing a pass/fail threshold.
            between=[r for r in result.rows if r['mode']==mode and r['region']==name and r['kind']=='group_mean']
            for row in between:
                if any(i['region']==name and i['rmse']>=row['rmse'] and i['rmse']>0 for i in result.interpolation):
                    _qc(result,'warning','INTERPOLATION_CONTEXT',f'Mode {mode}, {name}: at least one round-trip RMSE is >= the group-mean RMSE. Inspect interpolation error.')
        result.modes[mode]=dict(regions=mode_regions,normalization=norm_method if do_norm else 'none',
            alignment=p.settings['alignment'] if do_align else 'none',scope=level)
        if local_cache:
            result.modes[mode]['full_view_error']='Local ROI alignment does not define a continuous spectrum outside the ROIs.'
        else:
            # Presentation-only data: reuse the already transformed full arrays.
            # Do not extend ROI metrics or refit normalization/alignment on zoom.
            first=next(iter(mode_regions.values()));display_mask=supported.copy()
            for value in first['values'].values():display_mask&=np.isfinite(value)
            segment_ids=np.full(len(grid),-1,dtype=int)
            for i,index in enumerate(runs(display_mask)):segment_ids[index]=i
            result.modes[mode]['full_view']={**first,'mask':display_mask,'segments':segment_ids}
        if level=='group' and (do_norm or do_align):_qc(result,'info','GROUP_SCOPE',f'Mode {mode}: only group means are transformed. Individual/preparation comparisons remain original. Preparation variability envelopes are omitted for transformed group means.')
    _qc(result,'warning','INTERPRETATION','Similarity metrics and within-group descriptive variability do not establish identity, equivalence, a validated acceptance interval or regulatory acceptance. Shifts do not uniquely identify pH changes.')
    return result

def local_similarity(grid,x,y,width,denominator,mask=None):
    if not np.isfinite(width) or width<=0:raise ValueError('Window width must be positive.')
    mask=np.ones(len(grid),bool) if mask is None else mask
    rows=[]
    for center in np.arange(grid[0]+width/2,grid[-1]-width/2,width/4):
        domain=(grid>=center-width/2)&(grid<=center+width/2)
        if not np.all(mask[domain]):continue
        keep=mask&domain
        if keep.sum()<3:continue
        row=dict(ppm=float(center),**metrics(x[keep],y[keep],denominator));rows.append(row)
    return rows

def multivariate(values,mask):
    from scipy.cluster.hierarchy import linkage
    ids=list(values);a=np.array([values[k][mask] for k in ids],dtype=float)
    if len(a)<2:raise ValueError('At least two spectra are required.')
    centered=a-a.mean(axis=0);u,s,vt=np.linalg.svd(centered,full_matrices=False)
    total=np.sum(s*s)
    return dict(ids=ids,scores=u[:,:2]*s[:2],explained=s[:2]**2/total if total>0 else np.zeros(min(2,len(s))),
                linkage=linkage(a,method='average',metric='euclidean'),centering='column mean',scaling='none',distance='Euclidean; average linkage')
