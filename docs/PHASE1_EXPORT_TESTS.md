Các bước đọc lại nội dung Word, Excel và PDF của phiên bản Alpha được thực hiện trong tests/browser.py, tests/test_alpha.py và tests/test_template_fields.py.

# Phase 1 export tests

Install with `python -m pip install -r requirements-phase1.txt`.
Run `python -m unittest discover -s tests -v` from repository root.
The dependency regression test fails if Word or Excel libraries are absent, preventing a green suite based solely on skipped export tests. CI must install these dependencies before running the suite. Synthetic data only; exported records are drafts.

GitHub Actions `tests.yml` installs `requirements-phase1.txt` before unittest discovery. CI must pass with export dependencies installed; a missing dependency is a failure.

XLSX regression coverage includes sparse rows across the four core sheets and serialization failure followed by retry. Existing exports must remain unchanged.

XLSX publication now stages in the destination directory, flushes and fsyncs the workbook, then creates the destination with an exclusive hard link. Regression tests cover fsync/link failure cleanup and two concurrent writers. Requires a filesystem supporting hard links; unsupported filesystems fail without a non-atomic fallback. Abrupt termination may leave a staging file; directory metadata is not fsynced, so power-loss durability is not guaranteed.

DOCX now uses the same staged, fsynced, exclusive hard-link publication strategy and filesystem limitations as XLSX. Regression tests simulate partial serialization, fsync and link failures, verify retry and cleanup, and check concurrent publication and preservation of existing bytes. All examples are synthetic drafts; no approval is implied.

DOCX rejects empty dossiers and mixed draft/non-draft documents without publishing a file. Regression coverage checks rejection, absence of temporary output, and successful retry with a synthetic draft.

XLSX rejects text exceeding 32767 UTF-16 code units before openpyxl can silently truncate it, including headers and joined lists. This conservative limit also covers supplementary Unicode characters. Tests cover rejection, historical file preservation and exact boundary roundtrip. Oversized data must be corrected or split explicitly by the caller; no automatic truncation.

XLSX writes string headers as literal text, just like string data cells. Regression coverage checks formula-like and error-like headers across all four sheets using synthetic values, preventing unintended formula evaluation or error-cell coercion.

XLSX rejects non-finite float and Decimal values before publication, to prevent numeric values from becoming blank cells or invalid quantity text. Regression coverage checks NaN, signaling Decimal NaN, both infinities, cell location, staging cleanup and historical file preservation.

Optional finance, events and quality sheets retain nested JSON and newline-separated string lists. Nested decimals are serialized as exact strings. Invalid nested numbers and oversized JSON are rejected with cell coordinates.
