"""A completely offline example. Generates artificial data only."""
from pathlib import Path
import io
import struct
import tempfile
import zlib

from docx import Document
from docx.shared import Cm
from dwi import batch, render, bundle


def sample_chart():
    """Small synthetic PNG bar chart for the test fixture, no external assets."""
    def chunk(name, data):
        return (struct.pack(">I", len(data)) + name + data
                + struct.pack(">I", zlib.crc32(name + data)))
    w, h = 720, 250
    values = [32, 40, 74, 56, 31, 42, 64, 37, 51, 49, 72, 41]
    rows = bytearray()
    for y in range(h):
        rows.append(0)
        for x in range(w):
            col, offset = divmod(x, 60)
            if 10 <= offset < 50 and 225-values[col]*2 <= y < 225:
                rows.extend((32, 96, 118))
            elif y in (25, 75, 125, 175, 225):
                rows.extend((180, 190, 195))
            else:
                rows.extend((250, 251, 252))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def fixture(dest):
    doc = Document()
    doc.add_heading("示例园区 · 主机监控", 1)
    doc.add_paragraph("演示数据。十二次采样中，第三次处理器使用率最高，达到 74%。")
    table = doc.add_table(rows=2, cols=2)
    for row, values in zip(table.rows, [("对象", "采样次数"), ("示例主机 A", "12")]):
        for c, value in zip(row.cells, values):
            c.text = value
    image = sample_chart()
    doc.add_picture(io.BytesIO(image), width=Cm(14))
    doc.add_heading("交接记录", 2)
    doc.add_paragraph("值班记录引用同一张图，原件只保存一次。")
    doc.add_picture(io.BytesIO(image), width=Cm(14))
    doc.save(dest)


def demo():
    folder = Path("demo")
    folder.mkdir(exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="run-", dir=folder))
    fixture(root / "sample.docx")
    data = root / "data"
    batch(root / "sample.docx", data)
    batch(root / "sample.docx", data)
    key = next((data / "sources").glob("*.md")).stem
    render(data, key, root / "report.docx", [1, 2, 3, 4])
    bundle(data, key, root / "materials", [1, 2, 3, 4])
    print("Sample, index and report:", root)


if __name__ == "__main__":
    demo()
