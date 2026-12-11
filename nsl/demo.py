"""Ground-truth synthetic example, never labelled as experimental validation."""
import numpy as np
from .models import Project,Group,Spectrum,ROI
from .jeol import RawData
from .processing import default_options,process_fids

def demo_project():
    p=Project(title='Synthetic amplitude and shift diagnostics')
    p.groups=[Group(name='Reference',color='#67e8f9'),Group(name='Comparison',color='#fbab67')]
    p.settings['reference_id']=p.groups[0].id
    n=8192;sw=6000.;freq=600e6;t=np.arange(n)/sw;rng=np.random.default_rng(42)
    for gi,g in enumerate(p.groups):
        for rep in range(3):
            delta=.004 if gi else 0.;amplitude=1.6 if gi else 1.
            peaks=[(.8,1.),(1.7,.7),(2.3,.5),(6.95,.4),(8.05,.55),(0.,.3)]
            fid=sum(a*np.exp(2j*np.pi*((ppm+delta)-4.5)*600*t)*np.exp(-np.pi*1.5*t) for ppm,a in peaks)
            if gi:fid+=.025*np.exp(2j*np.pi*(2.85-4.5)*600*t)*np.exp(-np.pi*1.5*t)
            fid=amplitude*fid+rng.normal(0,.002,n)+1j*rng.normal(0,.002,n)
            meta=dict(source_name=f'{g.name}_P{rep+1} (synthetic)',source_path='',source_sha256='',parameters={'recvr_gain':{'value':36}},
                x_sweep_Hz=sw,x_frequency_Hz=freq,offset_ppm=4.5,digital_filter=False,x_sweep_clipped_Hz=sw,referencing_confirmed=True,
                synthetic=True,receiver_gain_correction_applied=False)
            raw=RawData(fid[None,:],meta);o=default_options(raw);o['fft_size']=32768
            s=Spectrum(name=meta['source_name'],group_id=g.id,preparation=f'P{rep+1}',preparation_confirmed=True,color=g.color,metadata=meta)
            s.set_dataset(process_fids(raw,o));p.spectra.append(s)
    p.settings['grid_reference_id']=p.spectra[0].id
    return p
