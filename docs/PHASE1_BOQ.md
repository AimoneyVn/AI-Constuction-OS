# Phase 1 BOQ import

Install openpyxl in the Python environment. Use read_xlsx(path) with a synthetic workbook whose active sheet has exactly these headers: code, description, unit, quantity, unit_price. Rows are validated as a batch; duplicate codes and invalid numeric values are rejected. Formula quantities and prices are not evaluated. No persistence, approval, or UI integration yet. Run python -m unittest discover -s tests. XLSX tests skip when openpyxl is absent.
