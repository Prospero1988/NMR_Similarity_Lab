# Verification status for version 0.1.7

On 2026-12-16, **85 automated tests passed** using the project-local Python 3.12
environment on Windows x64. Command: `python -m unittest discover -s tests -q`.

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

Current-view export checks cover non-contiguous visible selections, full-resolution
curve arrays, colours/alpha, immutable snapshots, exact viewport limits, processed
stacking before/after A–D, before-baseline offsets and independent ROI overlays/labels.
Actual Qt button interaction exports SVG without requiring an analysis result.
Renderer checks cover uncertainty bands/residual panels, disjoint paths, all four
formats, exact raster dimensions, white backgrounds and preservation of input data.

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

Full-view regression checks cover supported points between disjoint ROIs in all
global modes, unchanged ROI point counts, explicit local-alignment limitations,
zoom preservation when switching ranges, unchanged transformation records,
legacy export/preview routing and preview without an analytical result.

Stack-in-zoom regression checks exercise the actual Export-tab preview and file
routes, explicit offsets, three non-contiguous visible samples while the live
view shows group means, exact ppm limits and automatic vertical fitting, shared
preview/save scenes and panel-controlled raster dimensions. Additional cases
cover automatic spacing using in-window amplitudes, disjoint paths, optional
baseline overlays, processed arrays after D analysis, no double-offset of an
already stacked live view, unchanged project/results, and legacy named-ROI stacks.

Intensity-zoom regressions keep a -2..40 viewport despite an in-range 6000-unit
peak: six curves at offset 10 produce an aggregate -2..90 axis and independent
artist clip windows. Numerical arrays retain the full peak values. Checks cover
automatic spacing from the Y window, explicit full-amplitude opt-out, SVG clipping,
preview/file identity, unchanged interactive axes and processed export without A–D.
Private real-project verification reproduces the six-spectrum WATERGATE scenario
at 1.2..4.2 ppm, -2.5..40.5 a.u., offsets 10 and automatic 47.3. All processed
arrays and the original project checksum remain unchanged. No real-data images
or project files are included in the repository or public archive.
