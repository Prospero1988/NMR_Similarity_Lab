"""Separate raw, processed and analytical state with deterministic fingerprints."""
from __future__ import annotations
from dataclasses import dataclass,field,asdict
from datetime import datetime,timezone
from uuid import uuid4
import hashlib,json
import numpy as np
from . import __version__

def uid():return uuid4().hex[:12]
def now():return datetime.now(timezone.utc).isoformat()
@dataclass
class ROI:
    name:str
    low:float
    high:float
    id:str=field(default_factory=uid)
    enabled:bool=True
    kind:str='analysis'
    def __post_init__(self):
        if not np.isfinite([self.low,self.high]).all() or self.low>=self.high:raise ValueError('ROI requires finite low < high.')

def default_rois():
    return [ROI(n,a,b) for n,a,b in [('API – methyl',.54,1.01),('API – aliphatic',1.29,3.20),
        ('API – aromatic',7.54,8.86),('Phenol',6.82,7.08),('Propylene glycol',1.02,1.27)]]
@dataclass
class Group:
    name:str='Group'
    id:str=field(default_factory=uid)
    parent_id:str=''
    condition:str=''
    concentration:str=''
    product:str=''
    batch:str=''
    color:str='#67e8f9'
@dataclass
class Spectrum:
    name:str='Spectrum'
    id:str=field(default_factory=uid)
    group_id:str=''
    preparation:str='P01'
    preparation_confirmed:bool=False
    include:bool=True
    visible:bool=True
    exclusion_reason:str=''
    color:str='#67e8f9'
    metadata:dict=field(default_factory=dict)
    options:dict=field(default_factory=dict)
    diagnostics:dict=field(default_factory=dict)
    history:list=field(default_factory=list)
    arrays:dict=field(default_factory=dict,repr=False)
    def set_dataset(self,ds):
        self.options=ds.options;self.diagnostics=ds.diagnostics
        self.arrays.update(fid=ds.raw.fid,ppm=ds.ppm,phased=ds.phased,baseline=ds.baseline,processed=ds.spectrum.real[0])
        self.history.append(dict(at=now(),options=ds.options.copy()))
    def dataset(self):
        from .jeol import RawData
        from .processing import Dataset
        return Dataset(RawData(self.arrays['fid'],self.metadata),self.arrays['ppm'],self.arrays['phased'],
                       self.arrays['baseline'],self.arrays['processed'][None,:].astype(complex),self.options,self.diagnostics)

def default_settings():
    return dict(normalization='l2',alignment='global',max_shift_ppm=.02,transform_level='spectrum',
        normalization_regions=[],normalization_exclusions=[],tsp_region=[-.05,.05],tsp_validated=False,
        denominator_policy='reference_region',historical_aromatic=[7.54,8.86],cross_conditions_confirmed=False,
        window_ppm=.1,reference_kind='group',reference_id='',grid_reference_id='',instrumental_correction=False)
@dataclass
class Project:
    title:str='NMR Similarity Lab'
    objective:str='Diagnostic comparison of processed 1D NMR spectra'
    groups:list[Group]=field(default_factory=list)
    spectra:list[Spectrum]=field(default_factory=list)
    rois:list[ROI]=field(default_factory=default_rois)
    combined:dict=field(default_factory=dict)
    settings:dict=field(default_factory=default_settings)
    figure_presets:dict=field(default_factory=dict)
    history:list=field(default_factory=list)
    created:str=field(default_factory=now)
    def __post_init__(self):
        if not self.combined:self.combined={'Combined API':[r.id for r in self.rois[:3]]}
    def state(self):
        value=asdict(self)
        for s in value['spectra']:s.pop('arrays')
        return value
    def fingerprint(self):
        state=self.state();state.pop('figure_presets',None)
        for g in state['groups']:g.pop('color',None)
        for s in state['spectra']:
            for key in ('visible','color'):s.pop(key,None)
        h=hashlib.sha256(json.dumps(state,sort_keys=True,ensure_ascii=False,allow_nan=False).encode())
        h.update(__version__.encode())
        for s in self.spectra:
            for key in ('ppm','processed','fid'):
                a=np.ascontiguousarray(s.arrays[key]);h.update(str(a.shape).encode());h.update(a.tobytes())
        return h.hexdigest()

def import_spectrum(path,group_id='',preparation='P01',confirmed=False):
    from .jeol import read_jdf
    from .processing import initial_dataset
    raw=read_jdf(path);ds=initial_dataset(raw)
    s=Spectrum(name=raw.metadata['source_name'].removesuffix('_wgh_perfect_echo-1-1.jdf'),group_id=group_id,
               preparation=preparation,preparation_confirmed=confirmed,metadata=raw.metadata)
    s.set_dataset(ds);return s
