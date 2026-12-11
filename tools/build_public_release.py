"""Package tracked source and documentation, without experimental data or runtimes."""
from pathlib import Path
import argparse,json,shutil,subprocess,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from nsl import __version__
from tools.build_deployment import archive_stage,write_manifest


def build(output,rar):
    root=Path(__file__).resolve().parents[1];output=Path(output).resolve()
    stage=output/f'NMR_Similarity_Lab_{__version__}_Windows_x64_PUBLIC'
    archive=output/(stage.name+'.rar')
    if stage.exists() or archive.exists():raise FileExistsError('Refusing to overwrite an existing public package.')
    names=subprocess.check_output(['git','ls-files','-z'],cwd=root).decode('utf-8').split('\0')
    names=[name for name in names if name]
    for name in names:
        path=Path(name)
        if path.is_absolute() or '..' in path.parts:raise ValueError('Unsafe tracked path: '+name)
        if path.parts[0] in ('data','raw','raw_data','raw_spectra','projects','saved_projects','reports','dist','.venv','.build-cache') or path.suffix.lower() in ('.jdf','.jjh5','.nsl','.rar','.whl','.exe'):
            raise ValueError('Private data or deployment payload is tracked: '+name)
    stage.mkdir(parents=True)
    for name in names:
        target=stage/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(root/name,target)
    (stage/'deployment.json').write_text(json.dumps(dict(version=__version__,distribution='public-source',default_project='',
        embedded_project_data=False,dependency_installation='internet_on_first_start',system_python='3.12 x64',bundled_dependencies=False),indent=2),encoding='utf-8')
    write_manifest(stage)
    return archive_stage(stage,rar,archive)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=Path(__file__).resolve().parents[1]/'dist/public')
    parser.add_argument('--rar',type=Path,default=Path('C:/Program Files/WinRAR/Rar.exe'))
    args=parser.parse_args();build(args.output,args.rar)
