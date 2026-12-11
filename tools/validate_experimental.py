"""Read-only real-data integration run. Outputs are local and excluded from Git.

Usage: python tools/validate_experimental.py DATA_ROOT --groups RD-1355 RD-838
The --independent flag records the analyst's confirmation of preparation identity.
No phase optimisation, baseline subtraction or TSP reference is invented.
"""
from pathlib import Path
import argparse,json,sys,hashlib,time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from nsl.models import Project,Group,import_spectrum
from nsl.analysis import analyze
from nsl.storage import save_project,load_project,save_configuration
from nsl.figures import export_figure,FigureOptions
from nsl.reports import export_csv,export_xlsx,export_html,export_docx

def main():
    ap=argparse.ArgumentParser();ap.add_argument('root',type=Path);ap.add_argument('--groups',nargs='+',required=True);ap.add_argument('--independent',action='store_true');ap.add_argument('--reports',action='store_true');args=ap.parse_args()
    repo=Path(__file__).resolve().parents[1];out=repo/'validation/local';out.mkdir(parents=True,exist_ok=True)
    project_dir=repo/'projects';project_dir.mkdir(exist_ok=True)
    p=Project(title=' versus '.join(args.groups)+' WATERGATE diagnostic comparison')
    files=sorted(args.root.rglob('*_wgh_perfect_echo-1-1.jdf'));checks={}
    for i,name in enumerate(args.groups):
        g=Group(name=name,color=['#67e8f9','#fba66b','#b8a1f3'][i%3]);p.groups.append(g)
        chosen=[path for path in files if path.name.startswith(name+'_')]
        if not chosen:raise RuntimeError('No matching files: '+name)
        for rep,path in enumerate(chosen,1):
            checks[str(path)]=hashlib.sha256(path.read_bytes()).hexdigest()
            s=import_spectrum(path,g.id,f'P{rep:02d}',args.independent);s.color=g.color;p.spectra.append(s)
    p.settings.update(reference_id=p.groups[0].id,grid_reference_id=p.spectra[0].id,normalization='l2',alignment='global',max_shift_ppm=.02)
    started=time.perf_counter();r=analyze(p);elapsed=time.perf_counter()-started
    path=project_dir/('vs'.join(args.groups)+'.nsl');save_project(p,path);loaded=load_project(path)
    if p.fingerprint()!=loaded.fingerprint():raise RuntimeError('Project round-trip changed analytical state.')
    export_csv(out/'metrics.csv',p,r);export_xlsx(out/'results.xlsx',p,r);save_configuration(p,out/'configuration.json')
    for mode in ('A','D'):
        for region in ('Combined API','API – aromatic'):
            export_figure(out/f'{mode}_{"Combined" if region=="Combined API" else "aromatic"}.png',r,mode,region,'group_overlay',FigureOptions(width_mm=180,height_mm=90,dpi=150))
    if args.reports:
        export_html(out/'scientific_report.html',p,r);export_docx(out/'scientific_report.docx',p,r)
    for filename,digest in checks.items():
        if hashlib.sha256(Path(filename).read_bytes()).hexdigest()!=digest:raise RuntimeError('Source file changed: '+filename)
    summary=dict(at=r.at,spectra=len(p.spectra),groups={g.name:sum(s.group_id==g.id for s in p.spectra) for g in p.groups},analysis_seconds=elapsed,
        points=len(r.grid),modes={k:v.get('error','available') for k,v in r.modes.items()},qc=r.qc,metrics=[x for x in r.rows if x['kind']=='group_mean'],
        sources_verified_unchanged=True,project_roundtrip_verified=True,project=str(path),
        processing=[dict(name=s.name,options=s.options,diagnostics=s.diagnostics) for s in p.spectra])
    (out/'experimental_validation.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    print(json.dumps({k:summary[k] for k in ('spectra','groups','analysis_seconds','points','modes','sources_verified_unchanged','project_roundtrip_verified','project')},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
