<p align="center">
  <img src="docs/readme-headers/midnight-indigo-assets/01-command-deck.svg" alt="MBAuto — Product work, in control" width="100%" />
</p>

# MBAuto

MBAuto is a local-first desktop automation suite for product catalog preparation, optional
AI-assisted drafting, Excel workflows, marking-data preparation, and QR/DataMatrix document
indexing.

The public edition is a clean-room showcase. It contains synthetic examples only, stores runtime
data outside the checkout, and does not include customer workbooks, production rules, credentials,
or private source history.

## Modules

| Workspace | What it does |
| --- | --- |
| AI Catalog Builder | Expands editable product cards and size quantities into a structured Excel catalog; AI drafting is optional. |
| Marking Data Preparation | Normalizes AI or 1C-shaped spreadsheet rows and resolves a synthetic classification reference. |
| Product Summary | Calculates total quantity and value from a workbook. |
| QR / DataMatrix Documents | Renders user-selected PDFs locally, decodes QR/DataMatrix symbols into a migrated SQLite index, and searches article, GTIN, and serial fields. |
| Settings and exports | Configures an OpenAI-compatible provider and export directory without tracking runtime state. |

The application also includes local-only IP-table and notes workspaces. Their data never belongs in
the repository.

## Architecture

```text
PySide6 screens
      │
      ▼
application use cases ─────► domain models
      │
      ▼
infrastructure adapters (Excel, AI HTTP, SQLite, local settings)
      │
      ▼
user-selected files and platform user-data directory
```

Dependencies point inward: GUI code calls application APIs, while filesystem, workbook, network,
and SQLite details stay behind infrastructure adapters. See
[Architecture](docs/architecture.md) for the module map and data flows.

## Screenshots

The desktop UI exposes all seven workspaces from one navigation rail.

<p align="center">
  <img src="docs/screenshots/presentation-v2/interface-1.png" alt="MBAuto main workspace" width="92%" />
</p>

<p align="center">
  <img src="docs/screenshots/presentation-v2/ai-cards.png" alt="MBAuto AI catalog cards workspace" width="48%" />
  <img src="docs/screenshots/presentation-v2/settings.png" alt="MBAuto settings workspace" width="48%" />
</p>

See the [MBAuto version 2.0 presentation](docs/presentation/MBAuto-version-2-public-v2.pdf) for
the complete UI overview and feature summary.

## Quick start

Requirements: Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/pelehatyjvadim0/MBAuto.git mbauto
cd mbauto
uv sync --frozen --all-groups
uv run mbauto
```

On a headless Linux runner, set `QT_QPA_PLATFORM=offscreen` before starting GUI smoke tests. The
quality workflow sets this variable for its Ubuntu job.

## Example workflows

- Use `tests/fixtures/synthetic_tnved_reference.xlsx` as the marking reference. It contains generic
  demo rows and classification codes only.
- Enter a card such as article `DEMO-01` with sizes `S:2,M:1`, then export it from AI Catalog
  Builder. The workbook is written with XlsxWriter.
- Open an exported workbook in Product Summary to calculate quantity and total value. Workbook
  reads use Calamine.
- Select a local folder in QR / DataMatrix Documents, then choose **Index selected folder**. MBAuto
  renders only PDFs under that folder with PyMuPDF and uses zxing-cpp to decode QR and DataMatrix
  symbols. Per-file decode failures remain visible, while successfully decoded files are still
  added to the local index.

Generated workbooks, PDFs, databases, settings, notes, and IP-table rows are ignored and must remain
local.

## AI provider configuration

AI drafting is optional. MBAuto fails locally before a network call when no key is configured.
Prefer an environment variable:

```bash
export MBAUTO_AI_API_KEY="your-provider-key"
uv run mbauto
```

Provider, model, and base URL defaults are shown in `settings.example.json`. The key is never
included there. Settings entered in the UI are written to the platform user-data directory, which
can be overridden with `MBAUTO_DATA_DIR`. Only submit product text that you are permitted to send to
the configured provider.

## Privacy and limitations

- The repository contains no production API keys, customer documents, product photography, or
  private-history commits.
- Runtime data is local to the current user and is not encrypted by MBAuto; use normal operating
  system account and disk protections.
- The marking reference is synthetic and is not regulatory advice.
- The QR workflow reads QR and DataMatrix symbols visible in rendered PDF pages. It provides local
  extraction and search, not OCR, authenticity, or compliance validation.
- The AI adapter speaks an OpenAI-compatible chat-completions API; provider behavior and data policy
  remain the user's responsibility.

See [Privacy and public boundary](docs/privacy.md) before adding examples or publishing a release.

## Windows build

Published GitHub releases trigger `.github/workflows/release-windows.yml`. The workflow repeats lint,
type, test, and full-history boundary checks, creates a one-directory PyInstaller bundle, builds an
Inno Setup installer, uploads the workflow artifact, and attaches it to that release. Build outputs
are never committed.

For a local Windows build:

```powershell
uv sync --frozen --all-groups
uv run --with pyinstaller pyinstaller --noconfirm --clean MBAuto.spec
& "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer\MBAuto.iss
```

## Testing

```bash
uv run ruff check .
uv run pyright
uv run pytest -q
uv run python scripts/check_public_boundary.py --history
```

The boundary test rejects legacy/private paths and non-synthetic office documents. The history scan
also rejects private key material, common API/access-token forms, credential-bearing database URLs,
and absolute user-home paths without printing matched values.

## License

MBAuto is available under the [MIT License](LICENSE).
