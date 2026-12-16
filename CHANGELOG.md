# Changes

## 0.1.7 — 2026-12-16

- Preserve the intensity viewport by default in current-range stacked exports.
  Version 0.1.6 fitted Y to full peak heights, flattening small signals when tall
  peaks had deliberately been zoomed off-screen in the interactive spectrum.
- Translate and independently clip each spectrum's Y window with its offset;
  extend the aggregate axis only by these offsets. Clip rendering artists without
  altering numerical arrays, flattening peaks or joining across removed points.
- Base automatic spacing on the visible Y-window height. Add an explicit switch
  to restore full-amplitude fitting when desired; keep preview and file identical.
- Add regressions with a 6000-unit peak and a -2..40 intensity viewport; verify
  real six-spectrum WATERGATE exports privately without modifying the project.

## 0.1.6 — 2026-12-16

- Fix Export-tab stacked figures for Current view (zoom): honour the selected
  stack type, offset, visible individual spectra and panel layout in both preview
  and file export. Previously this range silently ignored the kind and offset.
- Preserve the active ppm viewport and fit the vertical axis to the stack.
  Zero offset selects an automatic spacing based on amplitudes inside the zoom.
  Rebuild from source arrays to avoid adding offsets twice to an existing stack.
- Keep the toolbar's literal current-view export independent. Retain processed
  versus A–D data provenance, optional baseline overlays and unchanged ROI metrics.
- Clarify current-view versus stacked export and disable analytical figure types
  that require a named ROI when the current ppm viewport is selected.

## 0.1.5 — 2026-12-16

- Add the default Current view (zoom) range next to named ROIs. Analytical plots
  now retain the complete supported spectrum, including points between ROIs.
- Preserve viewport limits when switching ranges and route publication preview
  and export to the frozen current-view scene when this range is selected.
- Reuse existing A–D transformations without refitting on zoom; keep numerical
  results scoped to the labelled analytical ROI. Local C/D alignment explicitly
  remains segmented and cannot masquerade as a continuous full-spectrum shift.

## 0.1.4 — 2026-12-16

- Export the current spectrum view on a white publication canvas, including only
  displayed curves and preserving zoom, colours, offsets, optional baseline
  overlays, ROI annotations, uncertainty bands and residuals. Full-resolution
  data are frozen before background export; processed views require no A–D run.
- Add processed-spectrum stacking with a suggested, adjustable display offset.
- Independently toggle ROI regions and labels; remember visibility preferences.
- Add current-view size, DPI, typography and legend controls, with PNG/TIFF/SVG/PDF
  output. Keep analytical A–D export as a separate workflow.

## 0.1.3 — 2026-12-11

- Public GitHub documentation with synthetic-only screenshots, MIT licensing,
  and a source-only online-install RAR that excludes experimental data/projects.
- Distinct purple/dashed baseline masks, cyan/solid ROI and red exclusion regions.
- Independent display switches for baseline masks and the pre-correction spectrum,
  both off by default, with remembered preferences. Baseline selection reveals
  masks; visibility never changes correction settings or numerical results.

## 0.1.2 — 2026-12-11

- Use existing system Python 3.12 x64 and download dependencies on first launch.
- Remove bundled Python, installer, wheelhouse and the local-Python installation path.
- Retain the complete six-spectrum project, embedded FIDs, relative JDF backups,
  Polish instructions and single-file launch/setup.

## 0.1.1 — 2026-12-11

- Separate baseline-mask source from destination selection; copy the same masks
  to all spectra while preserving individual processing and fitting each baseline.
- Preserve existing destination masks when source masks are empty; batch operations
  commit atomically, respect the selected group and preserve tree selection.
- Visible toolbar hover/pressed states, explicit baseline/reference tools, vertical
  reference cursor with ppm, and full-range restoration on zoom double-click.
- Portable deployment project with six WATERGATE preparations, embedded FIDs and
  optional relative JDF backups; installation-local settings/default project.
- Bundled Python installer and pinned wheelhouse for offline preparation; Polish
  HTML/Markdown manual and relocation verification tooling.
