"""Real offscreen Qt interactions, not a claim about every native Windows gesture."""
import os,unittest,time,tempfile
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from pathlib import Path
from PySide6 import QtCore as C,QtGui as G,QtWidgets as W
from PySide6.QtTest import QTest
from nsl.gui import Window,CURRENT_VIEW
from copy import deepcopy
from nsl.demo import demo_project
from nsl.analysis import analyze
from nsl.phase_window import PhaseWindow
from nsl.storage import save_project
from nsl.batch import BASELINE_KEYS
from nsl.figures import FigureOptions,render_current_view
import numpy as np

class GuiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=W.QApplication.instance() or W.QApplication([])
        cls.messages=[];cls.original_warning=W.QMessageBox.warning
        W.QMessageBox.warning=lambda *args:cls.messages.append(str(args[-1]))
    @classmethod
    def tearDownClass(cls):W.QMessageBox.warning=cls.original_warning
    def setUp(self):
        self.settings_directory=tempfile.TemporaryDirectory();self.preferences=C.QSettings(str(Path(self.settings_directory.name)/'settings.ini'),C.QSettings.Format.IniFormat)
        self.settings_patch=patch('nsl.gui.application_settings',return_value=self.preferences);self.settings_patch.start()
        self.w=Window(demo_project());self.w.show();QTest.qWait(20)
    def tearDown(self):
        self.w.dirty=False;self.w.close();self.app.processEvents();self.preferences.sync();self.settings_patch.stop();self.settings_directory.cleanup()
    def wait_jobs(self):
        deadline=time.monotonic()+30
        while self.w._jobs and time.monotonic()<deadline:
            self.app.processEvents();time.sleep(.01)
        self.assertFalse(self.w._jobs)
        self.assertFalse(self.messages,self.messages)
    def plot_point(self,ppm):
        scene=self.w.box.mapViewToScene(C.QPointF(ppm,0))
        scene.setY(self.w.box.sceneBoundingRect().center().y())
        return self.w.plot.mapFromScene(scene)
    def drag_plot(self,a,b):
        viewport=self.w.plot.viewport();start=self.plot_point(a);end=self.plot_point(b)
        def send(kind,pos,button,buttons):
            event=G.QMouseEvent(kind,C.QPointF(pos),C.QPointF(viewport.mapToGlobal(pos)),button,buttons,C.Qt.KeyboardModifier.NoModifier)
            self.app.sendEvent(viewport,event);self.app.processEvents()
        send(C.QEvent.Type.MouseButtonPress,start,C.Qt.MouseButton.LeftButton,C.Qt.MouseButton.LeftButton)
        for i in range(1,9):
            pos=C.QPoint(round(start.x()+(end.x()-start.x())*i/8),start.y())
            send(C.QEvent.Type.MouseMove,pos,C.Qt.MouseButton.NoButton,C.Qt.MouseButton.LeftButton)
        send(C.QEvent.Type.MouseButtonRelease,end,C.Qt.MouseButton.LeftButton,C.Qt.MouseButton.NoButton)
    def tree_item(self,kind,id):
        return next(i for i in self.w.tree.findItems('*',C.Qt.MatchFlag.MatchWildcard|C.Qt.MatchFlag.MatchRecursive)
                    if tuple(i.data(0,C.Qt.ItemDataRole.UserRole))==(kind,id))
    def baseline_source(self,enabled=False):
        s=self.w.selected_spectrum();o={**s.options,'baseline_regions':[[-.4,-.1],[9.1,9.4]],'baseline_degree':2,'baseline_enabled':enabled}
        self.w.apply_processing(o);self.wait_jobs();return s
    def test_baseline_display_defaults_are_clean_after_correction(self):
        self.baseline_source(enabled=True)
        self.assertFalse(self.w.show_baseline_regions.isChecked());self.assertFalse(self.w.show_before_baseline.isChecked())
        self.assertEqual(self.w.baseline_region_items,[]);self.assertEqual(self.w.before_baseline_items,[])
        self.assertTrue(self.w.show_before_baseline.isEnabled())
    def test_processed_stacked_snapshot_matches_only_visible_full_resolution_curves(self):
        w=self.w;fingerprint=w.project.fingerprint();visible=[w.project.spectra[i] for i in (1,4)]
        for s in w.project.spectra:s.visible=s in visible
        w.refresh();w.view.setCurrentIndex(w.view.findData('processed_stacked'));self.assertGreater(w.display_offset.value(),0)
        w.display_offset.setValue(123.);w.display_alpha.setValue(.65)
        w.box.setRange(xRange=(1.31,2.77),yRange=(-20,5000),padding=0);self.app.processEvents()
        scene=w.current_view_snapshot();self.assertEqual(len(scene['lines']),2);self.assertIsNone(w.result)
        for i,(line,s) in enumerate(zip(scene['lines'],visible)):
            self.assertEqual(line['label'],s.name);self.assertEqual(line['color'],G.QColor(s.color).name())
            np.testing.assert_array_equal(line['x'],s.arrays['ppm']);np.testing.assert_array_equal(line['y'],s.arrays['processed']+i*123.)
        np.testing.assert_allclose(scene['x_limits'],[1.31,2.77]);np.testing.assert_allclose(scene['y_limits'],[-20,5000])
        fig=render_current_view(scene,FigureOptions(legend=True));ax=fig.axes[0]
        self.assertEqual([line.get_label() for line in ax.lines[:2]],[s.name for s in visible])
        np.testing.assert_allclose(ax.get_xlim(),[2.77,1.31]);np.testing.assert_allclose(ax.get_ylim(),[-20,5000])
        w.display_offset.setValue(500.)
        np.testing.assert_array_equal(scene['lines'][1]['y'],visible[1].arrays['processed']+123.)
        self.assertEqual(fingerprint,w.project.fingerprint())
    def test_roi_overlays_and_labels_are_independent_display_preferences(self):
        w=self.w;w.result=analyze(w.project);result=w.result;generation=w.generation;fingerprint=w.project.fingerprint()
        w.show_roi_regions.setChecked(False)
        self.assertTrue(w.roi_label_items);self.assertTrue(all(not item.isVisible() for item in w.box.split_regions.values()))
        scene=w.current_view_snapshot();self.assertTrue(all(not r['visible'] for r in scene['regions']));self.assertTrue(any(r['label'] for r in scene['regions']))
        w.show_roi_labels.setChecked(False);self.assertEqual(w.roi_label_items,[])
        self.assertFalse(any(r['label'] for r in w.current_view_snapshot()['regions']))
        w.show_roi_regions.setChecked(True);self.assertTrue(all(item.isVisible() for item in w.box.split_regions.values()))
        self.assertEqual(w.roi_label_items,[])
        other=Window(demo_project())
        try:self.assertTrue(other.show_roi_regions.isChecked());self.assertFalse(other.show_roi_labels.isChecked())
        finally:other.dirty=False;other.close()
        self.assertIs(w.result,result);self.assertEqual(w.generation,generation);self.assertEqual(w.project.fingerprint(),fingerprint)
    def test_processed_stack_after_analysis_uses_processing_arrays_and_before_baseline_offset(self):
        w=self.w;s=w.project.spectra[3];w.tree.setCurrentItem(self.tree_item('spectrum',s.id));self.baseline_source(enabled=True)
        w.result=analyze(w.project);w.mode.setCurrentText('D');w.view.setCurrentIndex(w.view.findData('processed_stacked'));w.display_offset.setValue(150.)
        w.show_before_baseline.setChecked(True);scene=w.current_view_snapshot()
        self.assertEqual(len(scene['lines']),7)
        for i,source in enumerate(w.project.spectra):np.testing.assert_array_equal(scene['lines'][i]['y'],source.arrays['processed']+150*i)
        before=scene['lines'][-1];self.assertTrue(before['dashed']);np.testing.assert_array_equal(before['y'],s.arrays['phased'][0].real+450)
        w.show_before_baseline.setChecked(False);self.assertEqual(len(w.current_view_snapshot()['lines']),6)
    def test_save_current_view_button_exports_selected_curves_without_analysis(self):
        w=self.w;source=w.project.spectra[2]
        for s in w.project.spectra:s.visible=s is source
        w.refresh();w.show_roi_regions.setChecked(False);w.show_roi_labels.setChecked(False)
        fingerprint=w.project.fingerprint();generation=w.generation
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'current'
            with patch('nsl.gui.ViewExportDialog.exec',return_value=W.QDialog.DialogCode.Accepted),patch('nsl.gui.ViewExportDialog.figure_options',return_value=FigureOptions()),patch.object(W.QFileDialog,'getSaveFileName',return_value=(str(path),'SVG (*.svg)')),patch('nsl.gui.analyze',side_effect=AssertionError('A-D is not needed for this export')):
                QTest.mouseClick(w.save_view_button,C.Qt.MouseButton.LeftButton);self.wait_jobs()
            markup=path.with_suffix('.svg').read_text(encoding='utf-8');self.assertIn(source.name,markup)
            for other in w.project.spectra:
                if other is not source:self.assertNotIn(other.name,markup)
        self.assertIsNone(w.result);self.assertEqual(w.generation,generation);self.assertEqual(w.project.fingerprint(),fingerprint)
    def test_current_view_keeps_analytical_envelopes_residuals_and_roi_segments(self):
        w=self.w;w.result=analyze(w.project);w.show_results();w.region.setCurrentText('Combined API');w.view.setCurrentIndex(w.view.findData('variability'))
        w.draw();self.app.processEvents();scene=w.current_view_snapshot()
        self.assertTrue(scene['bands']);self.assertTrue(scene['residual'])
        fig=render_current_view(scene);self.assertEqual(len(fig.axes),2);self.assertTrue(fig.axes[0].collections)
        self.assertEqual(len(fig.axes[1].lines),len(scene['residual']))
        self.assertGreater(len(scene['lines']),2)  # disjoint API ranges remain separate paths
    def test_current_view_does_not_export_hidden_spectra_as_a_fallback(self):
        for s in self.w.project.spectra:s.visible=False
        self.w.draw()
        with self.assertRaises(ValueError):self.w.current_view_snapshot()
    def test_zoom_range_shows_full_group_curves_between_rois_and_keeps_metrics(self):
        w=self.w;w.result=analyze(w.project);result=w.result;records=deepcopy(result.transformations);fingerprint=w.project.fingerprint()
        w.region.setCurrentText('Phenol');w.view.setCurrentIndex(w.view.findData('means'));self.app.processEvents()
        limited=w.current_view_snapshot();self.assertTrue(all(np.min(line['x'])>=6.82 for line in limited['lines']))
        w.box.setRange(xRange=(6.5,8.5),yRange=(-40,1800),padding=0)
        w.region.setCurrentIndex(w.region.findData(CURRENT_VIEW));self.app.processEvents();scene=w.current_view_snapshot()
        self.assertEqual(len(scene['lines']),2)
        self.assertTrue(all(np.any((line['x']>7.2)&(line['x']<7.4)) for line in scene['lines']))
        np.testing.assert_allclose(scene['x_limits'],[6.5,8.5]);np.testing.assert_allclose(scene['y_limits'],[-40,1800])
        self.assertEqual(w.analysis_region(),'Phenol');self.assertTrue(all(row['region']=='Phenol' for row in w.results_table.records))
        self.assertEqual(records,result.transformations);self.assertIs(w.result,result);self.assertEqual(w.project.fingerprint(),fingerprint);self.assertFalse(w._jobs)
    def test_analytical_export_button_routes_zoom_choice_to_current_view(self):
        w=self.w;w.result=analyze(w.project);w.view.setCurrentIndex(w.view.findData('means'))
        w.region.setCurrentIndex(w.region.findData(CURRENT_VIEW));w.box.setRange(xRange=(6.5,8.5),yRange=(-40,1800),padding=0)
        self.app.processEvents()
        from nsl.figures import export_current_view
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'full_zoom.svg'
            with patch('nsl.gui.ViewExportDialog.exec',return_value=W.QDialog.DialogCode.Accepted),patch('nsl.gui.ViewExportDialog.figure_options',return_value=FigureOptions()),patch.object(W.QFileDialog,'getSaveFileName',return_value=(str(path),'SVG (*.svg)')),patch('nsl.gui.export_figure',side_effect=AssertionError('ROI exporter must not handle zoom selection')),patch('nsl.gui.export_current_view',wraps=export_current_view) as export:
                w.export_figure();self.wait_jobs()
                scene=export.call_args.args[1]
                self.assertTrue(all(np.any((line['x']>7.2)&(line['x']<7.4)) for line in scene['lines']))
                np.testing.assert_allclose(scene['x_limits'],[6.5,8.5]);self.assertTrue(path.exists())
    def test_zoom_preview_works_without_analysis_and_without_roi_renderer(self):
        w=self.w;self.assertTrue(w.is_current_view());self.assertIsNone(w.result)
        with patch('nsl.gui.render',side_effect=AssertionError('ROI renderer must not handle the current view')):
            w.preview_figure();self.wait_jobs()
        self.assertFalse(w.preview.pixmap().isNull());self.assertEqual(w.center.currentIndex(),4)
    def test_zoom_stack_preview_and_file_use_panel_offset_visible_individuals_and_layout(self):
        from nsl.figures import export_current_view
        from PIL import Image
        w=self.w;w.result=analyze(w.project);result=w.result;w.view.setCurrentIndex(w.view.findData('means'))
        visible=[w.project.spectra[i] for i in (0,1,3)]
        for s in w.project.spectra:s.visible=s in visible
        w.draw();w.box.setRange(xRange=(6.5,8.5),yRange=(-40,1800),padding=0)
        w.fig_kind.setCurrentIndex(w.fig_kind.findData('stacked'));w.fig_controls['stack_offset'].setValue(1000)
        w.apply_figure_options(FigureOptions(width_mm=101.6,height_mm=76.2,dpi=150,stack_offset=1000))
        fingerprint=w.project.fingerprint();generation=w.generation
        with patch('nsl.gui.render_current_view',wraps=render_current_view) as render:
            w.preview_figure();self.wait_jobs();preview_scene=render.call_args.args[0]
        self.assertEqual(len(preview_scene['lines']),3);np.testing.assert_allclose(preview_scene['x_limits'],[6.5,8.5])
        for i,(line,source) in enumerate(zip(preview_scene['lines'],visible)):
            self.assertEqual(line['label'],source.name)
            np.testing.assert_allclose(line['y'],w.plot_data()['values'][source.id][np.searchsorted(result.grid,line['x'])]+1000*i)
        self.assertGreater(preview_scene['y_limits'][1],2000)
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'stack.png'
            with patch('nsl.gui.ViewExportDialog.exec',side_effect=AssertionError('Use Export panel options')),patch.object(W.QFileDialog,'getSaveFileName',return_value=(str(path),'PNG (*.png)')),patch('nsl.gui.export_current_view',wraps=export_current_view) as export:
                w.export_figure();self.wait_jobs();saved=export.call_args.args[1]
            self.assertEqual(saved['x_limits'],preview_scene['x_limits']);self.assertEqual(saved['y_limits'],preview_scene['y_limits'])
            for a,b in zip(saved['lines'],preview_scene['lines']):np.testing.assert_array_equal(a['y'],b['y'])
            with Image.open(path) as image:self.assertEqual(image.size,(600,450))
        self.assertIs(w.result,result);self.assertEqual(w.project.fingerprint(),fingerprint);self.assertEqual(w.generation,generation)
    def test_zoom_export_stack_does_not_double_live_offset_and_keeps_processed_arrays(self):
        w=self.w;self.baseline_source(enabled=True);w.result=analyze(w.project);w.mode.setCurrentText('D')
        w.view.setCurrentIndex(w.view.findData('processed_stacked'));w.display_offset.setValue(200)
        w.show_before_baseline.setChecked(True);w.fig_kind.setCurrentIndex(w.fig_kind.findData('stacked'))
        scene=w.publication_view_scene(FigureOptions(stack_offset=1000))
        lines=[line for line in scene['lines'] if not line['dashed']]
        for i,(line,source) in enumerate(zip(lines,w.project.spectra)):
            np.testing.assert_array_equal(line['y'],source.arrays['processed']+1000*i)
        self.assertTrue(any(line['dashed'] for line in scene['lines']))
        # The plot-toolbar export remains a literal copy of the live 200-unit stack.
        live=w.current_view_snapshot();np.testing.assert_array_equal(live['lines'][1]['y'],w.project.spectra[1].arrays['processed']+200)
    def test_named_roi_stack_still_uses_analytical_renderer(self):
        from nsl.figures import render
        w=self.w;w.result=analyze(w.project);w.region.setCurrentText('Phenol');w.fig_kind.setCurrentIndex(w.fig_kind.findData('stacked'))
        with patch('nsl.gui.render_current_view',side_effect=AssertionError('ROI stack uses its own renderer')),patch('nsl.gui.render',wraps=render) as renderer:
            w.preview_figure();self.wait_jobs()
        self.assertEqual(renderer.call_args.args[2:4],('Phenol','stacked'))
    def test_processed_zoom_stack_preserves_y_gain_in_preview_and_file_without_analysis(self):
        from nsl.figures import export_current_view
        w=self.w;w.view.setCurrentIndex(w.view.findData('processed'))
        for source in w.project.spectra:
            x=source.arrays['ppm'];source.arrays['processed']=20*np.exp(-((x-2.5)/.02)**2)+6000*np.exp(-((x-3.5)/.005)**2)
        w.draw();w.box.setRange(xRange=(1.2,4.2),yRange=(-2,40),padding=0)
        before=[s.arrays['processed'].copy() for s in w.project.spectra];viewport=deepcopy(w.box.viewRange())
        w.fig_kind.setCurrentIndex(w.fig_kind.findData('stacked'));w.fig_controls['stack_offset'].setValue(10)
        self.assertTrue(w.fig_stack_preserve_y.isChecked());self.assertIsNone(w.result)
        with patch('nsl.gui.render_current_view',wraps=render_current_view) as render:
            w.preview_figure();self.wait_jobs();scene=render.call_args.args[0]
        self.assertEqual(len(scene['lines']),6);np.testing.assert_allclose(scene['y_limits'],[-2,90])
        for i,line in enumerate(scene['lines']):
            np.testing.assert_array_equal(line['y'],before[i]+10*i);self.assertEqual(line['clip_y'],[-2+10*i,40+10*i])
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'stack.svg'
            with patch.object(W.QFileDialog,'getSaveFileName',return_value=(str(path),'SVG (*.svg)')),patch('nsl.gui.export_current_view',wraps=export_current_view) as export:
                w.export_figure();self.wait_jobs()
            saved=export.call_args.args[1];self.assertEqual(saved['y_limits'],scene['y_limits'])
            self.assertEqual(saved['lines'][3]['clip_y'],scene['lines'][3]['clip_y']);self.assertIn('clipPath',path.read_text())
        np.testing.assert_allclose(w.box.viewRange(),viewport);self.assertIsNone(w.result)
        for source,original in zip(w.project.spectra,before):np.testing.assert_array_equal(source.arrays['processed'],original)
        w.fig_stack_preserve_y.setChecked(False)
        full=w.publication_view_scene(w.figure_options());self.assertGreater(full['y_limits'][1],6000)
        w.apply_figure_options(FigureOptions(stack_preserve_y=True));self.assertTrue(w.fig_stack_preserve_y.isChecked())
    def test_local_alignment_zoom_is_explicitly_unavailable_instead_of_roi_fallback(self):
        w=self.w;w.project.settings['alignment']='local';w.result=analyze(w.project);w.mode.setCurrentText('C');w.view.setCurrentIndex(w.view.findData('means'))
        w.region.setCurrentText('Combined API');w.draw();self.assertTrue(w._view_lines)
        w.region.setCurrentIndex(w.region.findData(CURRENT_VIEW));self.assertFalse(w._view_lines)
        with self.assertRaises(ValueError):w.current_view_snapshot()
        w.mode.setCurrentText('A');self.assertTrue(w.current_view_snapshot()['lines'])
    def test_baseline_display_switches_are_independent_and_preserve_analysis(self):
        self.baseline_source(enabled=True);self.w.result=analyze(self.w.project);self.w.show_results()
        result=self.w.result;fingerprint=self.w.project.fingerprint();generation=self.w.generation
        QTest.mouseClick(self.w.show_baseline_regions,C.Qt.MouseButton.LeftButton)
        self.assertEqual(len(self.w.baseline_region_items),2);self.assertEqual(self.w.before_baseline_items,[])
        mask=self.w.baseline_region_items[0];roi=next(iter(self.w.box.split_regions.values()))
        self.assertNotEqual(mask.lines[0].pen.color(),roi.lines[0].pen.color());self.assertNotEqual(mask.brush.color().rgb(),roi.brush.color().rgb())
        self.assertEqual(mask.lines[0].pen.style(),C.Qt.PenStyle.DashLine);self.assertEqual(roi.lines[0].pen.style(),C.Qt.PenStyle.SolidLine)
        QTest.mouseClick(self.w.show_before_baseline,C.Qt.MouseButton.LeftButton)
        self.assertEqual(len(self.w.before_baseline_items),1)
        _,before=self.w.before_baseline_items[0].getOriginalDataset()
        self.assertTrue((before==self.w.selected_spectrum().arrays['phased'][0].real).all())
        QTest.mouseClick(self.w.show_baseline_regions,C.Qt.MouseButton.LeftButton)
        self.assertEqual(self.w.baseline_region_items,[]);self.assertEqual(len(self.w.before_baseline_items),1)
        other=Window(demo_project())
        try:self.assertFalse(other.show_baseline_regions.isChecked());self.assertTrue(other.show_before_baseline.isChecked())
        finally:other.dirty=False;other.close()
        QTest.mouseClick(self.w.show_before_baseline,C.Qt.MouseButton.LeftButton)
        self.assertEqual(self.w.before_baseline_items,[]);self.assertIs(self.w.result,result)
        self.assertEqual(self.w.project.fingerprint(),fingerprint);self.assertEqual(self.w.generation,generation);self.assertFalse(self.w._jobs)
    def test_baseline_selection_reveals_masks_but_manual_hide_still_works(self):
        self.baseline_source();QTest.mouseClick(self.w.baseline_select,C.Qt.MouseButton.LeftButton)
        self.assertTrue(self.w.show_baseline_regions.isChecked());self.assertEqual(len(self.w.baseline_region_items),2)
        QTest.mouseClick(self.w.show_baseline_regions,C.Qt.MouseButton.LeftButton);self.w.draw()
        self.assertEqual(self.w.box.mode,'baseline');self.assertFalse(self.w.show_baseline_regions.isChecked());self.assertEqual(self.w.baseline_region_items,[])
    def test_baseline_apply_all_preserves_individual_processing_and_fits_each_spectrum(self):
        source=self.baseline_source(enabled=True)
        # Importing/preparing spectra with individual phases and references must
        # not make a baseline-only operation overwrite those settings.
        target=self.w.project.spectra[-1]
        from nsl.processing import process_fids
        from nsl.jeol import RawData
        o={**target.options,'phase0_deg':7.,'phase1_deg':12.,'ppm_shift':.01,'lb_Hz':.8}
        target.set_dataset(process_fids(RawData(target.arrays['fid'],target.metadata),o));self.w.refresh()
        before={s.id:{k:v for k,v in s.options.items() if k not in BASELINE_KEYS} for s in self.w.project.spectra}
        self.w.tree.setCurrentItem(self.tree_item('spectrum',target.id));self.assertEqual(self.w.baseline_source_id,source.id)
        QTest.mouseClick(self.w.baseline_apply_all,C.Qt.MouseButton.LeftButton);self.wait_jobs()
        for s in self.w.project.spectra:
            self.assertEqual(s.options['baseline_regions'],source.options['baseline_regions']);self.assertTrue(s.options['baseline_enabled'])
            self.assertEqual(before[s.id],{k:v for k,v in s.options.items() if k not in BASELINE_KEYS})
            expected=process_fids(RawData(s.arrays['fid'],s.metadata),s.options)
            self.assertTrue((s.arrays['baseline']==expected.baseline).all())
        self.assertGreater(abs(source.arrays['baseline']-target.arrays['baseline']).max(),1e-8)
        self.w.undo();self.assertEqual(self.w.project.spectra[-1].options['baseline_regions'],[])
    def test_selected_copy_uses_pinned_masks_after_current_spectrum_changes(self):
        source=self.baseline_source();targets=self.w.project.spectra[1:3];self.w.tree.clearSelection()
        for s in targets:self.tree_item('spectrum',s.id).setSelected(True)
        self.w.tree.setCurrentItem(self.tree_item('spectrum',targets[-1].id),0,C.QItemSelectionModel.SelectionFlag.NoUpdate)
        self.assertEqual(self.w.selected_spectrum().options['baseline_regions'],[]);self.assertEqual(self.w.baseline_source_id,source.id)
        QTest.mouseClick(self.w.batch_selected,C.Qt.MouseButton.LeftButton);self.wait_jobs()
        for s in targets:self.assertEqual(s.options['baseline_regions'],source.options['baseline_regions'])
        self.assertEqual(self.w.project.spectra[3].options['baseline_regions'],[])
        self.assertEqual({s.id for s in self.w.selected_spectra()},{s.id for s in targets})
    def test_group_copy_uses_highlighted_group_instead_of_old_source_group(self):
        source=self.baseline_source();group=self.w.project.groups[1]
        self.w.tree.setCurrentItem(self.tree_item('group',group.id))
        QTest.mouseClick(self.w.batch_group,C.Qt.MouseButton.LeftButton);self.wait_jobs()
        for s in self.w.project.spectra[3:]:self.assertEqual(s.options['baseline_regions'],source.options['baseline_regions'])
        self.assertEqual(self.w.project.spectra[1].options['baseline_regions'],[])
    def test_empty_source_cannot_erase_destination_masks(self):
        source=self.baseline_source(enabled=True);other=self.w.project.spectra[1];original={k:source.options.get(k) for k in BASELINE_KEYS}
        self.w.baseline_source.setCurrentIndex(self.w.baseline_source.findData(other.id));self.w.tree.clearSelection()
        self.tree_item('spectrum',source.id).setSelected(True);self.tree_item('spectrum',other.id).setSelected(True)
        self.w.tree.setCurrentItem(self.tree_item('spectrum',other.id),0,C.QItemSelectionModel.SelectionFlag.NoUpdate)
        QTest.mouseClick(self.w.batch_selected,C.Qt.MouseButton.LeftButton);self.wait_jobs()
        self.assertEqual(original,{k:source.options.get(k) for k in BASELINE_KEYS});self.assertFalse(self.w.baseline_apply_all.isEnabled())
    def test_batch_buttons_wait_for_pending_mask_processing(self):
        s=self.w.selected_spectrum();self.w.apply_processing({**s.options,'baseline_regions':[[-.4,-.1],[9.1,9.4]],'baseline_degree':2})
        self.assertFalse(self.w.baseline_apply_all.isEnabled());self.assertFalse(self.w.batch_selected.isEnabled());self.assertFalse(self.w.batch_group.isEnabled())
        self.wait_jobs();self.assertTrue(self.w.baseline_apply_all.isEnabled());self.assertEqual(self.w.baseline_source_id,s.id)
    def test_failed_batch_never_commits_partial_baselines(self):
        self.baseline_source(enabled=True);self.w.project.spectra[-1].metadata['x_sweep_Hz']=600.
        before=self.w.project.fingerprint();QTest.mouseClick(self.w.baseline_apply_all,C.Qt.MouseButton.LeftButton)
        deadline=time.monotonic()+30
        while self.w._jobs and time.monotonic()<deadline:self.app.processEvents();time.sleep(.01)
        try:
            self.assertFalse(self.w._jobs);self.assertTrue(self.messages);self.assertEqual(before,self.w.project.fingerprint())
        finally:self.messages.clear()
    def test_toolbar_hover_and_press_have_visible_feedback(self):
        toolbar=self.w.findChild(W.QToolBar);target=toolbar.widgetForAction(toolbar.actions()[0]);fingerprint=self.w.project.fingerprint()
        QTest.mouseMove(self.w.tree.viewport(),C.QPoint(10,10));self.app.processEvents();normal=target.grab().toImage()
        QTest.mouseMove(target,target.rect().center());self.app.processEvents();hover=target.grab().toImage()
        QTest.mousePress(target,C.Qt.MouseButton.LeftButton,pos=target.rect().center());self.app.processEvents();pressed=target.grab().toImage()
        QTest.mouseRelease(target,C.Qt.MouseButton.LeftButton,pos=C.QPoint(-5,-5))
        self.assertNotEqual(normal,hover);self.assertNotEqual(hover,pressed);self.assertEqual(fingerprint,self.w.project.fingerprint())
    def test_baseline_button_enables_real_drag_and_keeps_first_mask(self):
        s=self.w.selected_spectrum();original=s.arrays['processed'].copy();self.w.view.setCurrentIndex(self.w.view.findData('means'))
        QTest.mouseClick(self.w.baseline_select,C.Qt.MouseButton.LeftButton);self.app.processEvents()
        self.assertEqual(self.w.box.mode,'baseline');self.assertEqual(self.w.view.currentData(),'processed');self.assertTrue(self.w.baseline_panel_select.isChecked())
        self.drag_plot(8.9,9.1);self.wait_jobs();s=self.w.selected_spectrum()
        self.assertEqual(len(s.options['baseline_regions']),1);self.assertAlmostEqual(s.options['baseline_regions'][0][0],8.9,delta=.03)
        self.assertFalse(s.options['baseline_enabled']);self.assertTrue((s.arrays['processed']==original).all())
        self.drag_plot(-.35,-.1);self.wait_jobs();self.assertEqual(len(self.w.selected_spectrum().options['baseline_regions']),2)
    def test_reference_button_click_calibrates_selected_spectrum_and_undo(self):
        s=self.w.selected_spectrum();s.metadata['referencing_confirmed']=False;old=s.options['ppm_shift'];other=self.w.project.spectra[1].options['ppm_shift']
        self.w.reference_target.setValue(0);QTest.mouseClick(self.w.reference_select,C.Qt.MouseButton.LeftButton);self.app.processEvents()
        self.assertEqual(self.w.box.mode,'reference');point=self.plot_point(.8);expected=self.w.box.mapSceneToView(self.w.plot.mapToScene(point)).x()
        QTest.mouseMove(self.w.plot.viewport(),point);self.app.processEvents()
        self.assertTrue(self.w.reference_cursor.isVisible());self.assertAlmostEqual(self.w.reference_cursor.value(),expected)
        QTest.mouseClick(self.w.plot.viewport(),C.Qt.MouseButton.LeftButton,pos=point);self.wait_jobs()
        self.assertAlmostEqual(self.w.selected_spectrum().options['ppm_shift'],old-expected,places=6)
        self.assertTrue(self.w.selected_spectrum().metadata['referencing_confirmed']);self.assertEqual(self.w.box.mode,'zoom');self.assertEqual(other,self.w.project.spectra[1].options['ppm_shift'])
        self.w.undo();self.assertEqual(self.w.selected_spectrum().options['ppm_shift'],old);self.assertFalse(self.w.selected_spectrum().metadata['referencing_confirmed'])
    def test_reference_cursor_tracks_ppm_hides_on_leave_and_preserves_analysis(self):
        fingerprint=self.w.project.fingerprint();QTest.mouseClick(self.w.reference_select,C.Qt.MouseButton.LeftButton);self.app.processEvents()
        for ppm in (2.,5.,.8):
            point=self.plot_point(ppm);QTest.mouseMove(self.w.plot.viewport(),point);self.app.processEvents()
            expected=self.w.box.mapSceneToView(self.w.plot.mapToScene(point)).x()
            self.assertTrue(self.w.reference_cursor.isVisible());self.assertAlmostEqual(self.w.reference_cursor.value(),expected)
            self.assertIn(f'{expected:.6f}',self.w.reference_cursor.label.toPlainText())
        self.app.sendEvent(self.w.plot.viewport(),C.QEvent(C.QEvent.Type.Leave));self.assertFalse(self.w.reference_cursor.isVisible())
        self.w.tool.setCurrentIndex(self.w.tool.findData('zoom'));self.assertIsNone(self.w.reference_cursor)
        self.assertEqual(fingerprint,self.w.project.fingerprint())
    def test_zoom_double_click_restores_full_range_only_in_zoom_mode(self):
        self.w.full_spectrum();self.app.processEvents();full=self.w.box.viewRange()[0];fingerprint=self.w.project.fingerprint()
        self.w.box.setXRange(1,2,padding=0);self.app.processEvents()
        QTest.mouseDClick(self.w.plot.viewport(),C.Qt.MouseButton.LeftButton,pos=self.plot_point(1.5));self.app.processEvents()
        restored=self.w.box.viewRange()[0];self.assertLessEqual(restored[0],full[0]+.01);self.assertGreaterEqual(restored[1],full[1]-.01)
        self.w.tool.setCurrentIndex(self.w.tool.findData('pan'));self.w.box.setXRange(1,2,padding=0);self.app.processEvents()
        QTest.mouseDClick(self.w.plot.viewport(),C.Qt.MouseButton.LeftButton,pos=self.plot_point(1.5));self.app.processEvents()
        self.assertAlmostEqual(self.w.box.viewRange()[0][0],1);self.assertAlmostEqual(self.w.box.viewRange()[0][1],2);self.assertEqual(fingerprint,self.w.project.fingerprint())
    def test_analysis_worker_and_stale_controls(self):
        self.w.calculate();self.wait_jobs();self.assertIsNotNone(self.w.result);self.assertGreater(self.w.results_table.rowCount(),0)
        self.w.norm.setCurrentIndex(self.w.norm.findData('maximum'));self.assertIsNone(self.w.result);self.assertEqual(self.w.results_table.rowCount(),0)
    def test_stale_worker_rejected(self):
        self.w.calculate();self.w.norm.setCurrentIndex(self.w.norm.findData('maximum'));self.wait_jobs();self.assertIsNone(self.w.result)
    def test_visibility_independent_of_inclusion(self):
        s=self.w.project.spectra[0];fingerprint=self.w.project.fingerprint()
        item=next(i for i in self.w.tree.findItems('*',C.Qt.MatchFlag.MatchWildcard|C.Qt.MatchFlag.MatchRecursive) if tuple(i.data(0,C.Qt.ItemDataRole.UserRole))==('spectrum',s.id))
        self.w.tree.setCurrentItem(item);item.setCheckState(0,C.Qt.CheckState.Unchecked)
        self.assertFalse(s.visible);self.assertTrue(s.include);self.assertEqual(fingerprint,self.w.project.fingerprint())
    def test_manual_phase_signal_merges_complete_options(self):
        s=self.w.selected_spectrum();dialog=PhaseWindow(s.dataset(),self.w)
        changes=[];dialog.applied.connect(changes.append);dialog.controls['phase0_deg'].setValue(12.);dialog.commit()
        self.w.apply_processing({**s.options,**changes[0]});self.wait_jobs()
        self.assertEqual(self.w.selected_spectrum().options['phase0_deg'],12.);self.assertIn('fft_size',self.w.selected_spectrum().options)
    def test_edit_roi_invalidates_and_undo_restores(self):
        name=self.w.project.rois[0].name;self.w.result=analyze(self.w.project);self.w.show_results();self.w.roi_table.item(0,0).setText('Renamed')
        self.assertIsNone(self.w.result);self.assertEqual(self.w.project.rois[0].name,'Renamed');self.w.undo();self.assertEqual(self.w.project.rois[0].name,name)
    def test_processing_worker_and_undo(self):
        old=self.w.selected_spectrum().options['lb_Hz'];self.w.controls['lb_Hz'].setValue(.6);self.w.process_timer.stop();self.w.apply_processing();self.wait_jobs()
        self.assertEqual(self.w.selected_spectrum().options['lb_Hz'],.6);self.w.undo();self.assertEqual(self.w.selected_spectrum().options['lb_Hz'],old)
    def test_analysis_edit_does_not_discard_pending_processing(self):
        s=self.w.selected_spectrum();options={**s.options,'lb_Hz':.7};self.w.apply_processing(options)
        self.w.norm.setCurrentIndex(self.w.norm.findData('maximum'));self.wait_jobs()
        self.assertEqual(self.w.selected_spectrum().options['lb_Hz'],.7);self.assertEqual(self.w.project.settings['normalization'],'maximum');self.assertIsNone(self.w.result)
    def test_linked_result_and_matrix_selection(self):
        self.w.result=analyze(self.w.project);self.w.show_results();self.w.matrix_clicked(0,1)
        self.assertEqual(self.w.view.currentData(),'difference');self.assertEqual(len(self.w.selected_pair),2)
    def test_save_reload_async(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'roundtrip.nsl';save_project(self.w.project,path);before=self.w.project.fingerprint();self.w.open_path(path);self.wait_jobs();self.assertEqual(before,self.w.project.fingerprint());self.assertFalse(self.w.dirty)

if __name__=='__main__':unittest.main()
