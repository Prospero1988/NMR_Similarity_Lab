# Changes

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
