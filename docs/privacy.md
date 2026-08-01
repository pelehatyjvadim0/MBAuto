# Privacy and public boundary

This repository is a clean public implementation, not an export of a production checkout. Its Git
history starts at one root commit assembled from reviewed paths.

## Data that must not be committed

- API keys, access tokens, private keys, passwords, or credential-bearing URLs;
- runtime `settings.json`, `.env`, SQLite indexes, notes, IP tables, logs, or generated exports;
- customer spreadsheets, PDFs, images, product identifiers, counterparty names, or personal data;
- absolute workstation paths or files copied from a private source tree;
- build outputs and Windows installers.

Synthetic fixtures must be minimal, plainly labeled, and reviewed before they are allowlisted. The
single current office-document exception is
`tests/fixtures/synthetic_tnved_reference.xlsx`.

## Runtime behavior

MBAuto stores local state in the current user's application-data directory. Set `MBAUTO_DATA_DIR` to
choose a different location. This separation prevents ordinary application use from modifying the
checkout, but the local files are not encrypted by MBAuto.

The AI workflow makes no request without a configured key. When enabled, product text is sent to the
configured OpenAI-compatible endpoint. Users are responsible for provider terms, permissions, and
data-retention choices.

PDF indexing is limited to the directory selected by the user. The local index contains extracted
document fields and paths, so it should receive the same access protection as the source PDFs.

## Required publication checks

Run all checks before a release:

```bash
uv run ruff check .
uv run pyright
uv run pytest -q
uv run python scripts/check_public_boundary.py --history
```

The boundary checker scans every reachable commit. It reports only the path and violation category,
not the matched value. A failed scan blocks CI and the Windows release workflow.
