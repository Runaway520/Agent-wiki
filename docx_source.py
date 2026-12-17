"""DOCX extraction shared by the offline and team editions. No network dependencies."""
import hashlib
import io
import re
import zipfile
from docx import Document
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph

MAX = 16 * 1024 * 1024


def sha(b):
    return hashlib.sha256(b).hexdigest()


def image_type(b):
    if len(b) > MAX:
        raise ValueError("Image exceeds 16 MiB")
    if b.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if b.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    raise ValueError("Expected PNG/JPEG")


def extract(path):
    if path.stat().st_size > 128 * 1024**2:
        raise ValueError("DOCX exceeds 128 MiB")
    content = path.read_bytes()
    with zipfile.ZipFile(io.BytesIO(content)) as z:
        if len(z.infolist()) > 5000 or sum(x.file_size for x in z.infolist()) > 256 * 1024**2:
            raise ValueError("Oversized DOCX archive")
    doc = Document(io.BytesIO(content))
    blocks, pictures, headings = [], {}, {}
    for pos, node in enumerate(doc.element.body, 1):
        if node.tag == qn("w:p"):
            p = Paragraph(node, doc)
            text = p.text.strip()
            m = re.match(r"^(?:Heading|标题)\s*([1-9])$", p.style.name or "", re.I)
            if text and m:
                level = int(m[1])
                headings = {k: v for k, v in headings.items() if k < level}
                headings[level] = text
                blocks.append({"heading": text, "level": level, "pos": pos})
            elif text:
                blocks.append({"text": text, "pos": pos})
        elif node.tag == qn("w:tbl"):
            table = Table(node, doc)
            rows = [[c.text.strip() for c in row.cells] for row in table.rows]
            if rows:
                blocks.append({"rows": rows, "pos": pos})
        else:
            continue
        for blip in node.xpath(".//a:blip"):
            rid = blip.get(qn("r:embed"))
            if not rid or doc.part.rels[rid].is_external:
                raise ValueError("Linked image cannot be verified")
            part = doc.part.related_parts[rid]
            raw = part.blob
            ext = image_type(raw)
            digest = sha(raw)
            pictures[digest] = raw
            blocks.append({"sha256": digest, "ext": ext, "section": " / ".join(headings.values()),
                           "part": str(part.partname), "pos": pos})
    if not blocks:
        raise ValueError("No supported body content")
    return {"source": path.name, "docSha256": sha(content), "blocks": blocks}, pictures
