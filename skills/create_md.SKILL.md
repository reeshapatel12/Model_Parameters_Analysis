# Folder Documentation Skill

When adding a folder to this repository, document it so a person can understand its purpose and contents without having to inspect every file first.

## When to Use

Use this guidance whenever you create a new folder, including folders created as part of a larger feature or refactor.

## Procedure

1. Inspect the new folder and its files. Read enough of the relevant files and their callers or references to describe their actual purpose; do not infer behavior from filenames alone.
2. Add a `README.md` inside the new folder. If the project already uses a different documentation convention for that area, follow that convention instead.
3. Explain the folder's purpose, what it contains, and how its contents fit into the surrounding project. Include relevant usage, data flow, or relationships between files when they help a reader understand the folder.
4. For each script, document its inputs/sources and outputs in separate bulleted lists. Hyperlink local input and output files using paths relative to the folder's `README.md`; hyperlink external sources to their relevant URLs. Name the specific fields or information taken from each source and the specific files written. If a script has no file inputs or outputs because it is a helper or in-memory module, say so explicitly and list its relevant module dependencies or returned data instead.
5. Include a complete inventory of every file in the folder, including files in nested subfolders. Use paths relative to the folder's `README.md`, and make every path a working Markdown link. Include the `README.md` itself in the inventory as a self-link.
6. For each inventory entry, give a concise, accurate explanation of what the file is for. Group entries by subfolder when that makes a long inventory easier to scan.
7. For every input or output `.csv` documented by the folder README that GitHub does not render as a table in its file view, add a small representative Markdown sample table to that README. This applies to CSV inputs located elsewhere in the repository as well as outputs in the documented folder. Link each full CSV as the canonical source, include every column from the CSV header in the sample table, and preserve each sampled cell value without shortening or replacing it with an ellipsis. Choose one or a few representative rows and label the table as an excerpt; do not duplicate the full dataset or imply the sample is complete.
8. Verify GitHub's file view for each documented input and output CSV instead of relying on file size alone. For every CSV that GitHub does not render as a table, confirm that the README includes a linked Markdown sample table. Verify that each source and output list matches the code, every listed folder file exists, and every local link resolves to its intended target. For generated outputs that are not committed or present in the checkout, link to their expected repository-relative paths and identify them as generated outputs. Update the inventory if files are added, removed, or moved in the same change.

## Writing Guidelines

- Write for a human reader: use clear language, short sections, and specific descriptions.
- Prefer explaining why a file exists and how it is used over restating its filename or listing its declarations.
- Be factual. If a file's role or behavior is unclear, inspect its implementation or ask rather than guessing.
- Keep the documentation proportionate to the folder. Avoid duplicating lengthy source material or documenting unrelated parts of the repository.
- Do not omit files because they seem secondary; include relevant source, configuration, data, tests, and nested-folder files in the inventory.

## Suggested README Structure

```markdown
# Folder Name

## Purpose

Describe the folder's responsibility and place in the project.

## Contents

Explain the important components and how they relate.

## Files

- [`README.md`](./README.md) — Explains this folder and inventories its files.
- [`example.py`](./example.py) — Describe its specific role.
- [`subfolder/example.json`](./subfolder/example.json) — Describe its specific role.

## Script Inputs and Outputs

### [`example.py`](./example.py)

Describe the script's purpose.

**Sources (inputs)**

- [`../data/input.csv`](../data/input.csv) — Input data used by the script.
- [External service](https://example.com/) — Information retrieved from this source.

**Outputs**

- [`../data/output.csv`](../data/output.csv) — Generated result.
- [`../data/run_audit.json`](../data/run_audit.json) — Run status and provenance.
```
