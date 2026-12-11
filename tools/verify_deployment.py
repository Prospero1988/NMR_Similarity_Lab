"""Verify a relocated deployment, with network/JDF reads denied for embedded use."""
from __future__ import annotations
from pathlib import Path
from collections import Counter
from unittest.mock import patch
import argparse,builtins,hashlib,io,json,os,sys,time
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from nsl import __version__
from nsl.storage import load_project,save_project
from nsl.analysis import analyze
from nsl.processing import process_fids
from nsl.jeol import RawData,read_jdf
from nsl.startup import application_settings,startup_project
from nsl.batch import BASELINE_KEYS
import numpy as np

def sha256(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    root=Path(__file__).resolve().parents[1];started=time.perf_counter()
    checked=0
    for line in (root/'MANIFEST.sha256').read_text(encoding='utf-8').splitlines():
        digest,name=line.split('  ',1);path=(root/name).resolve()
        if not path.is_relative_to(root) or sha256(path)!=digest:raise ValueError('Manifest mismatch: '+name)
        checked+=1
    settings=application_settings();project_path=startup_project(settings)
    if project_path is None or not project_path.is_relative_to(root):raise ValueError('Startup project does not belong to the relocated package.')
    info=json.loads((root/'PROJECT_CONTENTS.json').read_text(encoding='utf-8'));project=load_project(project_path)
    expected={s['id']:s for s in info['spectra']};source_options=project.spectra[0].options
    backups=0
    for s in project.spectra:
        backup=(project_path.parent/s.metadata['source_path']).resolve()
        if not backup.is_relative_to(root/'data/watergate') or sha256(backup)!=s.metadata['source_sha256']:raise ValueError('Relative JDF backup is invalid.')
        np.testing.assert_array_equal(read_jdf(backup).fid,s.arrays['fid']);backups+=1
        if {k:s.options.get(k) for k in BASELINE_KEYS}!={k:source_options.get(k) for k in BASELINE_KEYS}:raise ValueError('Baseline settings are inconsistent.')
        for key in ('phase0_deg','phase1_deg','ppm_shift'):
            if s.options[key]!=expected[s.id][key]:raise ValueError('Individual processing changed: '+key)
    original_builtin=builtins.open;original_io=io.open
    def deny_external(fn):
        def guarded(file,*a,**kw):
            if isinstance(file,(str,os.PathLike)):
                value=os.fspath(file).replace('/','\\').lower()
                if value.endswith('.jdf') or value.startswith(('j:\\','\\\\data.celon.local\\')):
                    raise AssertionError('Embedded analysis attempted an original/JDF read: '+value)
            return fn(file,*a,**kw)
        return guarded
    with patch('builtins.open',deny_external(original_builtin)),patch('io.open',deny_external(original_io)),patch('nsl.jeol.read_jdf',side_effect=AssertionError('JDF import forbidden in portable-project verification')):
        project=load_project(project_path)
        for s in project.spectra:
            ds=process_fids(RawData(s.arrays['fid'],s.metadata),s.options,[(r.low,r.high) for r in project.rois if r.enabled and r.kind=='analysis'])
            np.testing.assert_allclose(ds.ppm,s.arrays['ppm'],rtol=0,atol=1e-12)
            np.testing.assert_allclose(ds.spectrum.real[0],s.arrays['processed'],rtol=1e-10,atol=1e-8)
        result=analyze(project)
        if any('error' in mode for mode in result.modes.values()):raise ValueError('A comparison mode is unavailable.')
        if any(r['pairs']!=3 or r['n_preparations']!=3 for r in result.summaries):raise ValueError('Incorrect independent preparation/pair counts.')
        roundtrip=root/'reports/relocation_roundtrip.nsl';save_project(project,roundtrip)
        if load_project(roundtrip).fingerprint()!=project.fingerprint():raise ValueError('Relocated project save/load changed state.')
        from PySide6 import QtWidgets as W,QtGui as G,QtCore as C
        from nsl.gui import Window
        from nsl.i18n import set_language
        set_language('pl');app=W.QApplication.instance() or W.QApplication([]);app.setStyle('Fusion')
        if Path('C:/Windows/Fonts/segoeui.ttf').is_file():G.QFontDatabase.addApplicationFont('C:/Windows/Fonts/segoeui.ttf')
        errors=[];original_warning=W.QMessageBox.warning;W.QMessageBox.warning=lambda *a:errors.append(str(a[-1]))
        window=Window();window.show()
        def wait_jobs():
            deadline=time.monotonic()+90
            while window._jobs and time.monotonic()<deadline:app.processEvents();time.sleep(.01)
            if window._jobs or errors:raise ValueError('GUI job failed or timed out: '+repr(errors))
        try:
            window.open_path(project_path);wait_jobs()
            if len(window.project.spectra)!=6:raise ValueError('The GUI did not load all six spectra.')
            window.calculate();wait_jobs()
            if window.result is None:raise ValueError('The GUI did not calculate the comparison.')
            window.region.setCurrentText('Combined API');window.view.setCurrentIndex(window.view.findData('means'));window.draw()
            for mode in 'ABCD':window.mode.setCurrentText(mode);app.processEvents()
            if window.results_table.rowCount()==0:raise ValueError('The GUI result table is empty.')
            window.grab().save(str(root/'reports/deployment_gui.png'))
        finally:
            window.dirty=False;window.close();app.processEvents();W.QMessageBox.warning=original_warning
    report=dict(version=__version__,root=str(root),checked_manifest_files=checked,authentic_relative_jdf_backups=backups,
        embedded_fid_reprocessing='passed with all JDF and original-network reads denied',relocated_project_save_load='passed',
        startup_settings='installation-local INI; relative bundled project',gui='loaded six spectra and calculated A–D',
        groups={g.name:sum(s.group_id==g.id for s in project.spectra) for g in project.groups},comparison_rows=len(result.rows),
        common_baseline_masks='verified for all six spectra; individual phase/referencing retained',seconds=time.perf_counter()-started)
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
