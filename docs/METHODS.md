# Scientific methods and numerical conventions

## Processing and intensity provenance

The conventional 1D pipeline is adapted from qNMR/DOSY Lab, not from a new FFT
convention. The reader forms `section_0 - 1j*section_1`, preserving stored floating
values. Time points are `j / spectral_width_Hz`. Apodisation is
`exp(-π LB t) exp(-(π GB t)²/(4 ln 2))`. NumPy's unnormalised forward FFT is shifted
to increasing frequency. Chemical shift is `offset + f/frequency_MHz + ppm_shift`.
The GUI reverses this increasing axis for display. PH0/PH1 use the full acquired
spectral width and an explicit pivot, with the inherited filter delay ramp.
The phase editor changes PH0 when the pivot moves to preserve the phase function.

No software gain/scan compensation is performed. Reading unchanged array values
does not establish whether the instrument itself has already compensated them.
The JDF `recvr_gain` parameter is retained with its value, decimal scaler and units.
An acquisition header value must not be replaced by an experiment-source default
from the textual context. In the inspected files the actual parameter was unitless;
this does not establish a linear physical amplification law. No verified JEOL
conversion or acquisition-side compensation rule was found, so instrumental
gain correction is unavailable. Repeated correction is explicitly rejected.

The [JEOL tutorial](https://www.uh.edu/nsm/chemistry/resources/nmr/ecaxsii_advanced_mode_tutorial_manual.pdf)
describes automatic receiver-gain adjustment; it does not establish the needed
JDF amplitude compensation convention. The study
[Receiver gain function](https://pmc.ncbi.nlm.nih.gov/articles/PMC3071559/)
illustrates why nominal gain alone need not describe actual amplification; it is
not used as a JEOL calibration. Equal gain and nominal metadata do not prove
quantitative intensity comparability.

FFT size is an exact integer, at least the acquired FID length. The initial
262144-point setting is provisional; the historical **268K** convention remains
unresolved without a verified processing record. Data are never truncated to
force an FFT size. No arbitrary smoothing or peak removal is performed.

Baseline fitting uses a Legendre polynomial over explicitly selected masks, with
conditioning checks. Baseline subtraction is off until activated. Committed masks
cannot cross active analytical ROIs. The optional inherited dispersive tail basis
is `d / max(abs(d),0.15)²`, with `d=ppm−solvent_center`, fitted jointly with the
polynomial. Two peak-free wings are required within 0.15–1.50 ppm. The central
continuation is a model, not recovered signal. Its WATERGATE suitability is
unvalidated and requires analyst assessment. Original before-correction data remain.

## Grids and regions

Axes must be finite and strictly monotonic. Descending axes are reversed; duplicate
or nonmonotonic coordinates are rejected. Uniformity, increment and coverage are
recorded. The chosen reference axis is clipped to intersecting coverage, and all
spectra are linearly interpolated without extrapolation. This operation does not
align peaks, fit amplitudes or normalize intensities. Round-trip interpolation
back to supported original points yields global and ROI RMSE and maximum absolute
error. Comparison with observed group RMSE is diagnostic, without an acceptance threshold.

ROI bounds are inclusive. Exclusions are subtracted. Boolean unions ensure every
spectral point is counted once, including overlap and shared boundaries. Combined
metrics are calculated from the union vector, not averaged regional metrics.
Disjoint intervals are integrated separately with trapezoids; no area is integrated
across gaps. Thus vector metrics use point-count weighting, while area-based
normalization uses ppm spacing. A partially covered ROI is reported, not extrapolated.

## Analytical normalization

Let `x` be the original designated reference, `y` the comparison and `M` the explicit
fitting domain after exclusions. All factors below rescale `y` onto the reference
scale, preserving `x` as the common anchor. They do not replace stored processed data.

| Method | Factor applied to y |
|---|---|
| None | 1 |
| Maximum absolute intensity | max(abs(x[M])) / max(abs(y[M])) |
| L2 | norm(x[M],2) / norm(y[M],2) |
| Absolute area | integral_M abs(x) dppm / integral_M abs(y) dppm |
| Selected ROI signed integral | integral_M x dppm / integral_M y dppm; both positive |
| TSP | Same signed-area ratio on the TSP ROI, only with analyst suitability confirmation |
| Least squares | dot(x[M],y[M]) / dot(y[M],y[M]); no intercept |
| PQN | 1 / median(y_i/x_i) over informative same-sign points in M |

PQN discards quotients where `abs(x_i) <= 1e-8 max(abs(x[M]))` or signs disagree,
and requires at least three remaining quotients. This numerical domain rule is
reported here, not an analytical acceptance threshold. Factors must be finite
and positive; invalid estimates make the affected mode unavailable. Fitting regions,
excluded regions, factor, point count and residual RMSE are exposed. A signed ROI
integral is inappropriate when significant negative/cancelling absorption remains.
TSP suitability includes concentration, signal integrity, acquisition and matrix effects.

## Alignment and analytical modes

The order after processing is common-grid interpolation, optional analytical
normalization, then optional rigid alignment. Instrumental correction, if ever
validated in a future version, must be separate and consistent across modes.

A: original processed intensities, no analytical normalization/alignment.
B: normalization only. C: alignment only. D: normalization then alignment.
No mode is automatically preferred. All mode comparisons use identical supported
points and the original reference denominator. Margins equal to the configured
maximum shift are removed from the common support for all modes when alignment
is configured, preventing extrapolation and before/after domain changes.

Global alignment uses demeaned FFT cross-correlation on a uniform grid, bounded
by the configured ppm limit, followed by bounded normalized-correlation refinement
on the same supported fitting points for all shift candidates. The refinement
permits sub-grid shifts. Positive reported shift is added to the comparison ppm
coordinates: `y_aligned(p)=y(p−shift)`. Hz is shift times spectrometer frequency
in MHz. Estimates at the configured bound are flagged. Flat domains are undefined.
No baseline offset is fitted during amplitude scaling.

Local alignment estimates one rigid shift per complete user ROI, with surrounding
data up to the maximum shift. Each aligned ROI is a separate analytical segment.
Segments are not stitched into a continuous physical spectrum. Overlaps are
assigned once, in stored atomic-ROI order, for combined local analysis. Referencing,
grid interpolation, global alignment and local alignment remain separate operations.
Estimated shifts are observations, not uniquely attributable to pH.

## Replicates and metrics

Technical acquisitions are averaged within each preparation; preparation spectra
receive equal weights in a group mean. Spectrum-level transformations precede
both averages. Preparation-level transformations follow technical averaging.
Explicit group-level transformations affect group means only; individual and
within-preparation results remain original. Preparation variability envelopes are
omitted after group-only transformations rather than drawn on an inconsistent scale.

Unique within-group preparation pairs number `n(n−1)/2`. Min/max, arithmetic mean,
median and sample SD are descriptive; SD is undefined with fewer than two pairs.
Between-group primary metrics are calculated directly from group mean vectors.
The complete between-preparation pair set is a separate diagnostic.

Pearson is centered correlation; cosine is the normalized dot product.
`RMSE=sqrt(mean((y−x)²))`; `MAD=mean(abs(y−x))`; `MAD%=100 MAD/A_ref`.
`A_ref=max(x_ref)−min(x_ref)` on the designated original reference region is shared
by all pairs and modes. Historical aromatic policy uses the complete configured
aromatic reference range for aromatic-labelled subregions. Combined API uses the
range across the entire concatenated API union. Residuals are signed `y−x`.
Zero variance/norm/reference range is explicitly undefined, never replaced by epsilon.

Regional squared/absolute error contributions use nonoverlapping point assignments,
with percent of the evaluated union's total error. They do not identify impurities.
Local-similarity windows must fit entirely inside a selected supported domain.
PCA uses column mean centering, no autoscaling, and SVD. Clustering uses Euclidean
distance and average linkage on the selected mode/ROI vectors. Neither establishes
statistical evidence of product dissimilarity in small samples.

## Reproducibility and figures

Analysis fingerprints cover source arrays, processing, assignments, regions,
references and transformations. Upstream changes clear dependent GUI results;
late obsolete analyses are discarded. Export checks the fingerprint again.
Display-only visibility, colours and figure presets do not change calculations.
Portable ZIP projects use JSON and checksummed non-pickle NumPy arrays.

Matplotlib Figure/Agg renders full-resolution publication data independently of
Qt. Dimensions use millimetres/25.4, raster resolution is explicit, and no tight
bounding-box crop changes requested dimensions. SVG retains editable text; PDF
uses embedded TrueType fonts where the font permits it. Optional dense rasterization
is explicit. HTML/DOCX reports use exactly the same renderer. Figures cannot
change scientific arrays. Report PDF is not generated natively by this version.
