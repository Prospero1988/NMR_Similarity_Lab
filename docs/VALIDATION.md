# Verification status for version 0.1.3

On 2026-12-11, **62 automated tests passed** using the project-local Python 3.12
environment on Windows x64. Command: `python -m unittest discover -s tests -q`.
Observed duration for the final pre-deployment run: 18.063 seconds.

This distribution uses existing system Python 3.12 x64. Dependencies are installed
from the Internet into a fresh local virtual environment on first launch.
No Python executable/installer, wheelhouse or prebuilt virtual environment is bundled.

Coverage includes metrics against independent NumPy/SciPy calculations; amplitude,
baseline, noise, broadening and additional signals; positive/negative/sub-grid
shifts; common grids and interpolation; overlapping/disjoint regions; fixed
denominators; independent versus technical replicates; spectrum versus group
transformations; original-array preservation; JDF endianness/sign/precision;
portable project integrity; image dimensions/DPI/vector formats; report structure;
and actual offscreen Qt interactions with background jobs and stale-result guards.

The baseline-copy regression cases exercise a separately selected mask source,
selected destinations, the highlighted group, all six spectra, preservation of
phase/referencing and other processing, empty-mask protection, independent fits,
undo and failure without partial commits. Startup tests check relative example
paths, local settings and a moved installation.

Baseline display tests cover independent visibility switches, clean defaults,
persisted preferences, distinct mask/ROI colors and line styles, automatic mask
visibility on entering selection mode and manual hiding in that mode. Switching
these overlays preserves the project fingerprint, analysis results and job state.

Real-data staging loads the saved six-spectrum WATERGATE project, preserves its
analyst-entered phase/referencing, copies its existing masks/settings to all six
spectra, verifies authentic JDF checksums and embedded FIDs, recomputes all four
modes and round-trips the portable project. It produced 888 comparison records.
The input project and original experimental files remain unchanged.

The deployment includes a verification tool that checks a relocated extraction,
all file hashes, the relative JDF backups, embedded-FID reprocessing and A–D
analysis while denying all JDF and original-network reads. Actual release-run
results, when present, are recorded in DEPLOYMENT_CHECK.json in the package root.

These are software/integration checks, not laboratory-method validation. Receiver
gain conversion/compensation, WATERGATE suitability of the presaturation-tail
model, final phase/reference choices, suitability of historical ROI presets and
product equivalence remain analyst responsibilities. The historical 268K FFT
convention is unresolved. DOCX generation/figure placement is checked structurally;
complete native pagination/appearance across Office versions is not certified.
PDF is a figure format; report PDF conversion is an external operation.
