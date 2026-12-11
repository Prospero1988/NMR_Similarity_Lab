"""Real offscreen Qt interactions, not a claim about every native Windows gesture."""
import os,unittest,time,tempfile
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from pathlib import Path
from PySide6 import QtCore as C,QtGui as G,QtWidgets as W
from PySide6.QtTest import QTest
from nsl.gui import Window
from nsl.demo import demo_project
from nsl.analysis import analyze
from nsl.phase_window import PhaseWindow
from nsl.storage import save_project
from nsl.batch import BASELINE_KEYS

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
