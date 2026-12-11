"""Verify the four generated artefacts for each CAD example, independent of timings.

Run with the benchmark's Python and Poppler's pdftoppm on PATH:
    python compare_outputs.py baseline candidate
Both arguments name repository snapshots. Output is JSON; a mismatch exits 1.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile

import numpy as np
from PIL import Image
from pypdf import PdfReader


PARTS = (("skf-30206", "audit.json"), ("textbook-bearing-detail", "textbook-audit.json"))
HEADER_META = {
    b"$TDCREATE": 40, b"$TDUCREATE": 40, b"$TDUPDATE": 40, b"$TDUUPDATE": 40,
    b"$FINGERPRINTGUID": 2, b"$VERSIONGUID": 2,
}
STAMP_KEYS = {b"CREATED_BY_EZDXF", b"WRITTEN_BY_EZDXF"}
STAMP_FORMAT = re.compile(rb"(\S+ @ )\d{4}-\d{2}-\d{2}T[\d:.+-]+(?:Z)?")
GUID = re.compile(rb"\{[\da-fA-F]{8}(?:-[\da-fA-F]{4}){3}-[\da-fA-F]{12}\}")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def dxf_comparison(path):
    data = path.read_bytes()
    lines = data.splitlines(keepends=True)
    if len(lines) % 2:
        raise ValueError(f"Uneven DXF group/value pairs: {path}")
    tags = [(int(lines[i]), lines[i+1].rstrip(b"\r\n")) for i in range(0, len(lines), 2)]
    stamps = {}
    for i, (code, value) in enumerate(tags[:-1]):
        if code == 3 and value in STAMP_KEYS and tags[i+1][0] in (350, 360):
            stamps[tags[i+1][1]] = value

    section, record, handle = b"", b"", b""
    fields = {}
    for i, (code, value) in enumerate(tags):
        key, replacement = None, None
        if code == 0:
            record, handle = value, b""
            if value == b"ENDSEC":
                section = b""
        if code == 2 and record == b"SECTION" and tags[i-1] == (0, b"SECTION"):
            section = value
        if code == 5:
            handle = value
        if section == b"HEADER" and tags[i-1][0] == 9:
            var = tags[i-1][1]
            if HEADER_META.get(var) == code:
                if code == 2 and not GUID.fullmatch(value):
                    raise ValueError(f"Unexpected GUID value in {var!r}")
                if code == 40:
                    float(value)
                key, replacement = var, b"<volatile>"
        if section == b"OBJECTS" and record == b"DICTIONARYVAR" and code == 1 and handle in stamps:
            match = STAMP_FORMAT.fullmatch(value)
            if not match:
                raise ValueError(f"Unexpected ezdxf version/timestamp: {value!r}")
            key, replacement = stamps[handle], match.group(1) + b"<timestamp>"
        if key:
            name = key.decode("ascii")
            if name in fields:
                raise ValueError(f"Duplicated metadata field {name} in {path}")
            fields[name] = value.decode("ascii")
            lines[2*i+1] = replacement + lines[2*i+1][len(value):]
    return sha(data), sha(b"".join(lines)), fields


def images(first, second):
    with Image.open(first) as a, Image.open(second) as b:
        if a.size != b.size:
            return {"equal": False, "sizes": [a.size, b.size]}
        a, b = np.asarray(a.convert("RGBA")), np.asarray(b.convert("RGBA"))
    count = int(np.count_nonzero(np.any(a != b, axis=2)))
    return {"equal": count == 0, "size": [a.shape[1], a.shape[0]], "different_pixels": count}


def pdf_vector_bytes(path, reader):
    data = path.read_bytes()
    raw_date = reader.metadata.get("/CreationDate") if reader.metadata else None
    if not raw_date:
        return data
    ref = reader.trailer.raw_get("/Info")
    obj = re.search(rb"(?m)^" + str(ref.idnum).encode() + b" " + str(ref.generation).encode()
                    + rb" obj\b.*?\bendobj\b", data, re.S)
    if not obj:
        return data
    old = b"/CreationDate (" + str(raw_date).encode("ascii") + b")"
    # The benchmark sets SOURCE_DATE_EPOCH, so the PDF normally matches byte for byte.
    # For other runs mask only the actual value inside its Info dictionary.
    return data[:obj.start()] + obj.group().replace(old, b"/CreationDate (<date>)", 1) + data[obj.end():]


def pdf_comparison(paths, dpi):
    readers = [PdfReader(path) for path in paths]
    def boxes(page):
        keys = ("mediabox", "cropbox", "trimbox", "bleedbox", "artbox")
        return {key: list(map(str, getattr(page, key))) for key in keys} | {
            "rotation": page.rotation, "user_unit": str(page.user_unit)
        }
    geometry = [[boxes(page) for page in reader.pages] for reader in readers]
    raw_same = paths[0].read_bytes() == paths[1].read_bytes()
    vectors = [sha(pdf_vector_bytes(p, r)) for p, r in zip(paths, readers)]
    raster = []
    if len(geometry[0]) == len(geometry[1]):
        with tempfile.TemporaryDirectory() as tmp:
            for number in range(1, len(geometry[0])+1):
                pages = []
                for i, path in enumerate(paths):
                    stem = Path(tmp) / str(i)
                    subprocess.run(["pdftoppm", "-r", str(dpi), "-png", "-singlefile",
                                    "-f", str(number), "-l", str(number), str(path), str(stem)],
                                   capture_output=True, check=True)
                    pages.append(stem.with_suffix(".png"))
                raster.append(images(*pages))
    return {"equal": vectors[0] == vectors[1] and geometry[0] == geometry[1] and
            len(raster) == len(geometry[0]) and all(r["equal"] for r in raster),
            "file_bytes_equal": raw_same, "bytes_equal_except_creation_date": vectors[0] == vectors[1],
            "box_geometry_equal": geometry[0] == geometry[1], "pages": [len(g) for g in geometry],
            "raster_dpi": dpi, "page_pixels": raster}


def compare(dirs, part, audit, dpi):
    a, b = [d / f"{part}.dxf" for d in dirs]
    raw1, norm1, fields1 = dxf_comparison(a)
    raw2, norm2, fields2 = dxf_comparison(b)
    changes = {k: [fields1.get(k), fields2.get(k)] for k in fields1.keys() | fields2.keys()
               if fields1.get(k) != fields2.get(k)}
    reports = [json.loads((d / audit).read_text(encoding="utf-8")) for d in dirs]
    return {"DXF": {"equal": norm1 == norm2, "raw_bytes_equal": raw1 == raw2,
                    "normalized_sha256": [norm1, norm2], "changed_metadata": changes},
            "PNG": images(*(d / f"{part}.png" for d in dirs)),
            "PDF": pdf_comparison([d / f"{part}.pdf" for d in dirs], dpi),
            "audit_JSON": {"equal": json.dumps(reports[0], sort_keys=True) == json.dumps(reports[1], sort_keys=True)}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--dpi", type=int, default=200)
    args = parser.parse_args()
    dirs = [p / "examples" / "bearing-profiles" for p in [args.original, args.candidate]]
    comparison = {part: compare(dirs, part, audit, args.dpi) for part, audit in PARTS}
    print(json.dumps(comparison, ensure_ascii=False, indent=2))
    return int(not all(item["equal"] for result in comparison.values() for item in result.values()))


if __name__ == "__main__":
    raise SystemExit(main())
