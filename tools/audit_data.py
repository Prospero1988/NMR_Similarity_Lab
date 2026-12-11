"""Read-only acquisition audit; private paths and metadata stay in validation/local."""
from pathlib import Path
import json, sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nsl.jeol import read_jdf

def main():
    root = Path(sys.argv[1])
    rows = []
    for path in sorted(root.rglob('*_wgh_perfect_echo-1-1.jdf')):
        raw = read_jdf(path)
        selected = {k:v for k,v in raw.metadata['parameters'].items()
                    if any(s in k for s in ('gain','scan','acq','sweep','point','freq','temp','scale','filter','irr','relax','pulse','experiment','wgh','echo'))}
        rows.append(dict(path=str(path), sha256=raw.metadata['source_sha256'], shape=list(raw.fid.shape),
                         metadata=raw.metadata, selected=selected))
        print(path.name, raw.fid.shape, 'gain=',selected.get('recvr_gain'), 'scans=',selected.get('scans'))
    out = Path(__file__).resolve().parents[1]/'validation/local/acquisition_audit.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Files:',len(rows),'Audit:',out)
if __name__ == '__main__': main()
