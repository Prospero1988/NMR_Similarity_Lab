"""Explicit processing copies, with independent baseline and destination selection."""
from copy import deepcopy

BASELINE_KEYS=('baseline_regions','baseline_degree','baseline_enabled','baseline_preview',
               'baseline_per_layer','baseline_solvent_tail','solvent_center_ppm','solvent_suitability_confirmed')
INDIVIDUAL_KEYS=('phase0_deg','phase1_deg','pivot_ppm','ppm_shift','filter_delay_samples')

def copy_processing_options(target,source=None,*,baseline_source=None,baseline_only=False,copy_phase=False):
    """Use identical masks/settings, never another spectrum's fitted baseline.

    An empty source cannot clear a destination baseline through batch copying.
    Deliberate removal remains a separate explicit operation.
    """
    has_masks=bool(baseline_source and baseline_source.get('baseline_regions'))
    if baseline_only and not has_masks:raise ValueError('Select a baseline source with non-empty masks.')
    options=deepcopy(target if baseline_only else source)
    if not baseline_only and not copy_phase:
        for key in INDIVIDUAL_KEYS:options[key]=deepcopy(target[key])
    baseline=baseline_source if has_masks else target
    for key in BASELINE_KEYS:
        if key in baseline:options[key]=deepcopy(baseline[key])
        else:options.pop(key,None)
    return options
