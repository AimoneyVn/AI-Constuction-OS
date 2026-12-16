Phạm vi hiện tại gồm thêm BOQ, sự kiện, chất lượng và đối chiếu thanh toán khi có dữ liệu dự án. Mô tả dưới đây áp dụng cho API thư viện cơ bản.

# Draft Excel export

Install openpyxl. Call export_xlsx(build_dossier(...), new_path) from src.modules.dossier_xlsx. Four sheets retain register, schedule, diary and documents. Decimal quantities are text to preserve precision; dates are Excel dates. Text is literal, not formulas. Unknown actuals remain blank. Existing files are not overwritten. Synthetic data only. Run python -m unittest discover -s tests; export test skips without openpyxl. Not an approved template or payment record.
