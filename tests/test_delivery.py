import io,json,os,tempfile,unittest,zipfile
from pathlib import Path
from copy import deepcopy
import numpy as np
from PIL import Image
from nsl.demo import demo_project
from nsl.analysis import analyze
from nsl.figures import FigureOptions,render,figure_bytes,export_figure,render_summary
from nsl.storage import save_project,load_project,save_configuration
from nsl import reports
from nsl.jeol import RawData
from nsl.processing import default_options,process_fids,phase_radians,validate_baseline_roi_overlap

class ProcessingTests(unittest.TestCase):
    def test_fft_exact_size_and_no_gain_or_scan_scaling(self):
        n=512;t=np.arange(n)/1000.;fid=np.exp(2j*np.pi*40*t)[None,:]
        meta={'x_sweep_Hz':1000.,'x_frequency_Hz':100e6,'offset_ppm':4.,'digital_filter':False,'parameters':{'recvr_gain':{'value':10},'scans':{'value':2}}}
        raw=RawData(fid,meta);o=default_options(raw);o.update(lb_Hz=0.,fft_size=1500)
        ds=process_fids(raw,o);expected=np.fft.fftshift(np.fft.fft(fid,n=1500,axis=1),axes=1)
        np.testing.assert_allclose(ds.phased,expected);self.assertEqual(ds.diagnostics['nfft'],1500)
        meta2=deepcopy(meta);meta2['parameters']['recvr_gain']['value']=60;meta2['parameters']['scans']['value']=64
        np.testing.assert_allclose(process_fids(RawData(3*fid,meta2),o).spectrum.real,3*ds.spectrum.real,atol=1e-12,rtol=1e-12)
        o['fft_size']=100
        with self.assertRaises(ValueError):process_fids(raw,o)
    def test_phase_pivot_invariance(self):
        raw=RawData(np.ones((1,100),complex),{'offset_ppm':5.,'x_sweep_Hz':1000.,'x_frequency_Hz':500e6})
        a=default_options(raw);a.update(phase0_deg=20.,phase1_deg=45.,pivot_ppm=3.);b=deepcopy(a);b['pivot_ppm']=4.;b['phase0_deg']+=45*(4-3)/2
        x=np.linspace(0,10,100);np.testing.assert_allclose(phase_radians(x,raw.metadata,a),phase_radians(x,raw.metadata,b))
    def test_solvent_disabled_and_protected_baseline(self):
        p=demo_project();s=p.spectra[0];o=deepcopy(s.options);self.assertFalse(o['baseline_solvent_tail']);o.update(baseline_solvent_tail=True,baseline_regions=[[-.2,-.1],[9,9.2]])
        with self.assertRaises(ValueError):process_fids(RawData(s.arrays['fid'],s.metadata),o)
        with self.assertRaises(ValueError):validate_baseline_roi_overlap([[1,2]],[[1.5,2.5]])
    def test_incomplete_baseline_preview_preserves_masks_and_intensities(self):
        s=demo_project().spectra[0];o=deepcopy(s.options);o['baseline_regions']=[[8.99,9.01]]
        ds=process_fids(RawData(s.arrays['fid'],s.metadata),o)
        self.assertEqual(ds.options['baseline_regions'],[[8.99,9.01]]);self.assertIsNone(ds.diagnostics['baseline']);self.assertTrue(ds.diagnostics['warnings'])
        np.testing.assert_equal(ds.spectrum.real[0],s.arrays['processed'])
        o['baseline_enabled']=True
        with self.assertRaises(ValueError):process_fids(RawData(s.arrays['fid'],s.metadata),o)

class PersistenceExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.p=demo_project();cls.r=analyze(cls.p)
    def test_project_roundtrip_and_integrity(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'test.nsl';save_project(self.p,path);q=load_project(path)
            self.assertEqual(self.p.fingerprint(),q.fingerprint());np.testing.assert_equal(self.p.spectra[0].arrays['fid'],q.spectra[0].arrays['fid'])
            self.assertFalse(q.spectra[0].arrays['fid'].flags.writeable)
            with zipfile.ZipFile(path,'a') as z:
                header=json.loads(z.read('project.json'));name=next(iter(header['sha256']));header['sha256'][name]='bad';z.writestr('project.json',json.dumps(header))
            with self.assertRaises(ValueError):load_project(path)
    def test_raster_dimensions_resolution_white_no_grid(self):
        o=FigureOptions(width_mm=101.6,height_mm=50.8,dpi=300);fig=render(self.r,'A','API – aromatic','group_overlay',o)
        self.assertFalse(any(line.get_visible() for line in fig.axes[0].get_xgridlines()));self.assertTrue(fig.axes[0].xaxis_inverted())
        im=Image.open(io.BytesIO(figure_bytes(fig,o)));self.assertEqual(im.size,(1200,600));self.assertAlmostEqual(im.info['dpi'][0],300,delta=.1)
        self.assertEqual(im.convert('RGB').getpixel((0,0)),(255,255,255))
    def test_formats_and_no_analysis_mutation(self):
        before=self.p.fingerprint();o=FigureOptions(width_mm=85,height_mm=65,dpi=150)
        with tempfile.TemporaryDirectory() as td:
            for ext in ('png','tiff','svg','pdf'):
                path=Path(td)/('figure.'+ext);export_figure(path,self.r,'D','API – aromatic','group_overlay',o);self.assertGreater(path.stat().st_size,1000)
            self.assertIn('<text', (Path(td)/'figure.svg').read_text(encoding='utf-8'))
        self.assertEqual(before,self.p.fingerprint())
    def test_stale_exports_and_settings(self):
        p=deepcopy(self.p);p.settings['normalization']='maximum'
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):reports.export_csv(Path(td)/'stale.csv',p,self.r)
            save_configuration(self.p,Path(td)/'config.json');self.assertIn('configuration',json.loads((Path(td)/'config.json').read_text(encoding='utf-8')))
    def test_csv_xlsx_spectra(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td);reports.export_csv(path/'metrics.csv',self.p,self.r);reports.export_xlsx(path/'metrics.xlsx',self.p,self.r);reports.export_spectra_csv(path/'spectra.csv',self.p,self.r,'A','API – aromatic')
            from openpyxl import load_workbook
            wb=load_workbook(path/'metrics.xlsx');self.assertIn('Transformations',wb.sheetnames);self.assertEqual(wb['Metrics'].max_row,len(self.r.rows)+1)
            self.assertTrue((path/'spectra.csv').read_text(encoding='utf-8-sig').startswith('ppm,analytical_segment'))
    def test_report_generation_numbering_and_figures(self):
        # A compact report fixture keeps this integration test practical.
        p=deepcopy(self.p);p.rois=[p.rois[2]];p.combined={};r=analyze(p)
        with tempfile.TemporaryDirectory() as td:
            path=Path(td);reports.export_html(path/'report.html',p,r);reports.export_docx(path/'report.docx',p,r)
            text=(path/'report.html').read_text(encoding='utf-8');self.assertIn('Figure 1.',text);self.assertIn('data:image/png;base64,',text);self.assertNotIn('JASON',text)
            with zipfile.ZipFile(path/'report.docx') as z:
                xml=z.read('word/document.xml').decode();self.assertIn('Figure 1.',xml);self.assertIn('w:drawing',xml);self.assertTrue(any(n.startswith('word/media/') for n in z.namelist()))

if __name__=='__main__':unittest.main()
