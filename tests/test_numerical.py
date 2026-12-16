import unittest
from copy import deepcopy
import numpy as np
from scipy.stats import pearsonr
from nsl.metrics import metrics
from nsl.grid import checked_axis,harmonize,region_mask,masked_area
from nsl.transforms import normalize,estimate_shift,shifted,instrumental_correction
from nsl.analysis import analyze,preparation_arrays,group_arrays,local_similarity,multivariate
from nsl.models import Project,Spectrum,Group,ROI

def spectrum(x,y,g,prep,name=None):
    return Spectrum(name=name or prep,group_id=g,preparation=prep,preparation_confirmed=True,
        arrays={'ppm':np.asarray(x,float),'processed':np.asarray(y,float),'fid':np.ones((1,16),complex)},
        metadata={'parameters':{'recvr_gain':{'value':36}},'referencing_confirmed':True},options={'baseline_enabled':False})

def project(amplitude=1.,shift=0.,perturb=0.):
    x=np.linspace(0,10,10001);base=lambda z:np.exp(-((z-2)/.08)**2)+.6*np.exp(-((z-7)/.05)**2)
    p=Project(groups=[Group(name='Ref'),Group(name='Other')],rois=[ROI('Left',1,3),ROI('Right',6,8)])
    p.combined={'Combined':[r.id for r in p.rois]};p.settings.update(reference_id=p.groups[0].id,max_shift_ppm=.03,normalization='least_squares')
    for gi,g in enumerate(p.groups):
        for i in range(3):
            y=base(x) if gi==0 else amplitude*base(x-shift)+perturb*np.exp(-((x-2.6)/.025)**2)
            p.spectra.append(spectrum(x,y,g.id,f'P{i+1}'))
    p.settings['grid_reference_id']=p.spectra[0].id;return p

class MetricsTests(unittest.TestCase):
    def test_identical_and_independent_reference(self):
        x=np.array([1.,2.,4.,8.]);r=metrics(x,x,7)
        self.assertAlmostEqual(r['pearson'],1);self.assertAlmostEqual(r['cosine'],1);self.assertEqual(r['rmse'],0);self.assertEqual(r['mad'],0)
        y=np.array([1.,2.2,3.8,9.]);r=metrics(x,y,7)
        self.assertAlmostEqual(r['pearson'],pearsonr(x,y).statistic);self.assertAlmostEqual(r['rmse'],np.sqrt(np.mean((x-y)**2)))
        self.assertAlmostEqual(r['cosine'],np.dot(x,y)/np.sqrt(np.dot(x,x)*np.dot(y,y)))
    def test_amplitude_offset_negative(self):
        x=np.arange(1.,11)
        self.assertAlmostEqual(metrics(x,2*x,9)['pearson'],1);self.assertGreater(metrics(x,2*x,9)['mad'],0)
        self.assertAlmostEqual(metrics(x,x+3,9)['pearson'],1);self.assertAlmostEqual(metrics(x,x+3,9)['mad'],3)
        self.assertAlmostEqual(metrics(x,-x,9)['cosine'],-1)
    def test_undefined_and_invalid(self):
        r=metrics(np.zeros(4),np.zeros(4),0)
        self.assertIsNone(r['pearson']);self.assertIsNone(r['cosine']);self.assertIsNone(r['mad_pct']);self.assertEqual(len(r['undefined']),3)
        for x,y in [([1],[1]),([1,2],[1,np.nan]),([1,2],[1,2,3])]:
            with self.assertRaises(ValueError):metrics(x,y,1)
    def test_broadening_noise_and_new_signal(self):
        x=np.linspace(-2,2,1001);a=np.exp(-x*x/.03);rng=np.random.default_rng(42)
        for b in (np.exp(-x*x/.05),a+rng.normal(0,.01,len(x)),a+.01*np.exp(-(x-.8)**2/.001)):
            self.assertGreater(metrics(a,b,1)['rmse'],0)

class GridTests(unittest.TestCase):
    def test_axes(self):
        x,y,d=checked_axis([3,2,1],[9,4,1]);np.testing.assert_equal(x,[1,2,3]);self.assertTrue(d['uniform'])
        for x in ([1,1,2],[1,3,2],[1,np.nan,3]):
            with self.assertRaises(ValueError):checked_axis(x,[1,2,3])
    def test_intersection_roundtrip_and_no_alignment(self):
        a=spectrum(np.linspace(0,10,101),np.linspace(0,20,101),'g','a');b=spectrum(np.linspace(1,9,65),np.linspace(2,18,65),'g','b')
        x,values,rt,diag=harmonize([a,b],a.id)
        self.assertEqual(x[0],1);self.assertEqual(x[-1],9);np.testing.assert_allclose(values[a.id],values[b.id]);self.assertLess(diag[b.id]['roundtrip_rmse'],1e-14)
    def test_combined_overlap_and_gap_area(self):
        x=np.arange(0.,11);m=region_mask(x,[(1,4),(3,5),(8,10)])
        self.assertEqual(m.sum(),8);self.assertAlmostEqual(masked_area(x,np.ones(11),m),6)
        with self.assertRaises(ValueError):region_mask(x,[(-1,2)])

class TransformationTests(unittest.TestCase):
    def setUp(self):
        self.x=np.linspace(0,10,10001);self.y=np.exp(-((self.x-4)/.08)**2)+.5*np.exp(-((self.x-6)/.1)**2);self.mask=(self.x>=2)&(self.x<=8)
    def test_factors_all_methods_and_roi_exclusion(self):
        for method in ('maximum','l2','absolute_area','roi_integral','tsp','least_squares','pqn'):
            y,r=normalize(self.x,self.y,3*self.y,method,self.mask,tsp_validated=True)
            self.assertAlmostEqual(r['factor'],1/3,places=12);np.testing.assert_allclose(y,self.y,atol=1e-15)
        with self.assertRaises(ValueError):normalize(self.x,self.y,self.y,'tsp',self.mask)
        with self.assertRaises(ValueError):normalize(self.x,self.y,-self.y,'least_squares',self.mask)
        with self.assertRaises(ValueError):normalize(self.x,self.y,np.zeros(len(self.x)),'l2',self.mask)
    def test_gain_unknown_and_duplicate(self):
        y,rec=instrumental_correction(self.y,{},False);np.testing.assert_equal(y,self.y)
        for m in ({},{'receiver_gain_correction_applied':True}):
            with self.assertRaises(ValueError):instrumental_correction(self.y,m,True)
        _,r=normalize(self.x,self.y,4*self.y,'l2',self.mask);self.assertAlmostEqual(r['factor'],.25)
    def test_shift_sign_subgrid_and_support(self):
        for delta in (.012,-.014,.0034,-.0067):
            y=np.exp(-((self.x-delta-4)/.08)**2)+.5*np.exp(-((self.x-delta-6)/.1)**2)
            shift,rec=estimate_shift(self.x,self.y,y,self.mask,.03)
            self.assertAlmostEqual(shift,-delta,delta=2e-5);z=shifted(self.x,y,shift)
            self.assertLess(metrics(self.y[self.mask],z[self.mask],1)['rmse'],2e-5)
        z=shifted(self.x,self.y,.02);self.assertTrue(np.isnan(z[:20]).all())
    def test_flat_shift(self):
        with self.assertRaises(ValueError):estimate_shift(self.x,np.ones(len(self.x)),self.y,self.mask,.03)

class AnalysisTests(unittest.TestCase):
    def test_hierarchy_unequal_technical_replicates(self):
        a=spectrum([0,1],[0,2],'g','p1');b=spectrum([0,1],[0,4],'g','p1');c=spectrum([0,1],[0,9],'g','p2')
        pp=preparation_arrays([a,b,c],{a.id:a.arrays['processed'],b.id:b.arrays['processed'],c.id:c.arrays['processed']});gg=group_arrays([a,b,c],pp)
        np.testing.assert_equal(gg['group:g'],[0,6]);self.assertEqual(len(pp),2)
    def test_modes_denominator_three_pairs_and_true_difference(self):
        p=project(2,.007,perturb=.03);r=analyze(p)
        self.assertTrue(all('error' not in v for v in r.modes.values()))
        rows=[x for x in r.rows if x['kind']=='group_mean' and x['region']=='Combined'];self.assertEqual(len(rows),4)
        self.assertEqual(len({x['denominator'] for x in rows}),1);self.assertLess(rows[-1]['rmse'],rows[0]['rmse']);self.assertGreater(rows[-1]['rmse'],.0005)
        for s in r.summaries:self.assertEqual(s['pairs'],3);self.assertEqual(s['n_preparations'],3)
    def test_combined_not_average_and_mean_not_pairwise_average(self):
        p=project();p.spectra[-1].arrays['processed']=p.spectra[-1].arrays['processed']*1.5;p.spectra[-2].arrays['processed']=p.spectra[-2].arrays['processed']*.5;r=analyze(p)
        regions=r.modes['A']['regions'];combined=regions['Combined'];keys=list(k for k in combined['values'] if k.startswith('group:'))
        expected=metrics(combined['values'][keys[0]][combined['mask']],combined['values'][keys[1]][combined['mask']],combined['denominator'])
        actual=next(row for row in r.rows if row['mode']=='A' and row['region']=='Combined' and row['kind']=='group_mean')
        self.assertAlmostEqual(actual['rmse'],expected['rmse'])
        pairs=[row['rmse'] for row in r.rows if row['mode']=='A' and row['region']=='Combined' and row['kind']=='between_preparation'];self.assertNotAlmostEqual(actual['rmse'],np.mean(pairs))
    def test_local_alignment_and_boundaries(self):
        p=project();p.settings['alignment']='local';x=p.spectra[0].arrays['ppm']
        for s in p.spectra[3:]:s.arrays['processed']=np.exp(-((x-2-.01)/.08)**2)+.6*np.exp(-((x-7+.013)/.05)**2)
        r=analyze(p);self.assertNotIn('error',r.modes['D']);data=r.modes['D']['regions']['Combined'];self.assertTrue(data['local_segments'])
        self.assertEqual(len(set(data['segments'][data['mask']])),2)
        for mode in 'ABCD':np.testing.assert_equal(r.modes[mode]['regions']['Combined']['mask'],data['mask'])
        shifts=[t['shift_ppm'] for t in r.transformations if t['mode']=='D' and t['entity']==p.spectra[-1].id and t['region'] in ('Left','Right')]
        self.assertAlmostEqual(shifts[0],-.01,delta=1e-4);self.assertAlmostEqual(shifts[1],.013,delta=1e-4)
    def test_group_level_is_different(self):
        p=project();p.spectra[-1].arrays['processed']=np.roll(p.spectra[-1].arrays['processed'],30)*10
        a=analyze(p);p.settings['transform_level']='group';b=analyze(p)
        ra=next(r for r in a.rows if r['mode']=='B' and r['region']=='Combined' and r['kind']=='group_mean')
        rb=next(r for r in b.rows if r['mode']=='B' and r['region']=='Combined' and r['kind']=='group_mean')
        self.assertNotAlmostEqual(ra['rmse'],rb['rmse'])
    def test_full_view_keeps_points_between_rois_without_extending_metrics(self):
        p=project(amplitude=1.2,shift=.01);r=analyze(p)
        gap=(r.grid>3.5)&(r.grid<5.5)
        for mode in 'ABCD':
            data=r.modes[mode]['full_view'];self.assertTrue(data['mask'][gap].all())
            self.assertFalse(r.modes[mode]['regions']['Combined']['mask'][gap].any())
            for value in data['values'].values():self.assertTrue(np.isfinite(value[data['mask']]).all())
        self.assertEqual({row['region'] for row in r.rows},{'Left','Right','Combined'})
        self.assertTrue(all(row['n']==4002 for row in r.rows if row['region']=='Combined'))
    def test_local_alignment_does_not_invent_full_spectrum_alignment(self):
        p=project();p.settings['alignment']='local';r=analyze(p)
        for mode in 'CD':
            self.assertNotIn('full_view',r.modes[mode]);self.assertIn('full_view_error',r.modes[mode])
            self.assertIn('Combined',r.modes[mode]['regions'])
        for mode in 'AB':self.assertIn('full_view',r.modes[mode])
    def test_invalid_mode_no_silent_fallback(self):
        p=project();p.settings.update(normalization='tsp',tsp_validated=False,tsp_region=[1,3]);r=analyze(p)
        self.assertIn('error',r.modes['B']);self.assertNotIn('error',r.modes['A']);self.assertNotIn('error',r.modes['C'])
    def test_overlap_counting_and_coverage(self):
        p=project();p.rois.append(ROI('Overlap',1.5,2.5));p.combined['Combined'].append(p.rois[-1].id);r=analyze(p)
        self.assertEqual(r.modes['A']['regions']['Combined']['mask'].sum(),4002)
        p.rois.append(ROI('Outside',20,21));r=analyze(p);self.assertTrue(any(x['code']=='ROI_COVERAGE' for x in r.qc))
    def test_cross_conditions_requires_confirmation(self):
        p=project();p.groups[1].concentration='2 mg/mL'
        with self.assertRaises(ValueError):analyze(p)
        p.settings['cross_conditions_confirmed']=True;self.assertTrue(analyze(p).rows)
    def test_fingerprint_and_display_preservation(self):
        p=project();h=p.fingerprint();original=p.spectra[0].arrays['processed'].copy();analyze(p);np.testing.assert_equal(original,p.spectra[0].arrays['processed'])
        p.spectra[0].visible=False;p.figure_presets['test']={'dpi':600};self.assertEqual(h,p.fingerprint())
        p.settings['normalization']='maximum';self.assertNotEqual(h,p.fingerprint())
    def test_exploratory(self):
        p=project();r=analyze(p);d=r.modes['A']['regions']['Combined'];ids={k:v for k,v in d['values'].items() if ':' not in k}
        mv=multivariate(ids,d['mask']);self.assertEqual(mv['scores'].shape,(6,2));self.assertEqual(mv['linkage'].shape,(5,4))
        local=local_similarity(r.grid,r.reference_values,r.reference_values,.1,d['denominator'],d['mask']);self.assertTrue(local)

if __name__=='__main__':unittest.main()
