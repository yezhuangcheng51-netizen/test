"""Create dependency-light local files for MarkItDown smoke tests."""

from __future__ import annotations

import argparse
import json
import zipfile
from pathlib import Path


def write_docx(path: Path) -> None:
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(
            "[Content_Types].xml",
            """<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>""",
        )
        archive.writestr(
            "_rels/.rels",
            """<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>""",
        )
        archive.writestr(
            "word/document.xml",
            """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:body><w:p><w:r><w:t>Smoke Test Word document conversion.</w:t></w:r></w:p><w:sectPr/></w:body>
</w:document>""",
        )


def write_pptx(path: Path) -> None:
    from pptx import Presentation

    presentation = Presentation()
    slide = presentation.slides.add_slide(presentation.slide_layouts[1])
    slide.shapes.title.text = "Smoke Test"
    slide.placeholders[1].text = "PowerPoint conversion."
    presentation.save(path)


def write_pdf(path: Path) -> None:
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        b"<< /Length 55 >>\nstream\nBT /F1 18 Tf 72 720 Td (Smoke Test PDF conversion.) Tj ET\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    data = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(data))
        data.extend(f"{index} 0 obj\n".encode("ascii"))
        data.extend(obj)
        data.extend(b"\nendobj\n")
    xref = len(data)
    data.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    data.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        data.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    data.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode(
            "ascii"
        )
    )
    path.write_bytes(data)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()
    root = args.output or (Path(__file__).resolve().parents[2] / "03_data" / "samples" / "smoke_inputs")
    root = root.resolve()
    root.mkdir(parents=True, exist_ok=True)

    (root / "sample.html").write_text(
        "<html><body><h1>Smoke Test</h1><p>Markdown conversion.</p></body></html>",
        encoding="utf-8",
    )
    (root / "sample.csv").write_text("name,value\nalpha,1\nbeta,2\n", encoding="utf-8")
    (root / "sample.json").write_text(
        json.dumps({"title": "Smoke Test", "values": [1, 2]}, ensure_ascii=False),
        encoding="utf-8",
    )
    (root / "sample.xml").write_text(
        "<?xml version='1.0'?><document><title>Smoke Test</title></document>",
        encoding="utf-8",
    )

    from openpyxl import Workbook
    from PIL import Image, PngImagePlugin

    write_docx(root / "sample.docx")
    write_pptx(root / "sample.pptx")

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Data"
    sheet.append(["name", "value"])
    sheet.append(["alpha", 1])
    workbook.save(root / "sample.xlsx")

    png_info = PngImagePlugin.PngInfo()
    png_info.add_text("Title", "Smoke Test Image")
    image = Image.new("RGB", (240, 80), "white")
    image.save(root / "sample.png", pnginfo=png_info)

    write_pdf(root / "sample.pdf")

    with zipfile.ZipFile(root / "sample.zip", "w") as archive:
        archive.writestr("inside.txt", "Smoke Test ZIP content")

    print(root)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
