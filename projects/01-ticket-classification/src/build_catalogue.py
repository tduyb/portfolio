"""Chuyển sheet Catalogue-VN của file "GROUP - IT Service Catalogue.xlsx" thành catalogue_vn.json.

Chạy trên máy có openpyxl (pip install openpyxl), mỗi khi catalogue thay đổi:

    python build_catalogue.py "GROUP - IT Service Catalogue.xlsx"

Sau đó chạy lại test_classifier.py để biết rule nào bị lệch so với catalogue mới.
"""
import json
import sys
from pathlib import Path

import openpyxl

SHEET = "Catalogue-VN"
COLUMNS = {
    "No.": "no",
    "Service name": "service_name",
    "Main responsible": "main_responsible",
    "Application name": "application_name",
    "Business Entity": "business_entity",
    "Request Type": "request_type",
    "Ticket Type": "ticket_type",
    "Cadence": "cadence",
    "SLA": "sla",
}


def clean(value):
    if value is None:
        return None
    text = " ".join(str(value).split())
    return text or None


def build(xlsx_path):
    workbook = openpyxl.load_workbook(xlsx_path, data_only=True)
    sheet = workbook[SHEET]
    rows = list(sheet.iter_rows(values_only=True))

    header_index = next(
        i for i, row in enumerate(rows)
        if row and clean(row[0]) == "No." and clean(row[1]) == "Service name"
    )
    header = [clean(c) for c in rows[header_index]]
    positions = {key: header.index(label) for label, key in COLUMNS.items()}

    entries = []
    for row in rows[header_index + 1:]:
        number = clean(row[positions["no"]])
        if not number or not number.isdigit():
            continue
        entry = {key: clean(row[pos]) for key, pos in positions.items()}
        entry["no"] = int(number)
        entries.append(entry)
    return entries


def main():
    if len(sys.argv) < 2:
        sys.exit('Cách dùng: python build_catalogue.py "GROUP - IT Service Catalogue.xlsx"')
    entries = build(sys.argv[1])
    output = Path(__file__).with_name("catalogue_vn.json")
    output.write_text(json.dumps(entries, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Đã ghi {len(entries)} dòng vào {output}")


if __name__ == "__main__":
    main()
