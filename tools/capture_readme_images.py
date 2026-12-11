"""Capture public documentation images using synthetic data only."""
from pathlib import Path
from unittest.mock import patch
import os,sys,tempfile
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PySide6 import QtCore as C,QtGui as G,QtWidgets as W
from nsl.demo import demo_project
from nsl.analysis import analyze
from nsl.processing import process_fids
from nsl.jeol import RawData
from nsl.figures import FigureOptions,render_summary,figure_bytes
from nsl.gui import Window
from nsl.i18n import set_language


def main():
    output=Path(__file__).resolve().parents[1]/'docs/images';output.mkdir(exist_ok=True)
    app=W.QApplication.instance() or W.QApplication([]);app.setStyle('Fusion')
    font=Path('C:/Windows/Fonts/segoeui.ttf')
    if font.is_file():G.QFontDatabase.addApplicationFont(str(font))
    set_language('pl');project=demo_project()
    with tempfile.TemporaryDirectory() as td:
        settings=C.QSettings(str(Path(td)/'settings.ini'),C.QSettings.Format.IniFormat)
        with patch('nsl.gui.application_settings',return_value=settings):
            window=Window(project);window.resize(1600,1000);window.show();app.processEvents()
            try:
                window.result=analyze(project);window.show_results()
                window.view.setCurrentIndex(window.view.findData('means'))
                window.region.setCurrentText('Combined API');window.draw();window.full_spectrum();app.processEvents()
                assert window.grab().save(str(output/'overview.png'))
                source=window.selected_spectrum()
                options={**source.options,'baseline_regions':[[-.4,-.1],[4.,6.],[9.1,9.4]],'baseline_degree':2,'baseline_enabled':True}
                source.set_dataset(process_fids(RawData(source.arrays['fid'],source.metadata),options))
                window.result=None;window.refresh();window.view.setCurrentIndex(window.view.findData('processed'))
                window.show_baseline_regions.setChecked(True);window.draw();window.full_spectrum();app.processEvents()
                assert window.grab().save(str(output/'baseline-masks.png'))
            finally:window.dirty=False;window.close();app.processEvents()
    result=analyze(demo_project());options=FigureOptions(width_mm=240,height_mm=180,dpi=140,font_size=10)
    figure=render_summary(result,'API – aromatic','group_overlay',options)
    (output/'comparison-modes.png').write_bytes(figure_bytes(figure,options))
    print('Saved three synthetic-only README images to',output)


if __name__=='__main__':main()
