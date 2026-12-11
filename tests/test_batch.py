"""Baseline copies must not alias masks or erase existing processing implicitly."""
import unittest
from copy import deepcopy
from nsl.batch import copy_processing_options,BASELINE_KEYS
from nsl.demo import demo_project

class BatchTests(unittest.TestCase):
    def test_masks_are_copied_independently_and_phase_is_preserved(self):
        p=demo_project();source=deepcopy(p.spectra[0].options);target=deepcopy(source)
        source.update(baseline_regions=[[1,2],[8,9]],baseline_enabled=True,baseline_degree=2)
        target.update(phase0_deg=17.,ppm_shift=.03,lb_Hz=2.)
        copied=copy_processing_options(target,source,baseline_source=source)
        self.assertEqual(copied['phase0_deg'],17.);self.assertEqual(copied['ppm_shift'],.03);self.assertEqual(copied['lb_Hz'],source['lb_Hz'])
        copied['baseline_regions'][0][0]=42;self.assertEqual(source['baseline_regions'][0][0],1)
    def test_empty_masks_preserve_all_target_baseline_settings(self):
        p=demo_project();empty=p.spectra[0].options;target=deepcopy(empty)
        target.update(baseline_regions=[[1,2]],baseline_enabled=True,baseline_degree=3)
        copied=copy_processing_options(target,empty,baseline_source=empty)
        self.assertEqual({k:copied.get(k) for k in BASELINE_KEYS},{k:target.get(k) for k in BASELINE_KEYS})
        with self.assertRaises(ValueError):copy_processing_options(target,baseline_source=empty,baseline_only=True)
    def test_baseline_only_copy_changes_no_other_parameters(self):
        p=demo_project();target=p.spectra[0].options;source=deepcopy(target);source.update(lb_Hz=10.,fft_size=500000,phase0_deg=30.,baseline_regions=[[1,2]],baseline_degree=2)
        copied=copy_processing_options(target,source,baseline_source=source,baseline_only=True,copy_phase=True)
        self.assertEqual({k:v for k,v in copied.items() if k not in BASELINE_KEYS},{k:v for k,v in target.items() if k not in BASELINE_KEYS})

if __name__=='__main__':unittest.main()
