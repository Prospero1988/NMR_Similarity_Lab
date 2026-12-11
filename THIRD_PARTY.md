# Attribution

NMR Similarity Lab adapts code from **DOSY Lab** and **qNMR Lab**, copyright
2026 Prospero1988, MIT. The MIT notice is preserved in LICENSE and
licenses/DOSY_Lab_MIT.txt. The new application neither imports from nor modifies
the reference installations.

| NSL module | Source | Adaptation |
|---|---|---|
| jeol.py | qNMR qnmr/jeol.py, derived from DOSY bin/jeol.py | Raw complex 1D reader, header validation, metadata, units, immutable FID, SHA256 and supported filter-delay inference |
| processing.py | qNMR qnmr/processing.py, derived from DOSY bin/core.py | Apodisation, FFT, ppm convention, phasing, baseline masks, signed integration and coarse PH0; exact FFT size added |
| solvent.py | DOSY bin/core.py | Dispersive solvent-tail basis, protected core, wing masks and conditioning checks; WATERGATE suitability remains unvalidated |
| spectrum_view.py | qNMR qnmr/spectrum_view.py, derived from DOSY | Mouse zoom/pan, display-only wheel gain, ROI selection/splitting and cached phase gestures |
| phase_window.py and spectrum_settings.py | qNMR | Cached phase editor, pivot invariance and appearance controls |
| _catalog.py | qNMR | PL/EN text catalogue for reused processing widgets |
| tools/bootstrap.ps1 | qNMR tools/bootstrap.ps1 | Existing system Python discovery, local venv, dependency check and bootstrap lock; NSL entry point; no Python installer or offline wheels |
| figures.py and reports.py | qNMR report_figures.py and report_format.py conventions | Independent white Figure/Agg canvas, scientific numeric formatting and reporting separation adapted to the comparison data model |

Libraries retain their distributed licences. PySide6/Qt has LGPL/GPL/commercial
licensing alternatives; see [Qt licensing](https://doc.qt.io/qtforpython-6/licenses.html).
Dependencies are dynamically loaded from the project environment, with their
licence files retained. No installed dependency was edited.
