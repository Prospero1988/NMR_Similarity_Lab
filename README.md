# NMR Similarity Lab

Windows desktop workstation for processing and diagnostic comparison of conventional
complex JEOL 1D NMR FIDs. Version **0.1.1**. Polish and English interface; scientific
reports in English. Standalone: DOSY Lab and qNMR Lab are not required at runtime.

## Uruchomienie

Uruchom **Start_NMR_Similarity_Lab.bat**. Ten jeden plik przygotowuje lokalnego
Pythona 3.12 x64, jeśli jest potrzebny, instaluje przypięte biblioteki w `.venv`
i uruchamia aplikację. Paczka deploymentowa zawiera instalator i biblioteki
do przygotowania offline. Sam checkout Git bez tych zasobów wymaga Internetu. Instalator
Pythona jest sprawdzany podpisem Python Software Foundation. Systemowy Python
nie jest zastępowany. Kolejne uruchomienia działają z przygotowanego środowiska.

W paczce deploymentowej automatycznie otwiera się projekt sześciu widm WATERGATE,
z osadzonymi FID-ami oraz lokalną kopią JDF. Nie wymaga pierwotnego dysku sieciowego.
Instrukcja po polsku: **INSTRUKCJA_PL.html**. Otwórz projekt `.nsl` lub zaimportuj folder WATERGATE. Program pamięta ostatni
projekt. Przycisk **Przykład syntetyczny** pozwala prześledzić znane różnice
amplitudy, przesunięcia i dodatkowy słaby sygnał. **Oblicz A–D** uruchamia analizę.
Prywatne dane i projekty nie są częścią repozytorium.

## Capabilities

- JDF import, metadata comparison, immutable raw FIDs, recorded processing and FFT size.
- Apodisation, digital-filter delay model, interactive PH0/PH1/pivot, explicit baseline
  masks, polynomial subtraction, referencing, batch processing and undo/redo.
- Inherited solvent-tail correction, off by default; WATERGATE suitability requires assessment.
- Separate baseline mask source; apply the same masks/settings to all spectra while
  independently fitting each baseline and preserving individual phase/referencing.
- Hierarchical groups, conditions, concentrations, products, batches, independent
  preparations and technical acquisitions. Two-stage means give each preparation equal weight.
- Reference-grid interpolation over supported intersection; global and regional round-trip errors.
- Editable Semaglutide ROIs, exclusions, combined point unions, Pearson, cosine, RMSE,
  MAD and fixed-reference MAD%, pairwise results, group means and interactive matrices.
- A original, B normalized, C rigidly aligned and D normalized then aligned. Maximum,
  L2, absolute area, signed ROI integral, qualified TSP, no-intercept least squares
  and exploratory PQN. Explicit spectrum, preparation and diagnostic group levels.
- Residuals, preparation SD/min–max, local similarity, bounded rigid global/local ROI
  shifts, error contributions, exploratory PCA and hierarchical clustering.
- Independent publication PNG/TIFF/SVG/PDF rendering with preview, dimensions, DPI,
  typography, colours, offsets, axis limits, presets, multiple panels and batch export.
- Portable `.nsl` projects with embedded arrays, SHA256 checks and no pickle;
  configuration JSON, metrics CSV/XLSX, spectra CSV and HTML/DOCX reports.

## Scientific status

Diagnostic software does not establish equivalence or regulatory acceptance.
No acceptance thresholds or automatic best-mode selection are supplied.
JEOL receiver gain conversion and acquisition-side compensation are unverified;
instrumental correction is unavailable. The software applies neither gain division
nor scan-count division. Analytical normalization is a separate, explicit operation.

Initial FFT size **262144** is provisional and recorded exactly; it does not resolve
the historical phrase **268K**. Baseline degree defaults to five, but subtraction
remains off until signal-free masks are selected. Referencing to TSP is explicit.
The editable initial coarse PH0/filter-delay seeds are recorded per spectrum.
Experimental integration is separate from validation of phase, referencing,
WATERGATE artefact correction and laboratory conclusions. Review spectra, ROI
applicability and QC before interpreting results.

## Verification

```powershell
.\Start_NMR_Similarity_Lab.bat -PrepareOnly
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Real data remain local. `tools/validate_experimental.py DATA_ROOT --groups GROUP_A
GROUP_B --independent --reports` runs an integration check after independence has
been confirmed. Outputs go to ignored `validation/local` and `projects` folders.

Read [Polish manual](docs/USER_MANUAL_PL.md), [Scientific methods](docs/METHODS.md),
[Validation](docs/VALIDATION.md), [Architecture/source audit](docs/ARCHITECTURE.md)
and [Attribution](THIRD_PARTY.md).

MIT © 2026 Prospero1988. No GitHub remote is configured by this initial delivery.
