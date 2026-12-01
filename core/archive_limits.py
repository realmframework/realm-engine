"""Preflight ZIP metadata before handing untrusted bytes to zipfile."""

import io
import re
import struct
import xml.etree.ElementTree as ET
from collections.abc import Iterator
from zipfile import ZipFile


def check_zip_member_count(raw: bytes, limit: int) -> None:
    end = raw.rfind(b"PK\x05\x06", max(0, len(raw) - 65557))
    if end < 0 or end + 22 > len(raw):
        raise ValueError("Missing ZIP directory")
    disk, start_disk, on_disk, count, size, offset, comment = struct.unpack_from("<4H2IH", raw, end + 4)
    if disk or start_disk or on_disk != count or end + 22 + comment != len(raw) or offset + size != end:
        raise ValueError("Use a standard, single-part ZIP archive")
    if count > limit:
        raise OverflowError("ZIP exceeds the member limit.")
    position, actual = offset, 0
    while position < end:
        if actual >= limit:
            raise OverflowError("ZIP exceeds the member limit.")
        if position + 46 > end or raw[position:position + 4] != b"PK\x01\x02":
            raise ValueError("Invalid ZIP directory")
        name, extra, note = struct.unpack_from("<3H", raw, position + 28)
        position += 46 + name + extra + note
        actual += 1
    if position != end or actual != count:
        raise ValueError("Invalid ZIP directory size")


def iter_bounded_xml(raw: bytes) -> Iterator[ET.Element]:
    if b"\x00" in raw or re.search(rb"<!(?:DOCTYPE|ENTITY)\b", raw, re.IGNORECASE):
        raise ValueError("XML DTD/ENTITY declarations and binary encodings are blocked.")
    parents: list[ET.Element] = []
    for count, (event, elem) in enumerate(ET.iterparse(io.BytesIO(raw), events=("start", "end"))):
        if count > 1_500_000 or len(parents) > 64:
            raise ValueError("XML exceeds the record or nesting limit.")
        if event == "start":
            parents.append(elem)
        else:
            parents.pop()
            yield elem
            elem.clear()
            if parents:
                parents[-1].remove(elem)


def read_zip_xml(archive: ZipFile, member: str, max_member: int, budget: list[int] | None, max_total: int) -> ET.Element:
    with archive.open(member) as handle:
        raw = handle.read(max_member + 1)
    if len(raw) > max_member:
        raise ValueError("Office XML exceeds the 20 MiB decompression limit")
    if budget is not None:
        budget[0] += len(raw)
        if budget[0] > max_total:
            raise ValueError("Office archive exceeds cumulative 40 MiB XML decompression limit")
    if b"\x00" in raw or re.search(rb"<!(?:DOCTYPE|ENTITY)\b", raw, re.IGNORECASE):
        raise ValueError("Office XML declarations or encodings are unsupported.")
    return ET.fromstring(raw)
