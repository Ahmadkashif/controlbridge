"""Read the cells of an .xlsx file with the standard library."""
import re
import xml.etree.ElementTree as ET
import zipfile

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def sheets(path):
    z = zipfile.ZipFile(path)
    text = lambda e: "".join(t.text or "" for t in e.iter(f"{{{NS['m']}}}t"))
    shared = [text(s) for s in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", NS)] if "xl/sharedStrings.xml" in z.namelist() else []
    names = [s.get("name") for s in ET.fromstring(z.read("xl/workbook.xml")).iter(f"{{{NS['m']}}}sheet")]
    out = {}
    for n, name in enumerate(names, 1):
        rows = []
        for r in ET.fromstring(z.read(f"xl/worksheets/sheet{n}.xml")).iter(f"{{{NS['m']}}}row"):
            row = {}
            for c in r.findall("m:c", NS):
                v = c.find("m:v", NS)
                s = shared[int(v.text)] if c.get("t") == "s" and v is not None else text(c) if c.get("t") == "inlineStr" else v.text if v is not None else ""
                if s:
                    row[re.match("[A-Z]+", c.get("r"))[0]] = s
            rows.append(row)
        out[name] = rows
    return out
