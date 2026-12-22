"""Extract physical PDF coordinates in drawing order. No automatic chart labels."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path

import pymupdf as pdf


def extract(source, page_number, dest):
    with pdf.open(source) as doc:
        if not 1 <= page_number <= len(doc):
            raise ValueError("Use a 1-based physical page number")
        page = doc[page_number - 1]
        if page.rotation:
            raise ValueError("Normalize page rotation on a working copy first")
        dest.mkdir(parents=True, exist_ok=False)
        page.get_pixmap(matrix=pdf.Matrix(3, 3), annots=False).save(dest / "page.png")
        meta = dict(pdf_sha256=sha256(source.read_bytes()).hexdigest(),
                    page=page_number, rect=list(page.rect), scale=3,
                    pymupdf=pdf.VersionBind, paths=[], images=[])
        with (dest / "points.csv").open("w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["path", "segment", "index", "kind", "x", "y"])
            for i, path in enumerate(page.get_drawings()):
                rect = path["rect"]
                kinds = [item[0] for item in path["items"]]
                meta["paths"].append(dict(path=i, seq=path.get("seqno"),
                    rect=list(rect), stroke=path.get("color"), fill=path.get("fill"),
                    width=path.get("width"), ops=len(kinds), types=sorted(set(kinds))))
                # A centre is a candidate for one isolated, symmetric marker only.
                if rect.width > 0 and rect.height > 0:
                    writer.writerow([i, -1, 0, "bbox", *((rect.tl + rect.br) / 2)])
                previous = None
                segment = -1
                for item in path["items"]:
                    if item[0] != "l":
                        previous = None
                        continue
                    start, end = item[1:3]
                    if previous != start:
                        segment += 1
                        index = 0
                        writer.writerow([i, segment, index, "line", *start])
                    index += 1
                    writer.writerow([i, segment, index, "line", *end])
                    previous = end
        for info in page.get_image_info(xrefs=True):
            xref = info["xref"]
            item = dict(xref=xref, rect=list(info["bbox"]), transform=list(info["transform"]))
            if xref:
                raw = doc.xref_stream_raw(xref)
                item["stream_sha256"] = sha256(raw).hexdigest()
                item["smask"] = doc.xref_get_key(xref, "SMask")
            meta["images"].append(item)
        (dest / "objects.json").write_text(json.dumps(meta, indent=2))
        with (dest / "words.csv").open("w", encoding="utf-8", newline="") as f:
            csv.writer(f).writerows(page.get_text("words"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("page", type=int)
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    extract(args.pdf, args.page, args.dest)
