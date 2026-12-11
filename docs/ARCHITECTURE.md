# Architecture and source audit

NSL is a standalone Python 3.12 / PySide6 / pyqtgraph desktop application. It has
no runtime dependency on either reference repository. Source adaptations and
their MIT notices are listed in THIRD_PARTY.md. The previous installations were
read-only references; their existing uncommitted changes were not edited.

| Component | Responsibility |
|---|---|
| jeol.py | Read-only raw complex 1D import, metadata, units, checksums and filter-delay model |
| processing.py, solvent.py | Explicit FFT/phase/baseline processing and optional inherited tail model |
| models.py | Separate immutable arrays, sample hierarchy, settings, histories and fingerprints |
| grid.py | Axis validation, supported reference-grid interpolation, masks and disjoint integration |
| transforms.py | Analytical normalization, bounded rigid shifts and unavailable unvalidated gain correction |
| metrics.py, analysis.py | Float64 metrics, independent-preparation means/pairs, A–D modes and diagnostics |
| batch.py | Copy settings with an independent mask source and preservation of empty-mask destinations |
| storage.py | Atomic ZIP/JSON/non-pickle NumPy project save/load with array SHA256 |
| spectrum_view.py, phase_window.py | Inherited mouse navigation, selection and cached phase gestures |
| gui.py | Qt workstation, background jobs, transaction guards and result invalidation |
| figures.py, reports.py | Independent publication rendering and traceable scientific exports |
| startup.py | Relative deployment project and installation-local INI settings |
| tools/bootstrap.ps1 | Existing system Python discovery, local venv and Internet dependency installation |
| tools/build_deployment.py | Private deployment copy, authentic relative JDF backups and RAR manifest |
| tools/verify_deployment.py | Relocation, embedded-data and GUI verification with external reads denied |

Batch baseline work snapshots its source and destinations, computes every result
in a worker and commits the complete set once. A failed result or changed
destination/ROI cancels the set; no partially copied baselines are committed.
The source mask selection does not follow highlighted destination rows. Empty
source masks do not delete destination masks. Only deliberate reset/clear actions
remove a mask.

The distribution omits .git, developer .venv, caches, personal settings and the
private original requirements attachments. Experimental project/JDF payloads
exist only in the explicitly requested local deployment and remain ignored by Git.
