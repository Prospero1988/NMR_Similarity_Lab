"""Build a private, self-contained Windows deployment without changing input data.

Prepare .build-cache/wheelhouse and the official signed Python installer first.
The .nsl project embeds all arrays; authentic JDF backups use relative paths.
No laboratory data are added to the source repository or uploaded anywhere.
"""
from __future__ import annotations
from pathlib import Path
from collections import Counter
import argparse,hashlib,json,shutil,subprocess,sys,time
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from nsl import __version__
from nsl.models import now
from nsl.storage import load_project,save_project
from nsl.processing import process_fids
from nsl.jeol import RawData,read_jdf
from nsl.batch import copy_processing_options,BASELINE_KEYS
from nsl.analysis import analyze
from nsl.reports import export_csv,export_xlsx
from tools.render_manual import render_manual

INSTALLER_SHA256='67b5635e80ea51072b87941312d00ec8927c4db9ba18938f7ad2d27b328b95fb'

def sha256(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def write_manifest(root):
    records={p.relative_to(root).as_posix():sha256(p) for p in sorted(root.rglob('*'))
             if p.is_file() and p.name!='MANIFEST.sha256'}
    (root/'MANIFEST.sha256').write_text(''.join(f'{digest}  {name}\n' for name,digest in records.items()),encoding='utf-8')
    return records

def make_stage(project_file,output=None):
    repo=Path(__file__).resolve().parents[1];project_file=Path(project_file).resolve();original_hash=sha256(project_file)
    cache=repo/'.build-cache';installer=cache/'python-3.12.10-amd64.exe';wheels=cache/'wheelhouse'
    if not installer.is_file() or sha256(installer)!=INSTALLER_SHA256:raise ValueError('Missing or incorrect official Python installer.')
    from packaging.utils import parse_wheel_filename,canonicalize_name
    found={str(parse_wheel_filename(p.name)[0]):str(parse_wheel_filename(p.name)[1]) for p in wheels.glob('*.whl')}
    for line in (repo/'requirements-lock.txt').read_text(encoding='utf-8-sig').splitlines():
        if not line or line.startswith('#'):continue
        name,version=line.split('==')
        if found.get(canonicalize_name(name))!=version:raise ValueError('Missing pinned offline wheel: '+line)
    project=load_project(project_file)
    counts=Counter(next(g.name for g in project.groups if g.id==s.group_id) for s in project.spectra)
    if counts!={'RD-1355':3,'RD-838':3}:raise ValueError('The requested deployment must contain RD-1355 and RD-838, three preparations each.')
    if any(not s.preparation_confirmed for s in project.spectra):raise ValueError('Preparation independence must already be confirmed in the source project.')
    source=next((s for s in project.spectra if s.options.get('baseline_regions')),None)
    if source is None:raise ValueError('No existing analyst-selected baseline masks are available.')
    stage=Path(output).resolve() if output else repo/'dist'/f'NMR_Similarity_Lab_{__version__}_Windows_x64'
    if stage.exists():raise FileExistsError('Refusing to overwrite an existing deployment folder: '+str(stage))
    stage.mkdir(parents=True)
    ignore=shutil.ignore_patterns('__pycache__','*.pyc','requirements')
    for directory in ('nsl','tools','tests','docs','licenses'):shutil.copytree(repo/directory,stage/directory,ignore=ignore)
    for name in ('Start_NMR_Similarity_Lab.bat','START_TUTAJ.txt','README.md','CHANGELOG.md','LICENSE','THIRD_PARTY.md',
                 'requirements.txt','requirements-lock.txt','pyproject.toml'):
        shutil.copy2(repo/name,stage/name)
    for name in ('projects','data/watergate','reports','installers'): (stage/name).mkdir(parents=True,exist_ok=True)
    shutil.copytree(wheels,stage/'wheelhouse');shutil.copy2(installer,stage/'installers'/installer.name)
    render_manual(stage/'docs/USER_MANUAL_PL.md',stage/'INSTRUKCJA_PL.html')
    baseline_options=dict(source.options);baseline_id=source.id;identities=[]
    for s in project.spectra:
        original=Path(s.metadata['source_path']);target=stage/'data/watergate'/original.name
        if target.exists():raise ValueError('Duplicate source file name in package.')
        before=sha256(original)
        if before!=s.metadata['source_sha256']:raise ValueError('Source file checksum no longer matches project: '+original.name)
        raw=read_jdf(original);np.testing.assert_array_equal(raw.fid,s.arrays['fid'])
        shutil.copy2(original,target)
        if sha256(target)!=before or sha256(original)!=before:raise ValueError('Source/backup checksum mismatch.')
        individual_before={k:v for k,v in s.options.items() if k not in BASELINE_KEYS}
        options=copy_processing_options(s.options,baseline_source=baseline_options,baseline_only=True)
        ds=process_fids(RawData(s.arrays['fid'],s.metadata),options,[(r.low,r.high) for r in project.rois if r.enabled and r.kind=='analysis'])
        s.set_dataset(ds)
        if {k:v for k,v in s.options.items() if k not in BASELINE_KEYS}!=individual_before:raise ValueError('Individual processing changed during baseline-only copy.')
        s.metadata.update(source_path='../data/watergate/'+original.name,source_path_base='project_directory',fid_embedded=True)
        identities.append(dict(id=s.id,name=s.name,preparation=s.preparation,source_sha256=before,
            relative_jdf=s.metadata['source_path'],fft_size=s.diagnostics['nfft'],baseline_regions=s.options['baseline_regions'],
            phase0_deg=s.options['phase0_deg'],phase1_deg=s.options['phase1_deg'],ppm_shift=s.options['ppm_shift']))
    project.history.append(dict(at=now(),operation='deployment baseline-only copy to all six spectra',source_spectrum=baseline_id,
        mask_policy='same analyst-selected ppm masks; independent baseline fit per spectrum; individual phase/referencing retained'))
    packaged=stage/'projects/RD-1355vsRD-838.nsl';save_project(project,packaged)
    if load_project(packaged).fingerprint()!=project.fingerprint():raise ValueError('Portable project round-trip failed.')
    result=analyze(project)
    if any('error' in mode for mode in result.modes.values()):raise ValueError('A comparison mode is unavailable in the deployment project.')
    export_csv(stage/'reports/initial_metrics.csv',project,result);export_xlsx(stage/'reports/initial_results.xlsx',project,result)
    (stage/'deployment.json').write_text(json.dumps(dict(version=__version__,default_project='projects/RD-1355vsRD-838.nsl',platform='Windows x64',
        embedded_project_data=True,offline_dependencies=True),indent=2),encoding='utf-8')
    (stage/'PROJECT_CONTENTS.json').write_text(json.dumps(dict(version=__version__,prepared_at=now(),groups=counts,
        original_project_sha256=original_hash,portable_project_sha256=sha256(packaged),baseline_source_id=baseline_id,
        spectra=identities,comparison_modes=list(result.modes),comparison_rows=len(result.rows)),ensure_ascii=False,indent=2),encoding='utf-8')
    if sha256(project_file)!=original_hash:raise ValueError('The input project was modified.')
    write_manifest(stage)
    print(json.dumps(dict(stage=str(stage),spectra=len(project.spectra),groups=counts,comparison_rows=len(result.rows),source_project_unchanged=True),ensure_ascii=False,indent=2))
    return stage

def archive_stage(stage,rar_exe,archive=None):
    stage=Path(stage).resolve();write_manifest(stage)
    archive=Path(archive).resolve() if archive else stage.parent/(stage.name+'_2026-12-11.rar')
    if archive.exists():raise FileExistsError('Refusing to overwrite existing archive: '+str(archive))
    subprocess.run([str(rar_exe),'a','-ma5','-m1','-r','-idq',str(archive),stage.name],cwd=stage.parent,check=True)
    subprocess.run([str(rar_exe),'t','-idq',str(archive)],check=True)
    digest=sha256(archive);Path(str(archive)+'.sha256').write_text(digest+'  '+archive.name+'\n',encoding='utf-8')
    print(json.dumps(dict(archive=str(archive),bytes=archive.stat().st_size,sha256=digest,rar_integrity='passed'),indent=2));return archive

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--project',type=Path);ap.add_argument('--output',type=Path)
    ap.add_argument('--archive-only',type=Path);ap.add_argument('--rar',type=Path,default=Path(r'C:\Program Files\WinRAR\Rar.exe'));ap.add_argument('--archive',type=Path)
    args=ap.parse_args()
    if args.archive_only:archive_stage(args.archive_only,args.rar,args.archive)
    elif args.project:make_stage(args.project,args.output)
    else:ap.error('Provide --project or --archive-only.')
