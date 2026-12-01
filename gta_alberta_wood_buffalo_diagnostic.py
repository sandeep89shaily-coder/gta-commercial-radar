"""Offline Wood Buffalo workbook schema diagnostic. No network or record export."""
import argparse
import json
from pathlib import Path
from collections import Counter
from zipfile import ZipFile
from xml.etree import ElementTree as ET

NS = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
MAX_UNCOMPRESSED = 100 * 1024 * 1024

def inspect(path):
    with ZipFile(path) as archive:
        entries = archive.infolist()
        if sum(x.file_size for x in entries) > MAX_UNCOMPRESSED:
            raise ValueError("Workbook exceeds diagnostic size limit")
        workbook = ET.fromstring(archive.read("xl/workbook.xml"))
        relationships = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        targets = {r.attrib["Id"]: r.attrib["Target"] for r in relationships
                   if r.attrib.get("TargetMode") != "External"}
        result = []
        for sheet in workbook.findall("s:sheets/s:sheet", NS):
            rid = sheet.attrib["{" + NS["r"] + "}id"]
            target = targets[rid]
            target = target.lstrip("/") if target.startswith("/") else "xl/" + target
            if not target.startswith("xl/worksheets/") or ".." in target.split("/"):
                raise ValueError("Unexpected worksheet target")
            counts = Counter()
            first = []
            rows = 0
            with archive.open(target) as stream:
                for _, node in ET.iterparse(stream, events=("end",)):
                    if node.tag != "{" + NS["s"] + "}row":
                        continue
                    cells = node.findall("s:c", NS)
                    if cells:
                        rows += 1
                        counts.update(c.attrib.get("t", "n") for c in cells)
                        if rows == 1:
                            first = [c.attrib.get("r", "") for c in cells]
                    node.clear()
            result.append({"sheet": sheet.attrib["name"], "nonempty_row_elements": rows,
                           "first_row_cell_references": first, "cell_type_counts": dict(counts)})
        return {"status": "SCHEMA_ONLY", "sheets": result,
                "source": "https://www.rmwb.ca/business-development-and-building/permit-data-and-analytics/",
                "publication": False, "record_collection": False}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("workbook", type=Path, help="Locally obtained workbook, only where use is authorized")
    args = p.parse_args()
    print(json.dumps(inspect(args.workbook), indent=2))
if __name__ == "__main__":
    main()
