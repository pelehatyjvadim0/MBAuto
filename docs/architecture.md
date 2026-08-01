# Architecture

MBAuto uses a `src` package and separates desktop presentation from reusable workflow logic. The
application has one entrypoint, `mbauto.__main__:main`, which creates the PySide6 application and
main window.

## Dependency direction

```text
src/mbauto/gui
        │ calls
        ▼
src/mbauto/application
        │ uses                         pure records and validation
        ├────────────────────────────────────────► src/mbauto/domain
        │
        └── coordinates adapters ────────────────► src/mbauto/infrastructure
```

- `domain` owns catalog, marking, and document records and validation rules. It does not import Qt,
  pandas I/O, HTTP, or SQLite adapters.
- `application` owns catalog expansion, marking normalization/preparation, workbook summary, and
  document-indexing use cases.
- `infrastructure` owns explicit Calamine/XlsxWriter workbook access, the OpenAI-compatible HTTP
  adapter, versioned SQLite storage, and local runtime persistence.
- `gui` owns screens, navigation, and presentation. Screens call the application APIs rather than
  recreating their rules.

## Data flows

### Catalog and summary

The user edits a card in the catalog workspace. The catalog use case validates the card and expands
each size/quantity pair into rows. The Excel adapter writes those rows with XlsxWriter. Summary reads
a user-selected workbook with Calamine and computes quantity and value without changing the source.

### Marking preparation

The normalization use case maps either canonical AI columns or a user-selected 1C-style mapping to
the public Russian-column schema. Preparation then resolves the primary material against the
provided reference. The tracked reference is deliberately synthetic and does not represent a
production or regulatory ruleset.

### Document index

The user selects a directory in the document workspace and starts indexing. The GUI calls the
`index_documents` use case, which considers only PDFs within that resolved directory. The PDF
adapter renders pages with PyMuPDF and decodes QR/DataMatrix symbols with zxing-cpp; the application
then passes decoded records to SQLite. `open_index` creates the local data directory when needed and
runs an idempotent transaction-backed schema migration before search or indexing. Decode errors are
returned per file, so one unreadable PDF does not discard successful files.

### Settings and local workspaces

Settings, notes, the IP table, and the QR index are stored under the platform user-data directory.
Exports are written to paths selected by the user; the optional default export-directory setting is
stored with the settings. `MBAUTO_DATA_DIR` provides a test and deployment override. No runtime path
depends on the repository root.

## Release boundary

Both continuous integration workflows run linting, type checks, tests, and the repository-boundary
scanner. The Windows release job runs only for a published release or an explicit manual build and
never commits its PyInstaller or Inno Setup outputs.
