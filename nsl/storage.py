"""Portable ZIP projects, JSON configuration and non-pickle NumPy arrays."""
from pathlib import Path
from dataclasses import asdict
import io,json,os,tempfile,zipfile,hashlib
import numpy as np
from .models import Project,Group,Spectrum,ROI
from . import __version__

def save_project(project,path):
    path=Path(path)
    if path.suffix.lower()!='.nsl':raise ValueError('Use the .nsl project extension.')
    state=project.state();manifest={}
    fd,tmp=tempfile.mkstemp(prefix='nsl-',suffix='.tmp',dir=path.parent);os.close(fd)
    try:
        with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
            for i,s in enumerate(project.spectra):
                state['spectra'][i]['array_entries']={}
                for key,a in s.arrays.items():
                    name=f'arrays/{i}/{key}.npy';buf=io.BytesIO();np.save(buf,a,allow_pickle=False);blob=buf.getvalue()
                    z.writestr(name,blob);manifest[name]=hashlib.sha256(blob).hexdigest();state['spectra'][i]['array_entries'][key]=name
            z.writestr('project.json',json.dumps(dict(schema=1,software=__version__,project=state,sha256=manifest),ensure_ascii=False,allow_nan=False))
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def load_project(path):
    with zipfile.ZipFile(path) as z:
        if sum(i.file_size for i in z.infolist())>4*1024**3:raise ValueError('Project exceeds the 4 GiB safety limit.')
        header=json.loads(z.read('project.json'));state=header['project']
        if header['schema']!=1:raise ValueError('Unsupported project schema.')
        state['groups']=[Group(**g) for g in state['groups']];state['rois']=[ROI(**r) for r in state['rois']]
        spectra=[]
        for s in state['spectra']:
            entries=s.pop('array_entries');arrays={}
            for key,name in entries.items():
                blob=z.read(name)
                if hashlib.sha256(blob).hexdigest()!=header['sha256'][name]:raise ValueError('Project array checksum mismatch.')
                a=np.load(io.BytesIO(blob),allow_pickle=False);a.setflags(write=False);arrays[key]=a
            spectra.append(Spectrum(**s,arrays=arrays))
        state['spectra']=spectra
    return Project(**state)

def save_configuration(project,path):
    state=project.state()
    Path(path).write_text(json.dumps(dict(software=__version__,configuration=state),ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
