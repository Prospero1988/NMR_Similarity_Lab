"""Verify project-local dependencies; no imports from the reference programs."""
from pathlib import Path
import sys,struct,importlib.metadata
def verify():
    if sys.version_info[:2]!=(3,12) or struct.calcsize('P')!=8:raise RuntimeError('Python 3.12 x64 is required.')
    for line in (Path(__file__).resolve().parents[1]/'requirements-lock.txt').read_text(encoding='utf-8-sig').splitlines():
        if not line or line.startswith('#'):continue
        name,version=line.split('==')
        if importlib.metadata.version(name)!=version:raise RuntimeError(f'{name}: expected {version}.')
    import numpy,scipy,pyqtgraph,matplotlib,docx,openpyxl
    from PySide6 import QtWidgets
if __name__=='__main__':
    try:
        verify()
        if '--quiet' not in sys.argv:print('NMR Similarity Lab: Python i biblioteki gotowe / environment ready.')
    except Exception as exc:print(str(exc),file=sys.stderr);raise SystemExit(1)
