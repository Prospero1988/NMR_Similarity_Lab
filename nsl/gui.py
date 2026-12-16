"""Qt workstation; heavy import, processing, analysis and exports run in workers."""
from __future__ import annotations
from copy import deepcopy,copy
from dataclasses import asdict
from pathlib import Path
import json,os,sys,traceback
import numpy as np
from PySide6 import QtCore as C,QtGui as G,QtWidgets as W
import pyqtgraph as pg
from . import __version__
from .i18n import tr,set_language,language
from .models import Project,Group,Spectrum,ROI,import_spectrum,now
from .processing import process_fids,default_options,starting_phase0
from .jeol import RawData
from .spectrum_view import SpectrumBox,ROI_COLOR,BASELINE_COLOR,EXCLUSION_COLOR
from .phase_window import PhaseWindow
from .spectrum_settings import SpectrumAppearance
from .analysis import analyze,local_similarity,multivariate
from .metrics import metrics
from .grid import runs
from .storage import save_project,load_project,save_configuration
from .batch import BASELINE_KEYS,copy_processing_options
from .startup import application_settings,remember_project,startup_project
from .figures import FigureOptions,render,figure_bytes,export_figure,batch_export,export_current_view,render_current_view,stack_view_scene
from . import reports

CURRENT_VIEW='__current_view__'

THEME='''
QWidget {background:#121b29;color:#dce5f2;font-family:Segoe UI;font-size:10pt;}
QMainWindow,QDialog {background:#101722;}
QToolBar {spacing:6px;padding:7px;border-bottom:1px solid #304057;}
QPushButton,QToolButton {background:#24364c;border:1px solid #3c526d;border-radius:4px;padding:6px 9px;}
QPushButton:hover,QToolButton:hover {background:#304c69;border-color:#74b8ce;}
QPushButton:checked,QToolButton:checked {background:#175568;border-color:#67e8f9;}
QPushButton:pressed,QToolButton:pressed {background:#0d4658;border-color:#b1f3ff;padding:7px 8px 5px 10px;}
QPushButton:disabled,QToolButton:disabled {background:#1b2839;border-color:#304057;color:#708096;}
QLineEdit,QDoubleSpinBox,QSpinBox,QComboBox,QPlainTextEdit {background:#0c1420;border:1px solid #344862;border-radius:3px;padding:4px;}
QTreeWidget,QTableWidget {background:#111b2a;alternate-background-color:#162338;border:1px solid #293d55;}
QHeaderView::section {background:#22354b;padding:6px;border:0;border-right:1px solid #344862;}
QTabBar::tab {background:#1c2c40;padding:7px 10px;border-bottom:2px solid transparent;}
QTabBar::tab:selected {background:#223c50;border-bottom:2px solid #67e8f9;}
QGroupBox {border:1px solid #344862;border-radius:5px;margin-top:12px;padding-top:10px;}
QGroupBox::title {subcontrol-origin:margin;left:8px;color:#8bd5e3;}
QSplitter::handle {background:#27384e;} QToolTip {color:#e2e8f0;background:#24364c;border:1px solid #57728e;}
QMenu {background:#1c2c40;} QMenu::item:selected {background:#175568;}
QScrollBar {background:#152235;} QScrollBar::handle {background:#415a75;min-height:22px;}
QStatusBar {background:#0c1420;color:#9eb0c8;}
'''

def spin(value,low=-1e6,high=1e6,decimals=5):
    b=W.QDoubleSpinBox();b.setRange(low,high);b.setDecimals(decimals);b.setValue(value);b.setKeyboardTracking(False);return b
def button(label,callback,layout):
    b=W.QPushButton(label);b.clicked.connect(callback)
    if isinstance(layout,W.QFormLayout):layout.addRow(b)
    else:layout.addWidget(b)
    return b
def scroll(widget):
    s=W.QScrollArea();s.setWidgetResizable(True);s.setWidget(widget);return s
def snapshot(p):
    # Arrays are immutable and can be shared by undo snapshots.
    q=copy(p);q.groups=deepcopy(p.groups);q.rois=deepcopy(p.rois);q.settings=deepcopy(p.settings)
    q.combined=deepcopy(p.combined);q.figure_presets=deepcopy(p.figure_presets);q.history=deepcopy(p.history);q.spectra=[]
    for s in p.spectra:
        z=copy(s);z.metadata=deepcopy(s.metadata);z.options=deepcopy(s.options);z.history=deepcopy(s.history);z.diagnostics=deepcopy(s.diagnostics);z.arrays=s.arrays.copy();q.spectra.append(z)
    return q

class FieldsDialog(W.QDialog):
    """Ordinary project edits use labelled controls and stable identifier choices."""
    def __init__(self,title,fields,parent=None):
        super().__init__(parent);self.setWindowTitle(title);self.resize(520,360);form=W.QFormLayout(self);self.fields={}
        for key,label,value,choices in fields:
            if choices is not None:
                c=W.QComboBox()
                for text,data in choices:c.addItem(text,data)
                c.setCurrentIndex(max(0,c.findData(value)))
            elif isinstance(value,bool):c=W.QCheckBox();c.setChecked(value)
            elif isinstance(value,(int,float)):c=spin(value)
            else:c=W.QLineEdit(str(value))
            form.addRow(label,c);self.fields[key]=c
        bar=W.QDialogButtonBox(W.QDialogButtonBox.StandardButton.Ok|W.QDialogButtonBox.StandardButton.Cancel);bar.accepted.connect(self.accept);bar.rejected.connect(self.reject);form.addRow(bar)
    def values(self):
        out={}
        for key,c in self.fields.items():
            out[key]=c.currentData() if isinstance(c,W.QComboBox) else c.isChecked() if isinstance(c,W.QCheckBox) else c.value() if isinstance(c,W.QDoubleSpinBox) else c.text()
        return out

class ViewExportDialog(W.QDialog):
    def __init__(self,options,parent=None):
        super().__init__(parent);self.setWindowTitle(tr('Save current spectrum view','Zapisz bieżący widok widm'));self.resize(470,430)
        form=W.QFormLayout(self)
        note=W.QLabel(tr('Visible curves, colours, offsets, overlays and current axis ranges are preserved. White publication background.',
                            'Zachowane zostaną widoczne krzywe, kolory, rozsunięcia, nakładki i bieżące zakresy osi. Białe tło do dokumentacji.'))
        note.setWordWrap(True);form.addRow(note);self.controls={}
        for key,label,low,high in [('width_mm',tr('Width mm','Szerokość mm'),30,500),('height_mm',tr('Height mm','Wysokość mm'),30,500),
                                  ('font_size',tr('Font size pt','Wielkość fontu pt'),4,36),('line_width',tr('Line width pt','Grubość linii pt'),.1,10)]:
            control=spin(getattr(options,key),low,high,2);self.controls[key]=control;form.addRow(label,control)
        self.dpi=W.QComboBox();self.dpi.addItems(['150','300','600','1200']);self.dpi.setCurrentText(str(options.dpi));form.addRow('DPI',self.dpi)
        self.font=W.QFontComboBox();self.font.setCurrentFont(G.QFont(options.font_family));form.addRow(tr('Font','Font'),self.font)
        for key,label in [('legend',tr('Legend','Legenda')),('intensity_axis',tr('Intensity axis','Oś intensywności')),('grid',tr('Grid','Siatka'))]:
            control=W.QCheckBox(label);control.setChecked(getattr(options,key));self.controls[key]=control;form.addRow(control)
        bar=W.QDialogButtonBox(W.QDialogButtonBox.StandardButton.Save|W.QDialogButtonBox.StandardButton.Cancel)
        bar.accepted.connect(self.accept);bar.rejected.connect(self.reject);form.addRow(bar)
    def figure_options(self):
        values={key:control.isChecked() if isinstance(control,W.QCheckBox) else control.value() for key,control in self.controls.items()}
        return FigureOptions(**values,dpi=int(self.dpi.currentText()),font_family=self.font.currentFont().family())


class RangesEditor(W.QWidget):
    def __init__(self,ranges,parent=None):
        super().__init__(parent);v=W.QVBoxLayout(self);self.table=W.QTableWidget(0,2);self.table.setHorizontalHeaderLabels(['Low ppm','High ppm']);v.addWidget(self.table);row=W.QHBoxLayout();v.addLayout(row)
        button(tr('Add','Dodaj'),lambda:self.add([0,1]),row);button(tr('Remove','Usuń'),lambda:self.table.removeRow(self.table.currentRow()) if self.table.currentRow()>=0 else None,row)
        for pair in ranges:self.add(pair)
    def add(self,pair):
        row=self.table.rowCount();self.table.insertRow(row)
        for i,value in enumerate(pair):self.table.setItem(row,i,W.QTableWidgetItem(str(value)))
    def values(self):
        ranges=[]
        for row in range(self.table.rowCount()):
            a,b=[float(self.table.item(row,j).text()) for j in range(2)]
            if not np.isfinite([a,b]).all() or a>=b:raise ValueError(tr('Use finite low < high.','Wymagane skończone granice dolna < górna.'))
            ranges.append([a,b])
        return ranges

class Signals(C.QObject):done=C.Signal(object,object)
class Job(C.QRunnable):
    def __init__(self,fn):super().__init__();self.fn=fn;self.signals=Signals()
    def run(self):
        try:self.signals.done.emit(self.fn(),None)
        except Exception:self.signals.done.emit(None,traceback.format_exc())

class Table(W.QTableWidget):
    def __init__(self):
        super().__init__();self.setAlternatingRowColors(True);self.setEditTriggers(W.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionBehavior(W.QAbstractItemView.SelectionBehavior.SelectRows);self.setSortingEnabled(True);self.records=[]
    def fill(self,records,columns):
        self.setSortingEnabled(False);self.clear();self.records=records;self.setColumnCount(len(columns));self.setRowCount(len(records));self.setHorizontalHeaderLabels([label for key,label in columns])
        for i,row in enumerate(records):
            for j,(key,label) in enumerate(columns):
                value=row.get(key);item=W.QTableWidgetItem(reports.scalar(value));item.setData(C.Qt.ItemDataRole.UserRole,row)
                if isinstance(value,(int,float)):item.setData(C.Qt.ItemDataRole.DisplayRole,value)
                item.setToolTip(reports.scalar(value));self.setItem(i,j,item)
        self.resizeColumnsToContents()
        for j in range(len(columns)):self.setColumnWidth(j,min(420,max(75,self.columnWidth(j))))
        self.horizontalHeader().setStretchLastSection(True);self.setSortingEnabled(True)
    def keyPressEvent(self,event):
        if event.matches(G.QKeySequence.StandardKey.Copy):
            ranges=self.selectedRanges()
            if ranges:
                r=ranges[0];W.QApplication.clipboard().setText('\n'.join('\t'.join(self.item(i,j).text() if self.item(i,j) else '' for j in range(r.leftColumn(),r.rightColumn()+1)) for i in range(r.topRow(),r.bottomRow()+1)))
            return
        super().keyPressEvent(event)

class ProjectTree(W.QTreeWidget):
    reassigned=C.Signal(str,str)
    def __init__(self):
        super().__init__();self.setHeaderLabels([tr('Project','Projekt')]);self.setSelectionMode(W.QAbstractItemView.SelectionMode.ExtendedSelection)
        self.setDragDropMode(W.QAbstractItemView.DragDropMode.InternalMove)
    def dropEvent(self,event):
        target=self.itemAt(event.position().toPoint())
        if not target:return
        kind,gid=target.data(0,C.Qt.ItemDataRole.UserRole)
        if kind!='group':target=target.parent()
        if target is None:return
        kind,gid=target.data(0,C.Qt.ItemDataRole.UserRole)
        for item in self.selectedItems():
            k,sid=item.data(0,C.Qt.ItemDataRole.UserRole)
            if k=='spectrum':self.reassigned.emit(sid,gid)
        event.acceptProposedAction()

class Window(W.QMainWindow):
    def __init__(self,project=None):
        super().__init__();self.project=project or Project();self.result=None;self.path=None;self.dirty=False
        self.undo_stack=[];self.redo_stack=[];self.generation=0;self._filling=False;self._jobs=set();self.selected_id='';self.selected_pair=None;self._process_serial={};self._calculate_when_ready=False;self.baseline_source_id='';self.batch_buttons=[]
        self.pool=C.QThreadPool(self);self.pool.setMaxThreadCount(1);self.settings=application_settings();self._analysis_region='Combined API'
        self.resize(1600,980);self.setMinimumSize(1150,720);self.setStyleSheet(THEME)
        self._build();self.refresh();self.update_title()

    def _build(self):
        toolbar=self.addToolBar('NSL');toolbar.setMovable(False)
        for label,fn,shortcut in [(tr('New','Nowy'),self.new,'Ctrl+N'),(tr('Open','Otwórz'),self.open,'Ctrl+O'),(tr('Save','Zapisz'),self.save,'Ctrl+S'),(tr('Import files','Importuj pliki'),self.import_files,'Ctrl+I'),(tr('Import folder','Importuj folder'),self.import_folder,''),(tr('Synthetic example','Przykład syntetyczny'),self.demo,''),(tr('Calculate A–D','Oblicz A–D'),self.calculate,'F5')]:
            a=toolbar.addAction(label,fn)
            if shortcut:a.setShortcut(shortcut)
        toolbar.addSeparator();self.status_label=W.QLabel(tr('Original intensities remain preserved','Oryginalne intensywności są zachowane'));toolbar.addWidget(self.status_label)
        toolbar.addSeparator();toolbar.addAction('PL / EN',self.toggle_language)
        edit=self.menuBar().addMenu(tr('Edit','Edycja'))
        edit.addAction(tr('Undo','Cofnij'),self.undo,G.QKeySequence('Ctrl+Z'));edit.addAction(tr('Redo','Ponów'),self.redo,G.QKeySequence('Ctrl+Y'))
        filemenu=self.menuBar().addMenu(tr('Project','Projekt'));filemenu.addAction(tr('Save as','Zapisz jako'),self.save_as)
        filemenu.addAction(tr('Project title and objective','Tytuł i cel projektu'),self.edit_project)
        filemenu.addAction(tr('Export configuration','Eksportuj konfigurację'),self.export_configuration)
        helpmenu=self.menuBar().addMenu(tr('Help','Pomoc'));helpmenu.addAction(tr('User manual','Instrukcja'),self.open_manual)
        splitter=W.QSplitter();self.setCentralWidget(splitter)
        left=W.QWidget();lv=W.QVBoxLayout(left);lv.setContentsMargins(5,5,5,5)
        self.tree=ProjectTree();self.tree.currentItemChanged.connect(self.tree_selected);self.tree.itemChanged.connect(self.tree_changed);self.tree.reassigned.connect(self.reassign);self.tree.itemDoubleClicked.connect(lambda *_:self.edit_assignment());lv.addWidget(self.tree,1)
        row=W.QHBoxLayout();lv.addLayout(row);button(tr('+ Group','+ Grupa'),self.add_group,row);button(tr('Edit','Edytuj'),self.edit_assignment,row);button(tr('Remove','Usuń'),self.remove_items,row)
        row=W.QHBoxLayout();lv.addLayout(row);button('↑',lambda:self.move_group(-1),row);button('↓',lambda:self.move_group(1),row)
        self.reference=W.QComboBox();self.reference.currentIndexChanged.connect(self.reference_changed);lv.addWidget(W.QLabel(tr('Analytical reference','Odniesienie analityczne')));lv.addWidget(self.reference)
        self.grid_reference=W.QComboBox();self.grid_reference.currentIndexChanged.connect(self.grid_changed);lv.addWidget(W.QLabel(tr('Reference chemical shift grid','Siatka ppm widma odniesienia')));lv.addWidget(self.grid_reference)
        splitter.addWidget(left)
        middle=W.QSplitter(C.Qt.Orientation.Vertical);splitter.addWidget(middle)
        self.center=W.QTabWidget();middle.addWidget(self.center)
        overlay=W.QWidget();ov=W.QVBoxLayout(overlay);ov.setContentsMargins(3,3,3,3);row=W.QHBoxLayout();ov.addLayout(row)
        self.view=W.QComboBox()
        for value,label in [('processed',tr('Processed spectra','Widma przetworzone')),('processed_stacked',tr('Processed spectra — stacked','Widma przetworzone — rozsunięte')),('original',tr('Original / transformed','Oryginalne / przekształcone')),('individual',tr('Individual analysis spectra','Widma indywidualne analizy')),('means',tr('Group means','Średnie grup')),('stacked',tr('Analysis spectra — stacked','Widma analizy — rozsunięte')),('difference',tr('Difference y − x','Różnica y − x')),('absolute',tr('Absolute residual','Różnica bezwzględna')),('squared',tr('Squared residual','Kwadrat różnicy')),('variability',tr('Mean ± SD','Średnia ± SD')),('minmax',tr('Mean and min–max','Średnia i min–max'))]:self.view.addItem(label,value)
        self.view.currentIndexChanged.connect(self.view_changed);row.addWidget(self.view)
        self.mode=W.QComboBox();self.mode.addItems(['A','B','C','D']);self.mode.currentIndexChanged.connect(self.show_results);row.addWidget(self.mode)
        self.region=W.QComboBox();self.region.currentIndexChanged.connect(self.region_changed);row.addWidget(self.region,1)
        self.region.setToolTip(tr('Current view shows the complete zoom range, including points between ROIs. Named ROIs restrict the plotted curves.','Aktualny widok pokazuje cały zakres zoomu, również pomiędzy ROI. Nazwany ROI ogranicza rysowane krzywe do tego regionu.'))
        self.full_button=button(tr('Full [F]','Całość [F]'),self.full_spectrum,row)
        self.save_view_button=button(tr('Save current view…','Zapisz bieżący widok…'),self.save_current_view,row)
        tools_row=W.QHBoxLayout();ov.addLayout(tools_row)
        self.baseline_select=button(tr('Select baseline [B]','Zaznacz bazę [B]'),lambda checked:self.activate_plot_tool('baseline',checked),tools_row);self.baseline_select.setCheckable(True)
        self.reference_select=button(tr('Pick reference on spectrum','Wskaż odniesienie na widmie'),lambda checked:self.activate_plot_tool('reference',checked),tools_row);self.reference_select.setCheckable(True)
        tools_row.addWidget(W.QLabel(tr('Target ppm','Cel [ppm]')));self.reference_target=spin(0,-100,100);self.reference_target.setToolTip(tr('Set 0.000 ppm for a confirmed TSP signal, then click that signal.','Dla potwierdzonego sygnału TSP ustaw 0,000 ppm, a następnie kliknij ten sygnał.'));tools_row.addWidget(self.reference_target);tools_row.addStretch()
        display_row=W.QHBoxLayout();ov.addLayout(display_row);display_row.addWidget(W.QLabel(tr('Display:','Wyświetlanie:')))
        self.show_roi_regions=W.QCheckBox(tr('ROI regions','Obszary ROI'));self.show_roi_regions.setChecked(self.settings.value('display/show_roi_regions',True,type=bool));display_row.addWidget(self.show_roi_regions)
        self.show_roi_labels=W.QCheckBox(tr('ROI labels','Podpisy ROI'));self.show_roi_labels.setChecked(self.settings.value('display/show_roi_labels',True,type=bool));display_row.addWidget(self.show_roi_labels)
        self.show_baseline_regions=W.QCheckBox(tr('Show baseline masks','Pokaż obszary bazy'));self.show_baseline_regions.setStyleSheet('QCheckBox { color:#c084fc; }')
        self.show_baseline_regions.setChecked(self.settings.value('display/show_baseline_regions',False,type=bool))
        self.show_baseline_regions.setToolTip(tr('Show or hide purple masks only; the baseline correction remains applied.','Pokazuje lub ukrywa fioletowe maski; korekcja bazy pozostaje zastosowana.'));display_row.addWidget(self.show_baseline_regions)
        self.show_before_baseline=W.QCheckBox(tr('Spectrum before baseline correction','Widmo przed korekcją bazy'))
        self.show_before_baseline.setChecked(self.settings.value('display/show_before_baseline',False,type=bool))
        self.show_before_baseline.setToolTip(tr('Overlay the selected spectrum before subtraction in the Processed spectra view.','Nakłada wybrane widmo przed odjęciem bazy w widoku Widma przetworzone.'));display_row.addWidget(self.show_before_baseline);display_row.addStretch()
        self.show_baseline_regions.toggled.connect(self.baseline_display_changed);self.show_before_baseline.toggled.connect(self.baseline_display_changed)
        self.show_roi_regions.toggled.connect(self.baseline_display_changed);self.show_roi_labels.toggled.connect(self.baseline_display_changed)
        self.tool_hint=W.QLabel();self.tool_hint.setWordWrap(True);ov.addWidget(self.tool_hint)
        self.box=SpectrumBox();self.plot=pg.PlotWidget(viewBox=self.box,background='#0c1420');self.box.bind_selection_feedback(self.plot);self.plot.invertX(True);self.plot.setLabel('bottom','δ ¹H',units='ppm');self.plot.setLabel('left',tr('Intensity','Intensywność'));self.plot.showGrid(x=True,y=True,alpha=.12);self.plot.addLegend(offset=(10,10));ov.addWidget(self.plot,1)
        self.residual_plot=pg.PlotWidget(background='#0c1420');self.residual_plot.setMaximumHeight(145);self.residual_plot.setXLink(self.plot);self.residual_plot.invertX(True);self.residual_plot.setLabel('left','y − x');ov.addWidget(self.residual_plot);self.residual_plot.hide()
        self.reference_cursor=None
        self.box.selected.connect(self.drag_region);self.box.clicked.connect(self.click_reference);self.box.split_requested.connect(self.split_roi);self.box.full_requested.connect(self.full_spectrum);self.box.cursor_left.connect(self.hide_reference_cursor)
        self.plot.scene().sigMouseMoved.connect(self.cursor_moved);self.cursor=W.QLabel();ov.addWidget(self.cursor)
        row=W.QHBoxLayout();ov.addLayout(row);self.tool=W.QComboBox()
        for label,value in [(tr('Zoom [Z]','Zoom [Z]'),'zoom'),(tr('Pan [P]','Przesuwanie [P]'),'pan'),(tr('Add ROI [I]','Dodaj ROI [I]'),'roi'),(tr('Edit ROI [M]','Edytuj ROI [M]'),'modify'),(tr('Baseline [B]','Baza [B]'),'baseline'),(tr('Reference → target','Odniesienie → cel'),'reference'),(tr('Split ROI [D]','Podziel ROI [D]'),'split')]:self.tool.addItem(label,value)
        self.tool.currentIndexChanged.connect(self.set_tool);row.addWidget(self.tool)
        self.display_offset=spin(0,0,1e15,2);row.addWidget(W.QLabel(tr('Display offset','Odstęp widoku')));row.addWidget(self.display_offset);self.display_offset.valueChanged.connect(self.draw)
        self.display_alpha=spin(1,.05,1,2);row.addWidget(W.QLabel('α'));row.addWidget(self.display_alpha);self.display_alpha.valueChanged.connect(self.draw)
        self.center.addTab(overlay,tr('Spectra','Widma'))
        self.fid_plot=pg.PlotWidget(background='#0c1420');self.fid_plot.addLegend();self.fid_plot.setLabel('bottom',tr('Time','Czas'),units='s');self.center.addTab(self.fid_plot,'FID')
        self.matrix=Table();self.matrix.cellClicked.connect(self.matrix_clicked);self.center.addTab(self.matrix,tr('Similarity matrix','Macierz podobieństwa'))
        diag=W.QWidget();dv=W.QVBoxLayout(diag);row=W.QHBoxLayout();dv.addLayout(row)
        self.diag_kind=W.QComboBox()
        for k,label in [('local_similarity',tr('Local similarity','Podobieństwo lokalne')),('pca','PCA'),('clustering',tr('Clustering','Grupowanie')),('shifts',tr('Chemical shifts','Przesunięcia')),('mode_comparison',tr('Comparison modes','Tryby porównania'))]:self.diag_kind.addItem(label,k)
        row.addWidget(self.diag_kind);self.metric_combo=W.QComboBox();self.metric_combo.addItems(['pearson','cosine','rmse','mad','mad_pct']);row.addWidget(self.metric_combo)
        self.window_width=spin(.1,.0001,10,4);row.addWidget(W.QLabel(tr('Window ppm','Okno ppm')));row.addWidget(self.window_width);button(tr('Draw diagnostics','Rysuj diagnostykę'),self.draw_diagnostics,row)
        self.diag_image=W.QLabel();self.diag_image.setAlignment(C.Qt.AlignmentFlag.AlignCenter);dv.addWidget(scroll(self.diag_image),1);self.center.addTab(diag,tr('Diagnostics','Diagnostyka'))
        self.preview=W.QLabel();self.preview.setAlignment(C.Qt.AlignmentFlag.AlignCenter);self.center.addTab(scroll(self.preview),tr('Publication preview','Podgląd publikacyjny'))
        self.bottom=W.QTabWidget();middle.addWidget(self.bottom)
        self.results_table=Table();self.results_table.cellClicked.connect(self.result_clicked);self.bottom.addTab(self.results_table,tr('Results A–D','Wyniki A–D'))
        self.within_table=Table();self.bottom.addTab(self.within_table,tr('Within-group summary','Podsumowanie wewnątrz grup'))
        self.transforms_table=Table();self.bottom.addTab(self.transforms_table,tr('Factors and shifts','Skale i przesunięcia'))
        self.interp_table=Table();self.bottom.addTab(self.interp_table,tr('Interpolation','Interpolacja'))
        self.qc_table=Table();self.bottom.addTab(self.qc_table,'QC')
        self.attribution_table=Table();self.bottom.addTab(self.attribution_table,tr('Error contributions','Udział w różnicach'))
        self.metadata_table=Table();self.bottom.addTab(self.metadata_table,tr('Acquisition metadata','Metadane akwizycji'))
        self.log=W.QPlainTextEdit();self.log.setReadOnly(True);self.bottom.addTab(self.log,tr('Log','Dziennik'))
        right=W.QTabWidget();splitter.addWidget(right);self.right=right
        self._processing_panel();self._roi_panel();self._analysis_panel();self._export_panel()
        splitter.setSizes([250,1000,350]);middle.setSizes([620,270]);self.statusBar().showMessage(tr('Import spectra or open the synthetic example.','Zaimportuj widma lub otwórz przykład syntetyczny.'))
        for key,fn in [('Z',lambda:self.tool.setCurrentIndex(0)),('P',lambda:self.tool.setCurrentIndex(1)),('I',lambda:self.tool.setCurrentIndex(2)),('M',lambda:self.tool.setCurrentIndex(3)),('B',lambda:self.activate_plot_tool('baseline')),('D',lambda:self.tool.setCurrentIndex(6)),('F',self.full_spectrum),('R',self.remove_roi)]:
            a=G.QAction(self);a.setShortcut(key);a.setShortcutContext(C.Qt.ShortcutContext.WidgetWithChildrenShortcut);a.triggered.connect(fn);self.plot.addAction(a)
        self.process_timer=C.QTimer(self);self.process_timer.setSingleShot(True);self.process_timer.setInterval(250);self.process_timer.timeout.connect(self.apply_processing)

    def _processing_panel(self):
        page=W.QWidget();form=W.QFormLayout(page);self.controls={}
        form.setRowWrapPolicy(W.QFormLayout.RowWrapPolicy.WrapLongRows);form.setFieldGrowthPolicy(W.QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.baseline_panel_select=button(tr('Select baseline on spectrum [B]','Zaznacz obszary bazy na widmie [B]'),lambda checked:self.activate_plot_tool('baseline',checked),form);self.baseline_panel_select.setCheckable(True)
        self.baseline_source=W.QComboBox();self.baseline_source.currentIndexChanged.connect(self.baseline_source_changed);form.addRow(tr('Baseline mask source','Źródło masek bazy'),self.baseline_source)
        self.baseline_apply_all=button(tr('Apply baseline masks to ALL spectra','Zastosuj maski bazy do WSZYSTKICH widm'),lambda:self.batch_processing('all',baseline_only=True),form);self.batch_buttons.append(self.baseline_apply_all)
        self.baseline_copy_hint=W.QLabel();self.baseline_copy_hint.setWordWrap(True);form.addRow(self.baseline_copy_hint)
        self.reference_panel_select=button(tr('Pick reference on spectrum','Wskaż punkt odniesienia na widmie'),lambda checked:self.activate_plot_tool('reference',checked),form);self.reference_panel_select.setCheckable(True)
        for key,label,value,lo,hi in [('lb_Hz',tr('LB Hz','LB Hz'),.3,0,1000),('gaussian_FWHM_Hz','Gaussian FWHM Hz',0,0,1000),('phase0_deg','PH0 °',0,-36000,36000),('phase1_deg','PH1 ° / SW',0,-1e6,1e6),('pivot_ppm','Pivot ppm',0,-100,100),('ppm_shift',tr('Reference shift ppm','Przesunięcie odniesienia ppm'),0,-100,100),('filter_delay_samples',tr('Filter delay samples','Opóźnienie filtra w próbkach'),0,0,250)]:
            b=spin(value,lo,hi);self.controls[key]=b;form.addRow(label,b);b.valueChanged.connect(self.processing_edited)
        self.fft=W.QSpinBox();self.fft.setRange(16,16777216);self.fft.setValue(262144);self.fft.setSingleStep(1024);self.fft.setKeyboardTracking(False);form.addRow(tr('Exact FFT size','Dokładna liczba punktów FFT'),self.fft);self.fft.valueChanged.connect(self.processing_edited)
        self.base_degree=W.QSpinBox();self.base_degree.setRange(1,5);self.base_degree.setValue(5);form.addRow(tr('Baseline degree','Stopień wielomianu bazy'),self.base_degree);self.base_degree.valueChanged.connect(self.processing_edited)
        self.base_enabled=W.QCheckBox(tr('Subtract baseline','Odejmij bazę'));form.addRow(self.base_enabled);self.base_enabled.toggled.connect(self.processing_edited)
        self.crop=W.QCheckBox(tr('Crop digital-filter band','Przytnij pasmo filtra'));self.crop.setChecked(True);form.addRow(self.crop);self.crop.toggled.connect(self.processing_edited)
        button(tr('Interactive phase…','Interaktywna faza…'),self.manual_phase,form)
        button(tr('Propose PH0','Zaproponuj PH0'),self.auto_phase,form)
        button(tr('Baseline masks…','Maski bazy…'),self.edit_baseline,form)
        button(tr('Clear baseline masks','Wyczyść maski bazy'),self.clear_baseline,form)
        self.tail=W.QCheckBox(tr('Inherited solvent-tail model','Model ogona rozpuszczalnika z DOSY'));form.addRow(self.tail);self.tail.toggled.connect(self.tail_toggled)
        self.tail_center=spin(4.7,-100,100);form.addRow(tr('Solvent centre ppm','Środek rozpuszczalnika ppm'),self.tail_center);self.tail_center.valueChanged.connect(self.processing_edited)
        warning=W.QLabel(tr('Presaturation model. WATERGATE suitability requires assessment. Off by default. Yellow line: baseline preview.','Model presaturacji. Przydatność dla WATERGATE wymaga oceny. Domyślnie wyłączony. Żółta linia: podgląd bazy.'));warning.setWordWrap(True);form.addRow(warning)
        button(tr('Reset processing','Resetuj przetwarzanie'),self.reset_processing,form)
        self.copy_phase=W.QCheckBox(tr('Also copy phase and referencing','Kopiuj także fazę i odniesienie'));form.addRow(self.copy_phase)
        self.batch_selected=button(tr('Copy parameters to selected spectra','Kopiuj parametry do zaznaczonych widm'),lambda:self.batch_processing('selected'),form)
        self.batch_group=button(tr('Copy parameters to complete group','Kopiuj parametry do całej grupy'),lambda:self.batch_processing('group'),form)
        self.batch_buttons.extend((self.batch_selected,self.batch_group))
        note=W.QLabel(tr('Other parameters come from the current spectrum; baseline masks/settings come from the source above. Select destinations by highlighting rows (Ctrl/Shift); checkboxes only control visibility. Empty source masks never clear destination masks.',
            'Pozostałe parametry są kopiowane z bieżącego widma, a ustawienia bazy ze źródła powyżej. Cele zaznacz podświetleniem w drzewie (Ctrl/Shift); pola wyboru sterują widocznością. Puste maski źródła nie kasują masek docelowych.'));note.setWordWrap(True);form.addRow(note)
        for i in range(form.rowCount()):
            item=form.itemAt(i,W.QFormLayout.ItemRole.LabelRole)
            if item and isinstance(item.widget(),W.QLabel):item.widget().setWordWrap(True);item.widget().setMaximumWidth(150)
        self.right.addTab(scroll(page),tr('Processing','Przetwarzanie'))

    def _roi_panel(self):
        page=W.QWidget();v=W.QVBoxLayout(page);self.roi_table=W.QTableWidget(0,5);self.roi_table.setHorizontalHeaderLabels([tr('Name','Nazwa'),'Low ppm','High ppm',tr('Kind','Rodzaj'),tr('On','Wł.')]);self.roi_table.cellChanged.connect(self.roi_changed);v.addWidget(self.roi_table)
        button(tr('Add ROI numerically','Dodaj ROI liczbowo'),self.add_roi,v);button(tr('Remove selected ROI','Usuń wybrane ROI'),self.remove_roi,v)
        button(tr('Edit combined ROI groups…','Edytuj grupy łączonych ROI…'),self.edit_combined,v)
        button(tr('Save ROI preset','Zapisz preset ROI'),self.save_roi_preset,v);button(tr('Load ROI preset','Wczytaj preset ROI'),self.load_roi_preset,v)
        note=W.QLabel(tr('Kind: analysis or exclude. Boundaries are inclusive; overlapping points count once. Drag on the plot with I to add; M to move boundaries.','Rodzaj: analysis lub exclude. Granice są włączone; nakładające się punkty liczone raz. I: rysuj ROI; M: przesuwaj granice.'));note.setWordWrap(True);v.addWidget(note);self.right.addTab(page,'ROI')

    def _analysis_panel(self):
        page=W.QWidget();f=W.QFormLayout(page)
        self.norm=W.QComboBox()
        for k,label in [('none',tr('None','Brak')),('maximum',tr('Maximum absolute intensity','Maksymalna intensywność bezwzględna')),('l2','L2'),('absolute_area',tr('Absolute integrated area','Całka bezwzględna')),('roi_integral',tr('Selected ROI signed integral','Całka wybranego ROI ze znakiem')),('tsp','TSP'),('least_squares',tr('Least squares, no intercept','Najmniejsze kwadraty, bez wyrazu wolnego')),('pqn','PQN')]:self.norm.addItem(label,k)
        f.addRow(tr('Normalization B/D','Normalizacja B/D'),self.norm)
        self.alignment=W.QComboBox()
        for k,label in [('none',tr('None','Brak')),('global',tr('Global rigid','Globalne sztywne')),('local',tr('Local rigid ROI segments','Lokalne sztywne segmenty ROI'))]:self.alignment.addItem(label,k)
        f.addRow(tr('Alignment C/D','Wyrównanie C/D'),self.alignment)
        self.level=W.QComboBox()
        for k,label in [('spectrum',tr('Individual spectrum','Widmo indywidualne')),('preparation',tr('Preparation mean','Średnia przygotowania')),('group',tr('Group mean, diagnostic','Średnia grupy, diagnostycznie'))]:self.level.addItem(label,k)
        f.addRow(tr('Transformation level','Poziom transformacji'),self.level)
        self.shift=spin(.02,0,2,6);f.addRow(tr('Maximum shift ppm','Maksymalne przesunięcie ppm'),self.shift)
        self.shift_hz=spin(12,0,2000,4);f.addRow(tr('Maximum shift Hz','Maksymalne przesunięcie Hz'),self.shift_hz);self.shift_hz.editingFinished.connect(self.hz_changed)
        self.denominator=W.QComboBox();self.denominator.addItem(tr('Reference region range','Zakres odniesienia w ROI'),'reference_region');self.denominator.addItem(tr('Historical full aromatic range','Historyczny pełny zakres aromatyczny'),'historical_aromatic');f.addRow('MAD% A_ref',self.denominator)
        self.tsp_valid=W.QCheckBox(tr('TSP suitability confirmed','Potwierdzona przydatność TSP'));f.addRow(self.tsp_valid)
        self.cross=W.QCheckBox(tr('Cross-condition comparison confirmed','Potwierdzone porównanie różnych warunków'));f.addRow(self.cross)
        button(tr('Normalization domains…','Obszary normalizacji…'),self.edit_norm_domains,f)
        note=W.QLabel(tr('A: original · B: normalized · C: aligned · D: normalized then aligned. No automatic preferred mode. Receiver gain correction is unvalidated and unavailable.','A: oryginalne · B: normalizacja · C: wyrównanie · D: normalizacja, potem wyrównanie. Bez automatycznego wyboru najlepszego trybu. Korekcja gain niezwalidowana i niedostępna.'));note.setWordWrap(True);f.addRow(note)
        button(tr('Calculate all modes [F5]','Oblicz wszystkie tryby [F5]'),self.calculate,f)
        for c in (self.norm,self.alignment,self.level,self.denominator):c.currentIndexChanged.connect(self.analysis_edited)
        for c in (self.shift,self.tsp_valid,self.cross):
            (c.valueChanged if isinstance(c,W.QDoubleSpinBox) else c.toggled).connect(self.analysis_edited)
        self.right.addTab(scroll(page),tr('Analysis','Analiza'))

    def _export_panel(self):
        page=W.QWidget();f=W.QFormLayout(page);self.fig_controls={}
        button(tr('Save current spectrum view…','Zapisz bieżący widok widm…'),self.save_current_view,f)
        f.addRow(W.QLabel(tr('Analytical figure export A–D:','Eksport wykresów analitycznych A–D:')))
        self.fig_kind=W.QComboBox()
        self.fig_kind.addItem(tr('Current spectrum view','Bieżący widok widm'),'current_view')
        for k in ('group_overlay','individual_overlay','stacked','difference','absolute_difference','squared_residual','variability','similarity_matrix','local_similarity','shifts','mode_comparison','multi_panel','pca','clustering'):self.fig_kind.addItem(k.replace('_',' '),k)
        self.fig_kind.currentIndexChanged.connect(self.update_export_controls)
        f.addRow(tr('Figure type','Rodzaj wykresu'),self.fig_kind)
        for key,label,value,lo,hi in [('width_mm',tr('Width mm','Szerokość mm'),180,30,500),('height_mm',tr('Height mm','Wysokość mm'),95,30,500),('font_size',tr('Font size pt','Wielkość fontu pt'),9,4,36),('line_width',tr('Line width pt','Grubość linii pt'),.8,.1,10),('axis_width',tr('Axis width pt','Grubość osi pt'),.7,.1,10),('stack_offset',tr('Export stack offset (0 = auto for current range)','Odstęp w eksporcie (0 = auto dla zoomu)'),0,0,1e15)]:
            c=spin(value,lo,hi,2);self.fig_controls[key]=c;f.addRow(label,c)
        self.dpi=W.QComboBox();self.dpi.addItems(['150','300','600','1200']);self.dpi.setCurrentText('300');f.addRow('DPI',self.dpi)
        self.fig_font=W.QFontComboBox();self.fig_font.setCurrentFont(G.QFont('DejaVu Sans'));f.addRow(tr('Font','Font'),self.fig_font)
        self.fig_legend=W.QCheckBox(tr('Legend','Legenda'));self.fig_legend.setChecked(True);f.addRow(self.fig_legend)
        self.fig_grid=W.QCheckBox(tr('Grid','Siatka'));f.addRow(self.fig_grid)
        self.fig_transparent=W.QCheckBox(tr('Transparent background','Przezroczyste tło'));f.addRow(self.fig_transparent)
        self.fig_y=W.QCheckBox(tr('Intensity axis','Oś intensywności'));self.fig_y.setChecked(True);f.addRow(self.fig_y)
        self.fig_stack_preserve_y=W.QCheckBox(tr('Preserve intensity zoom in stack','Zachowaj zoom intensywności w stacku'));self.fig_stack_preserve_y.setChecked(True)
        self.fig_stack_preserve_y.setToolTip(tr('Keep the displayed Y window for each spectrum; peaks outside it stay clipped. Uncheck to fit full peak heights.',
            'Zachowuje okno osi Y dla każdego widma; wyższe piki pozostają poza kadrem. Wyłącz, aby dopasować skalę do pełnych wysokości pików.'));f.addRow(self.fig_stack_preserve_y)
        self.fig_panel=W.QLineEdit();f.addRow(tr('Panel label','Oznaczenie panelu'),self.fig_panel)
        button(tr('Advanced figure settings…','Zaawansowane ustawienia wykresu…'),self.advanced_figure,f)
        button(tr('Single column preset','Preset jednej kolumny'),lambda:self.apply_figure_options(FigureOptions.single_column()),f)
        button(tr('Double column preset','Preset dwóch kolumn'),lambda:self.apply_figure_options(FigureOptions.double_column()),f)
        button(tr('Save project figure preset','Zapisz preset wykresu w projekcie'),self.save_figure_preset,f)
        button(tr('Load project figure preset','Wczytaj preset wykresu z projektu'),self.load_figure_preset,f)
        button(tr('Preview','Podgląd'),self.preview_figure,f);button(tr('Export PNG TIFF SVG PDF','Eksport PNG TIFF SVG PDF'),self.export_figure,f)
        button(tr('Batch export ROIs and modes','Eksport seryjny ROI i trybów'),self.batch_figures,f)
        button(tr('Scientific report HTML','Raport naukowy HTML'),lambda:self.export_report('html'),f)
        button(tr('Scientific report DOCX','Raport naukowy DOCX'),lambda:self.export_report('docx'),f)
        button(tr('Metrics XLSX','Wyniki XLSX'),lambda:self.export_report('xlsx'),f)
        button(tr('Metrics CSV','Wyniki CSV'),lambda:self.export_report('csv'),f)
        button(tr('Spectral data CSV','Dane widmowe CSV'),self.export_spectral_data,f)
        self.advanced_fig={};self.right.addTab(scroll(page),tr('Export','Eksport'))

    def run_job(self,title,fn,done,guard=True):
        token=self.generation;job=Job(fn);self._jobs.add(job);self.update_batch_buttons();self.statusBar().showMessage(title+'…');self.log.appendPlainText(title)
        def finish(value,error):
            self._jobs.discard(job)
            try:
                if guard and token!=self.generation:
                    self.log.appendPlainText(tr('Discarded obsolete calculation.','Odrzucono nieaktualne obliczenie.'));return
                if error:
                    self.log.appendPlainText(error);self.statusBar().showMessage(tr('Operation failed; see log.','Operacja nie powiodła się; szczegóły w dzienniku.'))
                    W.QMessageBox.warning(self,'NMR Similarity Lab',error.strip().splitlines()[-1]);return
                try:done(value);self.statusBar().showMessage(title+' ✓')
                except Exception:self.log.appendPlainText(traceback.format_exc());W.QMessageBox.warning(self,'NMR Similarity Lab',traceback.format_exc().splitlines()[-1])
            finally:self.update_batch_buttons()
        job.signals.done.connect(finish);self.pool.start(job)

    def checkpoint(self):
        self.undo_stack.append(snapshot(self.project));self.undo_stack=self.undo_stack[-12:];self.redo_stack.clear()
    def invalidate(self,reason=''):
        self.generation+=1;self.result=None;self.dirty=True;self.selected_pair=None
        for table in (self.results_table,self.transforms_table,self.interp_table,self.within_table,self.qc_table,self.attribution_table,self.matrix):table.setRowCount(0)
        self.preview.clear();self.diag_image.clear();self.status_label.setText(tr('Analysis requires recalculation','Analiza wymaga przeliczenia'));self.update_title()
        if reason:self.log.appendPlainText(reason)
    def update_title(self):self.setWindowTitle(f'{self.project.title} — NMR Similarity Lab {__version__}'+(' *' if self.dirty else ''))
    def selected_spectrum(self):return next((s for s in self.project.spectra if s.id==self.selected_id),None)
    def selected_spectra(self):
        ids=[i.data(0,C.Qt.ItemDataRole.UserRole)[1] for i in self.tree.selectedItems() if i.data(0,C.Qt.ItemDataRole.UserRole)[0]=='spectrum']
        return [s for s in self.project.spectra if s.id in ids]

    def baseline_source_spectrum(self):
        return next((s for s in self.project.spectra if s.id==self.baseline_source_id),None)

    def refresh_baseline_source(self):
        if self.baseline_source_spectrum() is None:
            source=next((s for s in self.project.spectra if s.options.get('baseline_regions')),self.selected_spectrum())
            self.baseline_source_id=source.id if source else ''
        self.baseline_source.blockSignals(True);self.baseline_source.clear()
        for s in self.project.spectra:
            self.baseline_source.addItem(f'{s.name} · {len(s.options.get("baseline_regions",[]))} '+tr('regions','obszarów'),s.id)
        self.baseline_source.setCurrentIndex(self.baseline_source.findData(self.baseline_source_id));self.baseline_source.blockSignals(False)
        self.update_baseline_copy_hint()

    def baseline_source_changed(self):
        self.baseline_source_id=self.baseline_source.currentData() or '';self.update_baseline_copy_hint();self.update_batch_buttons()

    def update_baseline_copy_hint(self):
        source=self.baseline_source_spectrum()
        if source and source.options.get('baseline_regions'):
            enabled=source.options.get('baseline_enabled',False)
            text=tr('Copy the same ppm masks and polynomial degree; fit each spectrum separately. ',
                'Kopiuj te same maski ppm i stopień wielomianu; dopasowanie osobne dla każdego widma. ')
            text+=tr('Source subtraction is ON.','W źródle odejmowanie WŁĄCZONE.') if enabled else tr(
                'Source subtraction is OFF: the button copies preview settings.','W źródle odejmowanie WYŁĄCZONE: przycisk kopiuje ustawienia podglądu.')
            self.baseline_copy_hint.setText(text)
        else:self.baseline_copy_hint.setText(tr('First select baseline regions in one spectrum. Empty masks never clear masks in other spectra.',
                'Najpierw zaznacz obszary bazy w jednym widmie. Puste maski nie kasują masek w innych widmach.'))

    def update_batch_buttons(self):
        available=not self._jobs and bool(self.project.spectra)
        for button in self.batch_buttons:button.setEnabled(available)
        source=self.baseline_source_spectrum()
        self.baseline_apply_all.setEnabled(available and bool(source and source.options.get('baseline_regions')))

    def batch_targets(self,scope):
        if scope=='all':return list(self.project.spectra)
        if scope=='group':
            item=self.tree.currentItem();key=item.data(0,C.Qt.ItemDataRole.UserRole) if item else None
            spectrum=self.selected_spectrum();group_ids={key[1]} if key and key[0]=='group' else {spectrum.group_id} if spectrum else set()
            ids=set()
        else:
            keys=[item.data(0,C.Qt.ItemDataRole.UserRole) for item in self.tree.selectedItems()]
            group_ids={key[1] for key in keys if key[0]=='group'};ids={key[1] for key in keys if key[0]=='spectrum'}
        while True:
            expanded=group_ids|{g.id for g in self.project.groups if g.parent_id in group_ids}
            if expanded==group_ids:break
            group_ids=expanded
        return [s for s in self.project.spectra if s.id in ids or s.group_id in group_ids]

    def refresh(self):
        selection={tuple(item.data(0,C.Qt.ItemDataRole.UserRole)) for item in self.tree.selectedItems()}
        current_item=self.tree.currentItem();current_key=tuple(current_item.data(0,C.Qt.ItemDataRole.UserRole)) if current_item else None
        self._filling=True;self.tree.blockSignals(True);self.tree.clear();items={}
        def add_group(g,trail=()):
            if g.id in items:return items[g.id]
            if g.id in trail:raise ValueError('Group hierarchy contains a cycle.')
            parent=next((x for x in self.project.groups if x.id==g.parent_id),None)
            item=W.QTreeWidgetItem([g.name]);item.setData(0,C.Qt.ItemDataRole.UserRole,('group',g.id))
            if parent:add_group(parent,trail+(g.id,)).addChild(item)
            else:self.tree.addTopLevelItem(item)
            items[g.id]=item;return item
        for g in self.project.groups:add_group(g)
        current=None
        for s in self.project.spectra:
            item=W.QTreeWidgetItem([s.preparation+' · '+s.name]);item.setData(0,C.Qt.ItemDataRole.UserRole,('spectrum',s.id));item.setFlags(item.flags()|C.Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(0,C.Qt.CheckState.Checked if s.visible else C.Qt.CheckState.Unchecked);item.setForeground(0,G.QColor(s.color));item.setToolTip(0,tr('Checkbox controls visibility only; inclusion is changed in Edit.','Pole steruje tylko widocznością; udział w analizie zmienisz przez Edytuj.'))
            if s.group_id in items:items[s.group_id].addChild(item)
            else:self.tree.addTopLevelItem(item)
            if s.id==self.selected_id:current=item
        self.tree.expandAll();self.tree.blockSignals(False)
        self.reference.clear();self.grid_reference.clear()
        for g in self.project.groups:self.reference.addItem(tr('Group','Grupa')+': '+g.name,('group',g.id))
        for s in self.project.spectra:self.reference.addItem(s.name,('spectrum',s.id));self.grid_reference.addItem(s.name,s.id)
        if not self.project.settings['reference_id'] and self.project.groups:self.project.settings['reference_id']=self.project.groups[0].id
        if not self.project.settings['grid_reference_id'] and self.project.spectra:self.project.settings['grid_reference_id']=self.project.spectra[0].id
        self.reference.setCurrentIndex(self.reference.findData((self.project.settings['reference_kind'],self.project.settings['reference_id'])))
        self.grid_reference.setCurrentIndex(self.grid_reference.findData(self.project.settings['grid_reference_id']))
        self.region.blockSignals(True);old=self.region.currentText();current_view=self.is_current_view();self.region.clear()
        self.region.addItem(tr('Current view (zoom)','Aktualny widok (zoom)'),CURRENT_VIEW)
        self.region.addItems([r.name for r in self.project.rois if r.enabled and r.kind=='analysis']+list(self.project.combined))
        self.region.setCurrentIndex(0 if current_view or not old else max(0,self.region.findText(old)));self.region.blockSignals(False)
        self.roi_table.blockSignals(True);self.roi_table.setRowCount(len(self.project.rois))
        for i,r in enumerate(self.project.rois):
            for j,v in enumerate((r.name,r.low,r.high,r.kind,'1' if r.enabled else '0')):self.roi_table.setItem(i,j,W.QTableWidgetItem(str(v)))
        self.roi_table.resizeColumnsToContents();self.roi_table.blockSignals(False)
        for combo,key in [(self.norm,'normalization'),(self.alignment,'alignment'),(self.level,'transform_level'),(self.denominator,'denominator_policy')]:combo.setCurrentIndex(combo.findData(self.project.settings[key]))
        self.shift.setValue(self.project.settings['max_shift_ppm']);self.tsp_valid.setChecked(self.project.settings['tsp_validated']);self.cross.setChecked(self.project.settings['cross_conditions_confirmed'])
        self._filling=False
        if current:self.tree.setCurrentItem(current)
        elif self.project.spectra:
            self.selected_id=self.project.spectra[0].id
            for item in self.tree.findItems('*',C.Qt.MatchFlag.MatchWildcard|C.Qt.MatchFlag.MatchRecursive):
                if tuple(item.data(0,C.Qt.ItemDataRole.UserRole))==('spectrum',self.selected_id):self.tree.setCurrentItem(item);break
        all_items=self.tree.findItems('*',C.Qt.MatchFlag.MatchWildcard|C.Qt.MatchFlag.MatchRecursive)
        selected_items=[item for item in all_items if tuple(item.data(0,C.Qt.ItemDataRole.UserRole)) in selection]
        if selected_items:
            self.tree.blockSignals(True);self.tree.clearSelection()
            for item in selected_items:item.setSelected(True)
            current_item=next((item for item in all_items if tuple(item.data(0,C.Qt.ItemDataRole.UserRole))==current_key),None)
            if current_item:self.tree.setCurrentItem(current_item,0,C.QItemSelectionModel.SelectionFlag.NoUpdate)
            self.tree.blockSignals(False)
        self.refresh_baseline_source();self.load_processing();self.draw();self.fill_metadata();self.update_batch_buttons()

    def load_processing(self):
        s=self.selected_spectrum()
        if not s:return
        self._filling=True
        for k,c in self.controls.items():c.setValue(s.options[k])
        self.fft.setValue(s.options.get('fft_size') or s.diagnostics['nfft']);self.base_degree.setValue(s.options['baseline_degree']);self.base_enabled.setChecked(s.options['baseline_enabled']);self.crop.setChecked(s.options['crop_filter']);self.tail.setChecked(s.options.get('baseline_solvent_tail',False));self.tail_center.setValue(s.options.get('solvent_center_ppm') or 4.7)
        self.shift_hz.setValue(self.shift.value()*s.metadata['x_frequency_Hz']/1e6);self._filling=False
    def tree_selected(self,item,*_):
        if item is None:return
        k,sid=item.data(0,C.Qt.ItemDataRole.UserRole)
        if k=='spectrum':self.process_timer.stop();self.selected_id=sid;self.load_processing();self.draw()
    def tree_changed(self,item,_):
        if self._filling:return
        k,sid=item.data(0,C.Qt.ItemDataRole.UserRole)
        if k=='spectrum':
            s=next(s for s in self.project.spectra if s.id==sid);visible=item.checkState(0)==C.Qt.CheckState.Checked
            if s.visible==visible:return
            self.checkpoint();s.visible=visible;self.dirty=True;self.update_title();self.draw()
    def reference_changed(self):
        if self._filling or self.reference.currentData() is None:return
        self.checkpoint();kind,sid=self.reference.currentData();self.project.settings.update(reference_kind=kind,reference_id=sid);self.invalidate()
    def grid_changed(self):
        if self._filling or self.grid_reference.currentData() is None:return
        self.checkpoint();self.project.settings['grid_reference_id']=self.grid_reference.currentData();self.invalidate()
    def fill_metadata(self):
        records=[]
        for r in reports.acquisition_rows(self.project):
            row={'parameter':r['parameter'],'different':'Δ' if r['different'] else ''}
            row.update({s.id:v for s,v in zip(self.project.spectra,r['values'])});records.append(row)
        self.metadata_table.fill(records,[('parameter',tr('Parameter','Parametr')),('different','Δ')]+[(s.id,s.name) for s in self.project.spectra])
        for i in range(self.metadata_table.rowCount()):
            if self.metadata_table.item(i,1).text()=='Δ':
                for j in range(self.metadata_table.columnCount()):self.metadata_table.item(i,j).setBackground(G.QColor('#63451d'))

    def processing_options(self,s):
        o=deepcopy(s.options)
        for k,c in self.controls.items():o[k]=c.value()
        o.update(fft_size=self.fft.value(),baseline_degree=self.base_degree.value(),baseline_enabled=self.base_enabled.isChecked(),crop_filter=self.crop.isChecked(),baseline_solvent_tail=self.tail.isChecked(),solvent_center_ppm=self.tail_center.value())
        if self.tail.isChecked():o['solvent_suitability_confirmed']=True
        return o
    def processing_edited(self,*_):
        if not self._filling and self.selected_spectrum():
            self.invalidate(tr('Processing edited; dependent results cleared.','Zmieniono przetwarzanie; wyczyszczono zależne wyniki.'));self.process_timer.start()
    def apply_processing(self,options=None,reference_operation=None):
        self.process_timer.stop()
        s=self.selected_spectrum()
        if not s:return
        o=options or self.processing_options(s);raw=RawData(s.arrays['fid'],s.metadata);sid=s.id;bounds=[(r.low,r.high) for r in self.project.rois if r.enabled and r.kind=='analysis']
        serial=self._process_serial.get(sid,0)+1;self._process_serial[sid]=serial
        self.invalidate()
        def done(ds):
            target=next((x for x in self.project.spectra if x.id==sid),None)
            if target is not s or self._process_serial.get(sid)!=serial:return
            if ds.options['baseline_enabled']:
                from .processing import validate_baseline_roi_overlap
                validate_baseline_roi_overlap(ds.options['baseline_regions'],[(r.low,r.high) for r in self.project.rois if r.enabled and r.kind=='analysis'])
            baseline_changed=any(target.options.get(k)!=ds.options.get(k) for k in BASELINE_KEYS)
            self.checkpoint();target.set_dataset(ds)
            if baseline_changed and ds.options.get('baseline_regions'):self.baseline_source_id=sid
            if reference_operation is not None:
                target.metadata['referencing_confirmed']=True;target.metadata['reference_operation']=reference_operation
            self.invalidate();self.refresh();self.update_title()
            for warning in ds.diagnostics.get('warnings',[]):self.log.appendPlainText(warning)
            if self._calculate_when_ready:self._calculate_when_ready=False;C.QTimer.singleShot(0,self.calculate)
        self.run_job(tr('Processing FID','Przetwarzanie FID'),lambda:process_fids(raw,o,bounds),done,guard=False)
    def manual_phase(self):
        s=self.selected_spectrum()
        if not s:return
        if self._jobs:self.statusBar().showMessage(tr('Wait for processing to finish.','Poczekaj na zakończenie przetwarzania.'));return
        dialog=PhaseWindow(s.dataset(),self,appearance=SpectrumAppearance(color=s.color),language_code=language())
        dialog.applied.connect(lambda changes:self.apply_processing({**deepcopy(s.options),**changes}));dialog.exec()
    def auto_phase(self):
        s=self.selected_spectrum()
        if not s:return
        value=starting_phase0(s.dataset())
        if value is None:W.QMessageBox.information(self,'PH0',tr('No stable coherent peak phase estimate. Use manual phasing.','Brak stabilnego oszacowania fazy. Użyj fazowania ręcznego.'));return
        self.controls['phase0_deg'].setValue(s.options['phase0_deg']+value)
    def edit_baseline(self):
        s=self.selected_spectrum()
        if not s:return
        dialog=W.QDialog(self);dialog.setWindowTitle(tr('Baseline regions','Obszary bazy'));v=W.QVBoxLayout(dialog);editor=RangesEditor(s.options['baseline_regions']);v.addWidget(editor)
        bar=W.QDialogButtonBox(W.QDialogButtonBox.StandardButton.Ok|W.QDialogButtonBox.StandardButton.Cancel);v.addWidget(bar);bar.accepted.connect(dialog.accept);bar.rejected.connect(dialog.reject)
        if dialog.exec():
            try:o=self.processing_options(s);o['baseline_regions']=editor.values();self.apply_processing(o)
            except Exception as exc:self.error(exc)
    def clear_baseline(self):
        s=self.selected_spectrum()
        if s:
            o=self.processing_options(s);o.update(baseline_regions=[],baseline_enabled=False);self.apply_processing(o)
    def tail_toggled(self,on):
        if self._filling:return
        if on and W.QMessageBox.question(self,tr('Solvent-tail model','Model ogona'),tr('This is a presaturation model. Have you assessed WATERGATE suitability and selected peak-free wing masks?','To model presaturacji. Czy oceniono przydatność dla WATERGATE i wskazano maski skrzydeł bez sygnałów?'))!=W.QMessageBox.StandardButton.Yes:
            self.tail.blockSignals(True);self.tail.setChecked(False);self.tail.blockSignals(False);return
        self.processing_edited()
    def reset_processing(self):
        s=self.selected_spectrum()
        if s:self.apply_processing(default_options(RawData(s.arrays['fid'],s.metadata)))
    def batch_processing(self,scope,baseline_only=False):
        # bool scopes remain compatible with the original selected/group callbacks.
        if isinstance(scope,bool):scope='group' if scope else 'selected'
        s=self.selected_spectrum()
        if not s:return
        if self._jobs:
            self.statusBar().showMessage(tr('Wait for processing to finish before copying settings.','Poczekaj na zakończenie przetwarzania przed kopiowaniem ustawień.'));return
        targets=self.batch_targets(scope)
        if not targets:
            self.statusBar().showMessage(tr('Highlight destination rows in the project tree (Ctrl/Shift).','Podświetl widma docelowe w drzewie projektu (Ctrl/Shift).'));return
        baseline_source=self.baseline_source_spectrum()
        if baseline_only and not (baseline_source and baseline_source.options.get('baseline_regions')):
            self.statusBar().showMessage(tr('Select a baseline source with non-empty masks.','Wybierz źródło z zaznaczonymi maskami bazy.'));return
        self.process_timer.stop()
        source=self.processing_options(s);jobs=[];bounds=[(r.low,r.high) for r in self.project.rois if r.enabled and r.kind=='analysis']
        baseline=source if baseline_source is s else deepcopy(baseline_source.options) if baseline_source else None
        expected=[]
        for target in targets:
            o=copy_processing_options(target.options,source,baseline_source=baseline,baseline_only=baseline_only,copy_phase=self.copy_phase.isChecked())
            serial=self._process_serial.get(target.id,0)+1;self._process_serial[target.id]=serial;expected.append((target,serial,deepcopy(target.options)))
            jobs.append((target.id,RawData(target.arrays['fid'],target.metadata),o))
        project=self.project
        if not baseline or not baseline.get('baseline_regions'):
            self.log.appendPlainText(tr('Empty baseline source: existing destination masks/settings are preserved.',
                'Puste źródło bazy: zachowano dotychczasowe maski i ustawienia bazy widm docelowych.'))
        self.invalidate()
        def done(rows):
            current_bounds=[(r.low,r.high) for r in self.project.rois if r.enabled and r.kind=='analysis']
            if project is not self.project or current_bounds!=bounds or any(
                    next((s for s in self.project.spectra if s.id==target.id),None) is not target
                    or self._process_serial.get(target.id)!=serial or target.options!=original for target,serial,original in expected):
                self.log.appendPlainText(tr('Batch cancelled because destination data or ROI settings changed. No partial copy was applied.',
                    'Kopiowanie przerwane, bo zmieniły się dane docelowe lub ROI. Nie zastosowano częściowej kopii.'));return
            self.checkpoint()
            for sid,ds in rows:next(x for x in self.project.spectra if x.id==sid).set_dataset(ds)
            self.invalidate();self.refresh()
        title=tr('Copying baseline masks','Kopiowanie masek bazy') if baseline_only else tr('Batch processing','Przetwarzanie seryjne')
        title+=f' · {len(targets)} '+tr('spectra','widm')
        if baseline and baseline.get('baseline_regions'):title+=tr(' · baseline source: ',' · źródło bazy: ')+baseline_source.name
        self.run_job(title,lambda:[(sid,process_fids(raw,o,bounds)) for sid,raw,o in jobs],done,guard=False)

    def activate_plot_tool(self,mode,checked=True):
        if checked and self.selected_spectrum() is None:
            self.statusBar().showMessage(tr('Select an individual spectrum first.','Najpierw wybierz pojedyncze widmo.'));return
        self.tool.setCurrentIndex(self.tool.findData(mode if checked else 'zoom'))
        self.center.setCurrentIndex(0);self.plot.setFocus()

    def set_tool(self):
        previous=self.box.mode;self.box.mode=self.tool.currentData();self.box.hide_selection_preview()
        if self.box.mode=='baseline' and previous!='baseline':self.show_baseline_regions.setChecked(True)
        if self.box.mode in ('roi','modify','split') and previous!=self.box.mode:self.show_roi_regions.setChecked(True)
        if self.box.mode in ('baseline','reference'):
            self.view.setCurrentIndex(self.view.findData('processed'))
        self.draw()

    def baseline_display_changed(self):
        self.settings.setValue('display/show_baseline_regions',self.show_baseline_regions.isChecked())
        self.settings.setValue('display/show_before_baseline',self.show_before_baseline.isChecked())
        self.settings.setValue('display/show_roi_regions',self.show_roi_regions.isChecked());self.settings.setValue('display/show_roi_labels',self.show_roi_labels.isChecked());self.settings.sync()
        self.draw()

    def view_changed(self):
        if hasattr(self,'display_offset') and self.view.currentData() in ('processed_stacked','stacked') and self.display_offset.value()==0:
            visible=[s for s in self.project.spectra if s.visible]
            data=self.active_data() if self.view.currentData()=='stacked' else None
            arrays=[data['values'][s.id][data['mask']] if data is not None and s.id in data['values'] else s.arrays['processed'] for s in visible]
            offset=max((float(np.ptp(a)) for a in arrays if len(a)),default=1.)*1.1
            self.display_offset.blockSignals(True);self.display_offset.setValue(max(.01,offset));self.display_offset.blockSignals(False)
        self.draw()

    def sync_plot_tools(self):
        s=self.selected_spectrum();mode=self.box.mode
        for button,active_mode in ((self.baseline_select,'baseline'),(self.baseline_panel_select,'baseline'),(self.reference_select,'reference'),(self.reference_panel_select,'reference')):
            button.setEnabled(s is not None);button.setChecked(mode==active_mode)
        self.plot.viewport().setCursor(C.Qt.CursorShape.CrossCursor if mode in ('baseline','reference','roi') else C.Qt.CursorShape.ArrowCursor)
        if s and mode=='baseline':
            text=tr('Baseline: drag over signal-free regions. Only the selected spectrum is shown: ','Baza: przeciągnij po obszarach bez sygnałów. Wyświetlane jest wybrane widmo: ')+s.name
            text+=tr(' · Selected regions: ',' · Zaznaczone obszary: ')+str(len(s.options['baseline_regions']))
            if s.diagnostics.get('warnings'):text+=' · '+s.diagnostics['warnings'][0]
        elif s and mode=='reference':text=tr('Move the vertical cursor to the reference signal in ','Ustaw pionowy kursor na sygnale odniesienia na widmie ')+s.name+tr(' and click. The line position will be assigned to the target ppm value.',' i kliknij. Położenie linii otrzyma wartość ustawioną w polu Cel [ppm].')
        else:text=tr('Zoom: drag to select ppm range; double-click to restore the full spectrum.','Zoom: przeciągnij, aby powiększyć zakres ppm; dwuklik przywraca całe widmo.') if mode=='zoom' else ''
        if self.is_current_view():
            text+=('\n' if text else '')+tr('Plot: complete zoom range. ROI results/diagnostics: ','Wykres: cały zakres zoomu. Wyniki i diagnostyka ROI: ')+self.analysis_region()
        self.tool_hint.setText(text);self.tool_hint.setVisible(bool(text))
        self.update_export_controls()

    def full_spectrum(self):
        self.box.hide_selection_preview()
        # Display clipping can make pyqtgraph's autoRange see only the zoomed
        # points. Fit the original plotted arrays, never the clipped display cache.
        bounds=[]
        for item in self.plot.listDataItems():
            if hasattr(item,'getOriginalDataset'):x,y=item.getOriginalDataset()
            else:x,y=item.getData()
            if x is None or y is None:continue
            finite=np.isfinite(x)&np.isfinite(y)
            if finite.any():bounds.append((float(np.min(x[finite])),float(np.max(x[finite])),float(np.min(y[finite])),float(np.max(y[finite]))))
        if bounds:
            self.box.setRange(xRange=(min(b[0] for b in bounds),max(b[1] for b in bounds)),
                              yRange=(min(b[2] for b in bounds),max(b[3] for b in bounds)),padding=.02)
        else:self.plot.autoRange()
    def drag_region(self,a,b):
        low,high=sorted((a,b))
        if self.box.mode=='baseline':
            s=self.selected_spectrum()
            if self._jobs:
                self.statusBar().showMessage(tr('Wait for the previous baseline preview to finish.','Poczekaj na zakończenie podglądu poprzedniego obszaru bazy.'));return
            if s:o=self.processing_options(s);o['baseline_regions'].append([low,high]);self.apply_processing(o)
        elif self.box.mode=='roi':
            self.checkpoint();self.project.rois.append(ROI(f'ROI {len(self.project.rois)+1}',low,high));self.invalidate();self.refresh()
    def click_reference(self,ppm):
        if self.box.mode!='reference':return
        s=self.selected_spectrum()
        if self._jobs:
            self.statusBar().showMessage(tr('Wait for processing to finish, then click the reference signal.','Poczekaj na zakończenie przetwarzania, a następnie kliknij sygnał odniesienia.'));return
        if s:
            operation=dict(clicked_ppm=ppm,target_ppm=self.reference_target.value())
            o=self.processing_options(s);o['ppm_shift']+=self.reference_target.value()-ppm;self.apply_processing(o,reference_operation=operation)
            self.tool.setCurrentIndex(self.tool.findData('zoom'))
    def add_roi(self):
        dialog=FieldsDialog('ROI',[('name',tr('Name','Nazwa'),'ROI',None),('low','Low ppm',.5,None),('high','High ppm',1.,None),('kind',tr('Kind','Rodzaj'),'analysis',[(tr('Analysis','Analiza'),'analysis'),(tr('Exclusion','Wykluczenie'),'exclude')])],self)
        if not dialog.exec():return
        try:
            r=ROI(**dialog.values());self.checkpoint();self.project.rois.append(r);self.invalidate();self.refresh()
        except Exception as exc:self.error(exc)
    def remove_roi(self):
        i=self.roi_table.currentRow()
        if i<0:return
        self.checkpoint();rid=self.project.rois[i].id;self.project.rois.pop(i)
        for ids in self.project.combined.values():
            if rid in ids:ids.remove(rid)
        self.invalidate();self.refresh()
    def roi_changed(self,row,col):
        if self._filling:return
        try:
            vals=[self.roi_table.item(row,j).text() for j in range(5)];old=self.project.rois[row]
            r=ROI(vals[0],float(vals[1]),float(vals[2]),id=old.id,kind=vals[3],enabled=vals[4].lower() in ('1','true','yes'))
            if r.kind not in ('analysis','exclude'):raise ValueError('ROI kind: analysis / exclude')
            self.checkpoint();self.project.rois[row]=r;self.invalidate();self.refresh()
        except Exception as exc:self.error(exc);self.refresh()
    def roi_moved(self,rid,item):
        low,high=item.getRegion();self.checkpoint();r=next(r for r in self.project.rois if r.id==rid);r.low=low;r.high=high;self.invalidate();self.refresh()
    def split_roi(self,rid,cut):
        r=next((r for r in self.project.rois if r.id==rid),None)
        if not r or not r.low<cut<r.high:return
        self.checkpoint();old_high=r.high;r.high=cut;new=ROI(r.name+' part 2',np.nextafter(cut,np.inf),old_high,kind=r.kind);self.project.rois.append(new)
        for ids in self.project.combined.values():
            if rid in ids:ids.append(new.id)
        self.invalidate();self.refresh()
    def edit_combined(self):
        names={r.id:r.name for r in self.project.rois};value={k:[names[i] for i in ids if i in names] for k,ids in self.project.combined.items()}
        text,ok=W.QInputDialog.getMultiLineText(self,tr('Combined ROI groups','Łączone grupy ROI'),'JSON {"group": ["ROI name", …]}',json.dumps(value,ensure_ascii=False,indent=2))
        if ok:
            try:
                data=json.loads(text);mapping={r.name:r.id for r in self.project.rois};combined={name:[mapping[n] for n in values] for name,values in data.items()}
                self.checkpoint();self.project.combined=combined;self.invalidate();self.refresh()
            except Exception as exc:self.error(exc)
    def save_roi_preset(self):
        path,_=W.QFileDialog.getSaveFileName(self,tr('ROI preset','Preset ROI'),'Semaglutide_API_formulation.json','JSON (*.json)')
        if path:Path(path).write_text(json.dumps(dict(name='Semaglutide — API and formulation',rois=[asdict(r) for r in self.project.rois],combined=self.project.combined),ensure_ascii=False,indent=2),encoding='utf-8')
    def load_roi_preset(self):
        path,_=W.QFileDialog.getOpenFileName(self,tr('ROI preset','Preset ROI'),'','JSON (*.json)')
        if path:
            try:
                data=json.loads(Path(path).read_text(encoding='utf-8'));rois=[ROI(**r) for r in data['rois']];self.checkpoint();self.project.rois=rois;self.project.combined=data['combined'];self.invalidate();self.refresh()
            except Exception as exc:self.error(exc)

    def analysis_edited(self,*_):
        if self._filling:return
        self.checkpoint();self.project.settings.update(normalization=self.norm.currentData(),alignment=self.alignment.currentData(),transform_level=self.level.currentData(),max_shift_ppm=self.shift.value(),denominator_policy=self.denominator.currentData(),tsp_validated=self.tsp_valid.isChecked(),cross_conditions_confirmed=self.cross.isChecked())
        s=self.selected_spectrum()
        if s:self.shift_hz.setValue(self.shift.value()*s.metadata['x_frequency_Hz']/1e6)
        self.invalidate()
    def hz_changed(self):
        s=self.selected_spectrum()
        if s:self.shift.setValue(self.shift_hz.value()/(s.metadata['x_frequency_Hz']/1e6))
    def edit_norm_domains(self):
        dialog=W.QDialog(self);dialog.resize(560,500);dialog.setWindowTitle(tr('Normalization domains','Obszary normalizacji'));v=W.QVBoxLayout(dialog)
        note=W.QLabel(tr('Empty fitting regions use all enabled analytical ROIs. Exclusions also include project exclusion ROIs.','Pusta lista dopasowania oznacza wszystkie włączone ROI analizy. Uwzględniane są także wykluczenia z projektu.'));note.setWordWrap(True);v.addWidget(note);tabs=W.QTabWidget();v.addWidget(tabs)
        editors={}
        for key,label in [('normalization_regions',tr('Fitting regions','Obszary dopasowania')),('normalization_exclusions',tr('Exclusions','Wykluczenia')),('tsp_region','TSP'),('historical_aromatic',tr('Historical aromatic denominator','Historyczny mianownik aromatyczny'))]:
            ranges=self.project.settings[key];ranges=[ranges] if key in ('tsp_region','historical_aromatic') else ranges;editor=RangesEditor(ranges);editors[key]=editor;tabs.addTab(editor,label)
        bar=W.QDialogButtonBox(W.QDialogButtonBox.StandardButton.Ok|W.QDialogButtonBox.StandardButton.Cancel);v.addWidget(bar);bar.accepted.connect(dialog.accept);bar.rejected.connect(dialog.reject)
        if dialog.exec():
            try:
                data={key:editor.values() for key,editor in editors.items()}
                for key in ('tsp_region','historical_aromatic'):
                    if len(data[key])!=1:raise ValueError('TSP and historical aromatic denominator require exactly one region.')
                    data[key]=data[key][0]
                self.checkpoint();self.project.settings.update(data);self.invalidate()
            except Exception as exc:self.error(exc)
    def calculate(self):
        if self.process_timer.isActive():self._calculate_when_ready=True;self.process_timer.stop();self.apply_processing();return
        if self._jobs:
            self.statusBar().showMessage(tr('Wait for the current operation to finish.','Poczekaj na zakończenie bieżącej operacji.'));return
        p=snapshot(self.project)
        def done(result):
            if result.fingerprint!=self.project.fingerprint():return
            self.result=result;self.status_label.setText(tr('Analysis current · A–D retained','Analiza aktualna · zachowane tryby A–D'));self.show_results()
            if self.view.currentData()=='processed':self.view.setCurrentIndex(self.view.findData('means'))
        self.run_job(tr('Comparing modes A–D','Porównywanie trybów A–D'),lambda:analyze(p),done)
    def require_result(self):
        try:reports.current(self.project,self.result);return True
        except Exception as exc:self.error(exc);return False
    def is_current_view(self):return self.region.currentData()==CURRENT_VIEW
    def analysis_region(self):
        names=[self.region.itemText(i) for i in range(self.region.count()) if self.region.itemData(i)!=CURRENT_VIEW]
        if not self.is_current_view() and self.region.currentText() in names:return self.region.currentText()
        return self._analysis_region if self._analysis_region in names else 'Combined API' if 'Combined API' in names else next(iter(names),'')
    def region_changed(self):
        if not self.is_current_view():self._analysis_region=self.region.currentText()
        self.show_results()
    def active_data(self):
        if self.result is None:return None
        mode=self.result.modes.get(self.mode.currentText(),{})
        return mode.get('regions',{}).get(self.analysis_region())
    def plot_data(self):
        if not self.is_current_view():return self.active_data()
        if self.result is None:return None
        mode=self.result.modes.get(self.mode.currentText(),{})
        if 'error' in mode:raise ValueError(mode['error'])
        if 'full_view_error' in mode:
            raise ValueError(tr('Local ROI alignment has no continuous spectrum between ROIs. Choose global alignment or mode A/B.',
                                'Wyrównanie lokalne nie tworzy ciągłego widma pomiędzy ROI. Wybierz wyrównanie globalne albo tryb A/B.'))
        if 'full_view' not in mode:raise ValueError(tr('Recalculate A–D to load the full spectrum view.','Przelicz A–D, aby udostępnić pełny widok widma.'))
        return mode['full_view']
    def show_results(self,*_):
        if self.result is None:self.draw();return
        region=self.analysis_region();rows=[r for r in self.result.rows if r['region']==region]
        self.results_table.setToolTip(tr('Analytical ROI: ','Analityczny ROI: ')+region)
        priority={'group_mean':0,'within_preparation':1,'reference_vs_all':2,'individual':3,'between_preparation':4}
        rows.sort(key=lambda r:(priority.get(r['kind'],9),r['mode']))
        self.results_table.fill(rows,[('mode','Mode'),('kind','Comparison'),('region','ROI'),('x_label','x'),('y_label','y'),('n','Points'),('pearson','Pearson'),('cosine','Cosine'),('rmse','RMSE'),('mad','MAD'),('mad_pct','MAD %'),('denominator','A_ref'),('undefined','Undefined')])
        summaries=[]
        for r in self.result.summaries:
            if r['region']!=region:continue
            for metric in ('pearson','cosine','rmse','mad','mad_pct'):summaries.append({**{k:r[k] for k in ('mode','group','n_preparations','pairs')},'metric':metric,**r[metric]})
        self.within_table.fill(summaries,[(k,k) for k in ('mode','group','n_preparations','pairs','metric','minimum','maximum','mean','median','sd')])
        trans=[]
        for rec in self.result.transformations:
            r=rec.copy();s=next((s for s in self.project.spectra if s.id==r['entity']),self.project.spectra[0]);r['shift_Hz']=r.get('shift_ppm',0)*s.metadata['x_frequency_Hz']/1e6;trans.append(r)
        self.transforms_table.fill(trans,[(k,k) for k in ('mode','label','scope','region','method','factor','shift_ppm','shift_Hz','residual_rmse','at_bound')])
        self.interp_table.fill(self.result.interpolation,[(k,k) for k in ('spectrum','region','n','rmse','max_abs')]);self.qc_table.fill(self.result.qc,[(k,k) for k in ('severity','code','message')]);self.draw_matrix();self.draw()
        self.attribution_table.fill([r for r in self.result.attribution if r['region']==region],[(k,k) for k in ('mode','region','component','x_label','y_label','n','sse_percent','sae_percent')])
    def result_clicked(self,row,col):
        item=self.results_table.item(row,col)
        if item:
            r=item.data(C.Qt.ItemDataRole.UserRole);self.selected_pair=(r['x'],r['y']);self.mode.setCurrentText(r['mode']);self.region.setCurrentText(r['region']);self.view.setCurrentIndex(self.view.findData('difference'));self.center.setCurrentIndex(0);self.draw()
    def draw_matrix(self):
        data=self.active_data()
        if data is None:self.matrix.setRowCount(0);return
        ids=[k for k in data['values'] if ':' not in k]+[k for k in data['values'] if k.startswith('group:')];self.matrix_ids=ids;self.matrix.setSortingEnabled(False);self.matrix.clear();self.matrix.setRowCount(len(ids));self.matrix.setColumnCount(len(ids));self.matrix.setHorizontalHeaderLabels([self.result.labels[k] for k in ids]);self.matrix.setVerticalHeaderLabels([self.result.labels[k] for k in ids]);metric=self.metric_combo.currentText()
        vals=[]
        for a in ids:
            vals.append([metrics(data['values'][a][data['mask']],data['values'][b][data['mask']],data['denominator'])[metric] for b in ids])
        finite=[v for row in vals for v in row if v is not None];low=min(finite,default=0);high=max(finite,default=1)
        cmap=pg.colormap.get('viridis' if metric in ('pearson','cosine') else 'magma')
        for i,row in enumerate(vals):
            for j,value in enumerate(row):
                item=W.QTableWidgetItem(reports.scalar(value));item.setToolTip(metric+' · '+self.result.labels[ids[i]]+' / '+self.result.labels[ids[j]])
                if value is not None:
                    ratio=(value-low)/(high-low) if high>low else .5
                    if metric not in ('pearson','cosine'):ratio=1-ratio
                    item.setBackground(cmap.mapToQColor(ratio));item.setForeground(G.QColor('white' if ratio<.55 else 'black'))
                self.matrix.setItem(i,j,item)
        self.matrix.resizeColumnsToContents()
    def matrix_clicked(self,row,col):
        if not self.result:return
        self.selected_pair=(self.matrix_ids[row],self.matrix_ids[col]);self.view.setCurrentIndex(self.view.findData('difference'));self.center.setCurrentIndex(0);self.draw()

    def plot_line(self,x,y,label,color,mask=None,segments=None,offset=0.,dashed=False):
        mask=np.ones(len(x),bool) if mask is None else mask
        segments=np.zeros(len(x),int) if segments is None else segments
        first=True;curves=[];color=G.QColor(color);color.setAlphaF(self.display_alpha.value())
        for seg in np.unique(segments[mask]):
            for index in runs(mask&(segments==seg)):
                curve=self.plot.plot(x[index],y[index]+offset,pen=pg.mkPen(color,width=1.2,style=C.Qt.PenStyle.DashLine if dashed else C.Qt.PenStyle.SolidLine),name=label if first else None)
                self._view_lines.append(dict(x=x[index],y=y[index]+offset,label=label if first else None,color=color.name(),alpha=color.alphaF(),dashed=dashed))
                curve.setDownsampling(auto=True,method='peak');curve.setClipToView(True);first=False;curves.append(curve)
        return curves
    def draw(self,*_):
        if not hasattr(self,'plot'):return
        self.sync_plot_tools()
        self.plot.clear();self.reference_cursor=None;self.fid_plot.clear();self.residual_plot.clear();self.residual_plot.hide();self.box.split_regions={};view=self.view.currentData();s=self.selected_spectrum();self._plot_error=''
        try:data=self.plot_data() if view not in ('processed','processed_stacked') else None
        except ValueError as exc:data=None;self._plot_error=str(exc)
        self.baseline_region_items=[];self.before_baseline_items=[];self.roi_label_items=[]
        self._view_lines=[];self._view_bands=[];self._view_regions=[];self._view_residual=[]
        processed=view in ('processed','processed_stacked') or data is None and not self._plot_error
        self.show_before_baseline.setEnabled(bool(s and s.options['baseline_enabled'] and processed))
        if self._plot_error:
            self.cursor.setText(self._plot_error);self.tool_hint.setText(self.tool_hint.text()+'\n'+self._plot_error);self.tool_hint.show()
        elif not processed:
            values=data['values'];mask=data['mask'];x=self.result.grid;segments=data['segments'];groups=[k for k in values if k.startswith('group:')]
            if self.result.reference in groups:groups=[self.result.reference]+[key for key in groups if key!=self.result.reference]
            pair=self.selected_pair if self.selected_pair and all(k in values for k in self.selected_pair) else tuple(groups[:2])
            if len(pair)==2 and view not in ('difference','absolute','squared'):
                a,b=pair;residual=values[b]-values[a]
                for seg in np.unique(segments[mask]):
                    for index in runs(mask&(segments==seg)):
                        curve=self.residual_plot.plot(x[index],residual[index],pen='#fba66b');curve.setDownsampling(auto=True,method='peak');curve.setClipToView(True)
                        self._view_residual.append(dict(x=x[index],y=residual[index],color='#fba66b'))
                self.residual_plot.show()
            ids=[k for k in values if ':' not in k] if view in ('individual','original','stacked') else groups
            hidden={s.id for s in self.project.spectra if not s.visible};ids=[k for k in ids if k not in hidden]
            if view in ('difference','absolute','squared') and len(pair)==2:
                a,b=pair;y=values[b]-values[a]
                if view=='absolute':y=np.abs(y)
                elif view=='squared':y=y*y
                self.plot_line(x,y,self.result.labels[b]+' − '+self.result.labels[a],'#fba66b',mask,segments)
                residual=np.abs(y[mask]);index=np.flatnonzero(mask)[int(np.argmax(residual))];self.cursor.setText(f'Max |residual|: {x[index]:.6f} ppm; {y[index]:.8g}')
            else:
                for i,key in enumerate(ids):
                    color=['#67e8f9','#fba66b','#b8a1f3','#a3cc74'][i%4];offset=i*self.display_offset.value() if view=='stacked' else 0.
                    self.plot_line(x,values[key],self.result.labels[key],color,mask,segments,offset)
                    if view=='original':
                        source=next((z for z in self.project.spectra if z.id==key),None)
                        if source:self.plot_line(source.arrays['ppm'],source.arrays['processed'],source.name+' · original','#8292a8',dashed=True)
                    if view in ('variability','minmax') and key in data['variability']:
                        v=data['variability'][key];low=values[key]-v['sd'] if view=='variability' and v['sd'] is not None else v['minimum'] if view=='minmax' else None;high=values[key]+v['sd'] if view=='variability' and v['sd'] is not None else v['maximum'] if view=='minmax' else None
                        if low is not None:
                            for index in runs(mask):
                                a=pg.PlotCurveItem(x[index],low[index]);b=pg.PlotCurveItem(x[index],high[index]);self.plot.addItem(a);self.plot.addItem(b);self.plot.addItem(pg.FillBetweenItem(a,b,brush=pg.mkBrush(G.QColor(color).red(),G.QColor(color).green(),G.QColor(color).blue(),35)))
                                self._view_bands.append(dict(x=x[index],low=low[index],high=high[index],color=color))
        else:
            offsets={}
            for source in self.project.spectra:
                if self.box.mode in ('baseline','reference'):
                    if source is not s:continue
                elif not source.visible:continue
                offset=len(offsets)*self.display_offset.value() if view in ('processed_stacked','stacked') else 0.
                offsets[source.id]=offset
                self.plot_line(source.arrays['ppm'],source.arrays['processed'],source.name,source.color,offset=offset)
            if s and s.id in offsets and s.diagnostics.get('baseline') is not None and not s.options['baseline_enabled']:
                self.plot_line(s.arrays['ppm'],s.arrays['baseline'][0],tr('Baseline preview','Podgląd bazy'),'#facc15',offset=offsets[s.id])
            if s and s.id in offsets and s.options['baseline_enabled'] and self.show_before_baseline.isChecked():
                self.before_baseline_items=self.plot_line(s.arrays['ppm'],s.arrays['phased'][0].real,tr('Before baseline correction','Przed korekcją bazy'),'#8292a8',offset=offsets[s.id],dashed=True)
        if s:
            fid=s.arrays['fid'][0];t=np.arange(len(fid))/s.metadata['x_sweep_Hz'];self.fid_plot.plot(t,fid.real,pen='#67e8f9',name='Real');self.fid_plot.plot(t,fid.imag,pen='#fba66b',name='Imaginary')
            if self.show_baseline_regions.isChecked():
                for low,high in s.options['baseline_regions']:
                    item=pg.LinearRegionItem((low,high),movable=False,brush=pg.mkBrush(*BASELINE_COLOR,26),pen=pg.mkPen(BASELINE_COLOR,width=1.2,style=C.Qt.PenStyle.DashLine))
                    item.setZValue(-5);item.setAcceptedMouseButtons(C.Qt.MouseButton.NoButton)
                    for line in item.lines:line.setAcceptedMouseButtons(C.Qt.MouseButton.NoButton)
                    self.plot.addItem(item,ignoreBounds=True);self.baseline_region_items.append(item)
                    self._view_regions.append(dict(low=low,high=high,color=G.QColor(*BASELINE_COLOR).name(),kind='baseline',visible=True,label=''))
        for r in self.project.rois:
            if not r.enabled:continue
            color=ROI_COLOR if r.kind=='analysis' else EXCLUSION_COLOR
            item=pg.LinearRegionItem((r.low,r.high),movable=self.box.mode=='modify',brush=pg.mkBrush(*color,18 if r.kind=='analysis' else 25),pen=pg.mkPen(color,width=1),hoverPen=pg.mkPen(color,width=2))
            item.setZValue(-10)
            if not item.movable:
                item.setAcceptedMouseButtons(C.Qt.MouseButton.NoButton)
                for line in item.lines:line.setAcceptedMouseButtons(C.Qt.MouseButton.NoButton)
            else:item.sigRegionChangeFinished.connect(lambda _,rid=r.id,it=item:self.roi_moved(rid,it))
            self.plot.addItem(item,ignoreBounds=True);self.box.split_regions[r.id]=item
            item.setVisible(self.show_roi_regions.isChecked())
            if self.show_roi_labels.isChecked():
                label_line=pg.InfiniteLine(pos=r.low,angle=90,movable=False,pen=pg.mkPen(None))
                label_line.setAcceptedMouseButtons(C.Qt.MouseButton.NoButton)
                label=pg.InfLineLabel(label_line,text=r.name,position=.95,rotateAxis=(1,0),color='#9aaec6')
                label.setAcceptedMouseButtons(C.Qt.MouseButton.NoButton);self.plot.addItem(label_line,ignoreBounds=True);self.roi_label_items.append(label_line)
                item.lines[0].sigPositionChanged.connect(lambda line,dest=label_line:dest.setPos(line.value()))
            self._view_regions.append(dict(low=r.low,high=r.high,color=G.QColor(*color).name(),kind=r.kind,
                visible=self.show_roi_regions.isChecked(),label=r.name if self.show_roi_labels.isChecked() else ''))
        if self.box.mode=='reference' and s is not None:
            self.reference_cursor=pg.InfiniteLine(angle=90,movable=False,
                pen=pg.mkPen('#67e8f9',width=1.5,style=C.Qt.PenStyle.DashLine),
                label='{value:.6f} ppm',labelOpts={'position':.9,'color':'#e5f7ff','fill':(12,20,32,235)})
            self.reference_cursor.setZValue(1e7);self.reference_cursor.setAcceptedMouseButtons(C.Qt.MouseButton.NoButton);self.reference_cursor.setAcceptHoverEvents(False)
            self.reference_cursor.label.setAcceptedMouseButtons(C.Qt.MouseButton.NoButton);self.reference_cursor.label.setAcceptHoverEvents(False)
            self.plot.addItem(self.reference_cursor,ignoreBounds=True);self.reference_cursor.hide()
    def hide_reference_cursor(self):
        if self.reference_cursor is not None:self.reference_cursor.hide()
    def cursor_moved(self,pos):
        if self.box.sceneBoundingRect().contains(pos):
            p=self.box.mapSceneToView(pos);self.cursor.setText(f'δ {p.x():.6f} ppm · {p.y():.9g} a.u. · '+tr('Wheel: display gain only','Rolka: tylko skala wyświetlania'))
            if self.box.mode=='reference' and self.reference_cursor is not None:
                self.reference_cursor.setPos(p.x());self.reference_cursor.show();self.reference_cursor.label.valueChanged()
        else:self.hide_reference_cursor()

    def draw_diagnostics(self):
        if not self.require_result():return
        self.draw_matrix();kind=self.diag_kind.currentData();mode=self.mode.currentText();region=self.analysis_region();result=self.result;o=FigureOptions(width_mm=200,height_mm=110,dpi=150)
        data=self.active_data()
        if data is None:return
        ids=[k for k in data['values'] if ':' not in k] if kind in ('pca','clustering') else None
        metric=self.metric_combo.currentText();width=self.window_width.value()
        self.run_job(tr('Rendering diagnostics','Rysowanie diagnostyki'),lambda:figure_bytes(render(result,mode,region,kind,o,entities=ids,metric=metric,window_ppm=width),o),lambda blob:self.set_image(self.diag_image,blob))
    def set_image(self,label,blob):
        pix=G.QPixmap();pix.loadFromData(blob);label.setPixmap(pix.scaledToWidth(min(1100,max(600,self.center.width()-30)),C.Qt.TransformationMode.SmoothTransformation))
    def current_view_snapshot(self):
        if self._plot_error:raise ValueError(self._plot_error)
        if not self._view_lines:raise ValueError(tr('No visible spectral curves. Select spectra in the left panel.','Brak widocznych krzywych. Włącz widma w lewym panelu.'))
        limits=self.box.viewRange()
        return deepcopy(dict(lines=self._view_lines,bands=self._view_bands,regions=self._view_regions,residual=self._view_residual,
            x_limits=list(limits[0]),y_limits=list(limits[1]),residual_limits=list(self.residual_plot.viewRange()[1])))
    def save_current_view(self):
        self.center.setCurrentIndex(0)
        try:
            scene=self.current_view_snapshot()
            saved=self.settings.value('display/current_export_options','')
            options=FigureOptions(**json.loads(saved)) if saved else FigureOptions(height_mm=125 if scene['residual'] else 95)
            dialog=ViewExportDialog(options,self)
            if dialog.exec()!=W.QDialog.DialogCode.Accepted:return
            options=dialog.figure_options();options.validate()
            path,selected=W.QFileDialog.getSaveFileName(self,tr('Save current spectrum view','Zapisz bieżący widok widm'),str(self.output_dir()/'current_view.png'),
                'PNG (*.png);;TIFF (*.tiff);;SVG (*.svg);;PDF (*.pdf)')
            if not path:return
            if not Path(path).suffix:path+={ 'TIFF (*.tiff)':'.tiff','SVG (*.svg)':'.svg','PDF (*.pdf)':'.pdf' }.get(selected,'.png')
            self.settings.setValue('display/current_export_options',json.dumps(asdict(options)));self.settings.sync()
            self.run_job(tr('Saving current spectrum view','Zapisywanie bieżącego widoku widm'),lambda:export_current_view(path,scene,options),
                         lambda p:self.log.appendPlainText(str(p)),guard=False)
        except Exception as exc:self.error(exc)
    def update_export_controls(self):
        if not hasattr(self,'fig_kind') or 'stack_offset' not in self.fig_controls:return
        current=self.is_current_view()
        for i in range(self.fig_kind.count()):
            item=self.fig_kind.model().item(i);key=self.fig_kind.itemData(i)
            item.setEnabled(not current or key in ('current_view','stacked'))
            item.setToolTip(tr('Choose a named ROI for this analytical figure.','Dla tego wykresu analitycznego wybierz nazwany ROI.') if current and key not in ('current_view','stacked') else '')
        if current and self.fig_kind.currentData() not in ('current_view','stacked'):self.fig_kind.setCurrentIndex(self.fig_kind.findData('current_view'))
        self.fig_controls['stack_offset'].setEnabled(self.fig_kind.currentData()=='stacked')
        if hasattr(self,'fig_stack_preserve_y'):self.fig_stack_preserve_y.setEnabled(current and self.fig_kind.currentData()=='stacked')
    def publication_view_scene(self,options):
        scene=self.current_view_snapshot()
        if self.fig_kind.currentData()!='stacked':return scene
        processed=self.view.currentData() in ('processed','processed_stacked') or self.result is None
        data=None if processed else self.plot_data();curves=[];selected=self.selected_spectrum()
        for source in self.project.spectra:
            if not source.visible or data is not None and source.id not in data['values']:continue
            if self.box.mode in ('baseline','reference') and source is not selected:continue
            curve=dict(x=source.arrays['ppm'] if processed else self.result.grid,
                y=source.arrays['processed'] if processed else data['values'][source.id],
                label=source.name,color=G.QColor(source.color).name(),alpha=self.display_alpha.value())
            if data is not None:curve.update(mask=data['mask'],segments=data['segments'])
            if processed and source is selected:
                overlays=[]
                if source.options['baseline_enabled'] and self.show_before_baseline.isChecked():
                    overlays.append(dict(x=source.arrays['ppm'],y=source.arrays['phased'][0].real,
                        label=tr('Before baseline correction','Przed korekcją bazy'),color='#8292a8',alpha=self.display_alpha.value(),dashed=True))
                if not source.options['baseline_enabled'] and source.diagnostics.get('baseline') is not None:
                    overlays.append(dict(x=source.arrays['ppm'],y=source.arrays['baseline'][0],
                        label=tr('Baseline preview','Podgląd bazy'),color='#facc15',alpha=self.display_alpha.value()))
                curve['overlays']=overlays
            curves.append(curve)
        return stack_view_scene(curves,scene,options.stack_offset,options.stack_preserve_y)
    def figure_options(self):
        values={k:c.value() for k,c in self.fig_controls.items()};values.update(self.advanced_fig)
        values.update(dpi=int(self.dpi.currentText()),font_family=self.fig_font.currentFont().family(),legend=self.fig_legend.isChecked(),grid=self.fig_grid.isChecked(),transparent=self.fig_transparent.isChecked(),intensity_axis=self.fig_y.isChecked(),panel_label=self.fig_panel.text(),stack_preserve_y=self.fig_stack_preserve_y.isChecked())
        return FigureOptions(**values)
    def apply_figure_options(self,o):
        for k,c in self.fig_controls.items():c.setValue(getattr(o,k))
        self.dpi.setCurrentText(str(o.dpi));self.fig_font.setCurrentFont(G.QFont(o.font_family));self.fig_legend.setChecked(o.legend);self.fig_grid.setChecked(o.grid);self.fig_transparent.setChecked(o.transparent);self.fig_y.setChecked(o.intensity_axis);self.fig_panel.setText(o.panel_label)
        self.fig_stack_preserve_y.setChecked(o.stack_preserve_y)
        self.advanced_fig={k:v for k,v in asdict(o).items() if k not in self.fig_controls and k not in ('dpi','font_family','legend','grid','transparent','intensity_axis','panel_label','stack_preserve_y')}
    def advanced_figure(self):
        keys=('tick_decimals','x_limits','y_limits','legend_location','roi_shading','roi_labels','envelope','colors','rasterize_dense')
        text,ok=W.QInputDialog.getMultiLineText(self,tr('Figure settings','Ustawienia wykresu'),'JSON',json.dumps({k:getattr(self.figure_options(),k) for k in keys},indent=2))
        if ok:
            try:data=json.loads(text);o=self.figure_options();values=asdict(o);values.update(data);FigureOptions(**values).validate();self.advanced_fig.update(data)
            except Exception as exc:self.error(exc)
    def save_figure_preset(self):
        name,ok=W.QInputDialog.getText(self,tr('Preset name','Nazwa presetu'),'Name')
        if ok and name:self.checkpoint();self.project.figure_presets[name]=asdict(self.figure_options());self.dirty=True;self.update_title()
    def load_figure_preset(self):
        if not self.project.figure_presets:return
        name,ok=W.QInputDialog.getItem(self,tr('Figure preset','Preset wykresu'),'Preset',list(self.project.figure_presets),0,False)
        if ok:self.apply_figure_options(FigureOptions(**self.project.figure_presets[name]))
    def preview_figure(self):
        if self.is_current_view() or self.fig_kind.currentData()=='current_view':
            try:o=self.figure_options();o.transparent=False;scene=self.publication_view_scene(o)
            except Exception as exc:self.error(exc);return
            self.run_job(tr('Rendering current view','Rysowanie aktualnego widoku'),lambda:figure_bytes(render_current_view(scene,o),o),
                         lambda blob:(self.set_image(self.preview,blob),self.center.setCurrentIndex(4)));return
        if not self.require_result():return
        o=self.figure_options();result=self.result;mode=self.mode.currentText();region=self.region.currentText();kind=self.fig_kind.currentData()
        self.run_job(tr('Rendering publication preview','Rysowanie podglądu publikacyjnego'),lambda:figure_bytes(render(result,mode,region,kind,o),o),lambda blob:(self.set_image(self.preview,blob),self.center.setCurrentIndex(4)))
    def export_figure(self):
        if self.is_current_view() or self.fig_kind.currentData()=='current_view':
            try:o=self.figure_options();o.transparent=False;scene=self.publication_view_scene(o)
            except Exception as exc:self.error(exc);return
            path,selected=W.QFileDialog.getSaveFileName(self,tr('Export current range','Eksport aktualnego zakresu'),str(self.output_dir()/'current_range.png'),
                'PNG (*.png);;TIFF (*.tiff);;SVG (*.svg);;PDF (*.pdf)')
            if not path:return
            if not Path(path).suffix:path+={'TIFF (*.tiff)':'.tiff','SVG (*.svg)':'.svg','PDF (*.pdf)':'.pdf'}.get(selected,'.png')
            self.run_job(tr('Exporting current range','Eksport aktualnego zakresu'),lambda:export_current_view(path,scene,o),lambda p:self.log.appendPlainText(str(p)),guard=False);return
        if not self.require_result():return
        path,_=W.QFileDialog.getSaveFileName(self,tr('Export figure','Eksport wykresu'),str(self.output_dir()/'figure.png'),'PNG (*.png);;TIFF (*.tiff);;SVG (*.svg);;PDF (*.pdf)')
        if path:
            result=self.result;mode=self.mode.currentText();region=self.region.currentText();kind=self.fig_kind.currentData();o=self.figure_options()
            self.run_job(tr('Exporting figure','Eksport wykresu'),lambda:export_figure(path,result,mode,region,kind,o),lambda p:self.log.appendPlainText(str(p)))
    def batch_figures(self):
        if self.is_current_view() or self.fig_kind.currentData()=='current_view':self.export_figure();return
        if not self.require_result():return
        path=W.QFileDialog.getExistingDirectory(self,tr('Batch figure destination','Folder eksportu seryjnego'),str(self.output_dir()))
        if path:
            result=self.result;o=self.figure_options();kind=self.fig_kind.currentData()
            self.run_job(tr('Batch figure export','Seryjny eksport wykresów'),lambda:batch_export(path,result,o,kinds=(kind,)),lambda paths:self.log.appendPlainText(f'{len(paths)} figures → {path}'))
    def output_dir(self):
        path=Path(__file__).resolve().parents[1]/'reports';path.mkdir(exist_ok=True);return path
    def export_report(self,kind):
        if not self.require_result():return
        path,_=W.QFileDialog.getSaveFileName(self,tr('Export report','Eksport raportu'),str(self.output_dir()/('NSL_report.'+kind)),kind.upper()+' (*.'+kind+')')
        if path:
            p=snapshot(self.project);result=self.result;fn=getattr(reports,'export_'+kind)
            self.run_job(tr('Exporting report','Eksport raportu'),lambda:fn(path,p,result),lambda _:self.log.appendPlainText(path))
    def export_spectral_data(self):
        if not self.require_result():return
        path,_=W.QFileDialog.getSaveFileName(self,tr('Export spectral data','Eksport danych widmowych'),str(self.output_dir()/'spectra.csv'),'CSV (*.csv)')
        if path:
            p=snapshot(self.project);r=self.result;m=self.mode.currentText();roi=self.analysis_region();self.run_job(tr('Exporting spectra','Eksport widm'),lambda:reports.export_spectra_csv(path,p,r,m,roi),lambda _:self.log.appendPlainText(path))
    def export_configuration(self):
        path,_=W.QFileDialog.getSaveFileName(self,tr('Analysis configuration','Konfiguracja analizy'),'analysis.json','JSON (*.json)')
        if path:save_configuration(self.project,path)

    def add_group(self):
        name,ok=W.QInputDialog.getText(self,tr('Group','Grupa'),tr('Name','Nazwa'))
        if ok and name:self.checkpoint();self.project.groups.append(Group(name=name));self.invalidate();self.refresh()
    def edit_project(self):
        dialog=FieldsDialog(tr('Project','Projekt'),[('title',tr('Title','Tytuł'),self.project.title,None),('objective',tr('Objective','Cel'),self.project.objective,None)],self)
        if dialog.exec():
            try:data=dialog.values();self.checkpoint();self.project.title=data['title'];self.project.objective=data['objective'];self.invalidate();self.update_title()
            except Exception as exc:self.error(exc)
    def edit_assignment(self):
        item=self.tree.currentItem()
        if not item:return
        kind,sid=item.data(0,C.Qt.ItemDataRole.UserRole)
        if kind=='group':
            g=next(g for g in self.project.groups if g.id==sid)
            fields=[(k,label,getattr(g,k),None) for k,label in [('name',tr('Name','Nazwa')),('condition',tr('Experimental conditions','Warunki eksperymentu')),('concentration',tr('Concentration','Stężenie')),('product',tr('Product','Produkt')),('batch',tr('Batch','Seria')),('color',tr('Colour (hex)','Kolor (hex)'))]]
            fields.append(('parent_id',tr('Parent group','Grupa nadrzędna'),g.parent_id,[(tr('Top level','Poziom główny'),'')]+[(x.name,x.id) for x in self.project.groups if x.id!=sid]))
        else:
            s=next(s for s in self.project.spectra if s.id==sid)
            fields=[('name',tr('Name','Nazwa'),s.name,None),('group_id',tr('Group','Grupa'),s.group_id,[(g.name,g.id) for g in self.project.groups]),('preparation',tr('Preparation ID','Identyfikator przygotowania'),s.preparation,None),('preparation_confirmed',tr('Independent preparation confirmed','Potwierdzone niezależne przygotowanie'),s.preparation_confirmed,None),('color',tr('Colour (hex)','Kolor (hex)'),s.color,None),('include',tr('Include in analysis','Uwzględnij w analizie'),s.include,None),('exclusion_reason',tr('Exclusion reason','Powód wykluczenia'),s.exclusion_reason,None)]
        dialog=FieldsDialog(tr('Edit assignment','Edytuj przypisanie'),fields,self)
        if not dialog.exec():return
        try:
            data=dialog.values()
            if not G.QColor(data['color']).isValid():raise ValueError('Invalid colour.')
            if kind=='group':
                new=Group(id=sid,**data)
                if new.parent_id and new.parent_id not in {g.id for g in self.project.groups if g.id!=sid}:raise ValueError('Invalid parent group.')
                parent=new.parent_id;seen={sid}
                while parent:
                    if parent in seen:raise ValueError('Cyclic group hierarchy.')
                    seen.add(parent);parent=next(g.parent_id for g in self.project.groups if g.id==parent)
                self.checkpoint();self.project.groups[self.project.groups.index(g)]=new
            else:
                if data['group_id'] not in {g.id for g in self.project.groups}:raise ValueError('Unknown group_id.')
                if not data['include'] and not data['exclusion_reason'].strip():raise ValueError('Enter an exclusion reason.')
                self.checkpoint()
                for k,v in data.items():setattr(s,k,v)
            self.invalidate();self.refresh()
        except Exception as exc:self.error(exc)
    def reassign(self,sid,gid):
        self.checkpoint();next(s for s in self.project.spectra if s.id==sid).group_id=gid;self.invalidate();C.QTimer.singleShot(0,self.refresh)
    def remove_items(self):
        items=[i.data(0,C.Qt.ItemDataRole.UserRole) for i in self.tree.selectedItems()]
        if not items:return
        if W.QMessageBox.question(self,tr('Remove from project','Usuń z projektu'),tr('Remove selected items and their acquisitions from this project? Original files are preserved.','Usunąć wybrane elementy i ich pomiary z projektu? Pliki źródłowe zostaną zachowane.'))!=W.QMessageBox.StandardButton.Yes:return
        gids={sid for kind,sid in items if kind=='group'}
        while True:
            expanded=gids|{g.id for g in self.project.groups if g.parent_id in gids}
            if expanded==gids:break
            gids=expanded
        sids={sid for kind,sid in items if kind=='spectrum'};self.checkpoint();self.project.spectra=[s for s in self.project.spectra if s.id not in sids and s.group_id not in gids];self.project.groups=[g for g in self.project.groups if g.id not in gids]
        if self.project.settings['reference_id'] in gids|sids:self.project.settings['reference_id']=''
        if self.project.settings['grid_reference_id'] in sids or self.project.settings['grid_reference_id'] not in {s.id for s in self.project.spectra}:self.project.settings['grid_reference_id']=''
        self.selected_id='';self.invalidate();self.refresh()
    def move_group(self,direction):
        item=self.tree.currentItem()
        if item is None:return
        kind,sid=item.data(0,C.Qt.ItemDataRole.UserRole)
        if kind!='group':return
        i=next(i for i,g in enumerate(self.project.groups) if g.id==sid);j=i+direction
        if 0<=j<len(self.project.groups):self.checkpoint();self.project.groups[i],self.project.groups[j]=self.project.groups[j],self.project.groups[i];self.invalidate();self.refresh()
    def import_files(self):
        paths,_=W.QFileDialog.getOpenFileNames(self,tr('Import JDF','Import JDF'),self.settings.value('last_import',''),'JEOL 1D (*.jdf)')
        if paths:self.import_paths(paths)
    def import_folder(self):
        path=W.QFileDialog.getExistingDirectory(self,tr('WATERGATE folder','Folder WATERGATE'),self.settings.value('last_import',''))
        if path:
            self.settings.setValue('last_import',path);paths=sorted(Path(path).rglob('*_wgh_perfect_echo-1-1.jdf'))
            if not paths:paths=sorted(Path(path).rglob('*.jdf'))
            self.import_paths(paths)
    def import_paths(self,paths):
        if not paths:return
        independent=W.QMessageBox.question(self,tr('Preparation hierarchy','Hierarchia przygotowań'),tr('Does each file represent an independent preparation? Choose No for technical acquisitions; you can edit assignments after import.','Czy każdy plik oznacza niezależne przygotowanie? Wybierz Nie dla powtórzeń technicznych; przypisania można edytować po imporcie.'))==W.QMessageBox.StandardButton.Yes
        p=snapshot(self.project)
        def load():
            import re
            for path in paths:
                match=re.match(r'(RD-\d+)',Path(path).name);name=match[1] if match else Path(path).parent.name
                g=next((g for g in p.groups if g.name==name),None)
                if g is None:g=Group(name=name,color=['#67e8f9','#fba66b','#b8a1f3'][len(p.groups)%3]);p.groups.append(g)
                prep=Path(path).stem if independent else 'P01'
                s=import_spectrum(path,g.id,prep,independent);s.color=g.color;p.spectra.append(s)
            if not p.settings['reference_id']:p.settings['reference_id']=p.groups[0].id
            if not p.settings['grid_reference_id']:p.settings['grid_reference_id']=p.spectra[0].id
            return p
        def done(p):self.checkpoint();self.project=p;self.selected_id=p.spectra[0].id;self.invalidate();self.refresh()
        self.run_job(tr('Importing JEOL JDF','Import JEOL JDF'),load,done)
    def confirm_unsaved(self):
        if not self.dirty:return True
        return W.QMessageBox.question(self,tr('Unsaved project','Niezapisany projekt'),tr('Discard unsaved changes?','Porzucić niezapisane zmiany?'))==W.QMessageBox.StandardButton.Yes
    def new(self):
        if self.confirm_unsaved():self.project=Project();self.path=None;self.settings.remove('last_project');self.selected_id='';self.invalidate();self.dirty=False;self.undo_stack.clear();self.redo_stack.clear();self.refresh();self.update_title()
    def demo(self):
        if not self.confirm_unsaved():return
        from .demo import demo_project
        def done(p):self.checkpoint();self.project=p;self.path=None;self.selected_id='';self.invalidate();self.refresh();self.calculate()
        self.run_job(tr('Loading synthetic example','Wczytywanie przykładu syntetycznego'),demo_project,done)
    def open(self):
        if not self.confirm_unsaved():return
        directory=Path(__file__).resolve().parents[1]/'projects';directory.mkdir(exist_ok=True)
        path,_=W.QFileDialog.getOpenFileName(self,tr('Open project','Otwórz projekt'),str(directory),'NSL (*.nsl)')
        if path:self.open_path(path)
    def open_path(self,path):
        def done(p):self.project=p;self.path=Path(path);remember_project(self.settings,path);self.selected_id='';self.invalidate();self.dirty=False;self.undo_stack.clear();self.redo_stack.clear();self.refresh();self.update_title()
        self.run_job(tr('Opening project','Otwieranie projektu'),lambda:load_project(path),done)
    def save(self):
        if self.path is None:self.save_as();return
        p=snapshot(self.project);path=self.path;fingerprint=p.fingerprint()
        def done(_):
            if fingerprint==self.project.fingerprint():self.dirty=False;remember_project(self.settings,path);self.update_title()
        self.run_job(tr('Saving portable project','Zapisywanie projektu przenośnego'),lambda:save_project(p,path),done)
    def save_as(self):
        directory=Path(__file__).resolve().parents[1]/'projects';directory.mkdir(exist_ok=True)
        path,_=W.QFileDialog.getSaveFileName(self,tr('Save project','Zapisz projekt'),str(directory/'project.nsl'),'NSL (*.nsl)')
        if path:self.path=Path(path);self.save()
    def undo(self):
        if not self.undo_stack:return
        self.process_timer.stop();self.redo_stack.append(snapshot(self.project));self.project=self.undo_stack.pop();self.invalidate();self.refresh()
    def redo(self):
        if not self.redo_stack:return
        self.process_timer.stop();self.undo_stack.append(snapshot(self.project));self.project=self.redo_stack.pop();self.invalidate();self.refresh()
    def toggle_language(self):
        if self._jobs:return
        code='en' if language()=='pl' else 'pl';self.settings.setValue('language',code);set_language(code)
        self.replacement=Window(self.project);w=self.replacement;w.path=self.path;w.dirty=self.dirty;w.selected_id=self.selected_id;w.undo_stack=self.undo_stack;w.redo_stack=self.redo_stack;w.result=self.result;w.refresh();w.show_results();w.update_title();w.show()
        self.dirty=False;self.close()
    def error(self,exc):W.QMessageBox.warning(self,'NMR Similarity Lab',str(exc))
    def open_manual(self):
        root=Path(__file__).resolve().parents[1];path=root/'INSTRUKCJA_PL.html'
        if not path.is_file():path=root/'docs/USER_MANUAL_PL.md'
        G.QDesktopServices.openUrl(C.QUrl.fromLocalFile(str(path)))
    def closeEvent(self,event):
        if not self.confirm_unsaved():event.ignore();return
        self.generation+=1;self.process_timer.stop();self.pool.waitForDone();event.accept()

def main(argv=None):
    app=W.QApplication.instance() or W.QApplication(sys.argv)
    settings=application_settings();set_language(os.environ.get('NSL_LANGUAGE') or settings.value('language','pl'))
    pg.setConfigOptions(antialias=False,useOpenGL=False);app.setStyle('Fusion')
    w=Window();w.show();args=sys.argv[1:] if argv is None else argv
    if '--demo' in args:C.QTimer.singleShot(0,w.demo)
    elif args:
        path=next((x for x in args if x.lower().endswith('.nsl')),None)
        if path:C.QTimer.singleShot(0,lambda:w.open_path(path))
    else:
        path=startup_project(settings)
        if path:C.QTimer.singleShot(0,lambda:w.open_path(path))
    return app.exec()
