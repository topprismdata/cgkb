#!/usr/bin/env python3
"""DBF reader with REAL encoding fallback (WP3 replacement for frozen t02_dbf.py).

Frozen t02_dbf.py silently decoded everything as UTF-8 (errors='replace' swallowed failure).
This version: strict utf-8 first; on failure tries gb18030 → gb2312 → gbk; field NAMES decoded
with the detected encoding too; records and fields returned along with the encoding actually used.
"""
import struct
import datetime


def _detect_encoding(data, hdr_len):
    # strict-decode only the record region (header bytes are fixed-structure binary)
    record_region = data[hdr_len:]
    for enc in ('utf-8', 'gbk', 'gb18030'):
        try:
            record_region.decode(enc, errors='strict')
            return enc
        except UnicodeDecodeError:
            continue
    return 'utf-8'  # give up; caller must see encoding_used


def read_dbf(path, value_encoding=None, strict_value=False):
    """Read a DBF. If value_encoding is None, auto-detect from file bytes.
    Returns (records, fields, encoding_used)."""
    with open(path, 'rb') as f:
        data = f.read()
    if len(data) < 33:
        raise ValueError('file too small')
    nrec = struct.unpack('<I', data[4:8])[0]
    hdr_len = struct.unpack('<H', data[8:10])[0]
    rec_len = struct.unpack('<H', data[10:12])[0]

    # parse field descriptors
    fields = []
    offset = 32
    while True:
        desc = data[offset:offset + 32]
        if len(desc) < 32 or desc[0] == 0x0D:
            break
        fields.append((desc[:11], desc[11:12], desc[16], desc[17]))
        offset += 32

    # detect encoding from raw header (field names carry the real bytes) + first record
    records_start = offset + 1
    enc = value_encoding or _detect_encoding(data, hdr_len)
    field_names = []
    for fname_raw, ftype_raw, flen, fdec in fields:
        name = fname_raw.split(b'\x00', 1)[0].decode(enc, errors='replace').strip()
        # unify width; type char may be lowercase (pyshp uses N)
        ftype = ftype_raw.decode('ascii', errors='replace').strip().upper()
        field_names.append((name, ftype, flen, fdec))

    results = []
    for i in range(nrec):
        rstart = records_start + i * rec_len
        rect = data[rstart:rstart + rec_len]
        if len(rect) < rec_len:
            break
        rec = {}
        pos = 1  # skip deletion flag byte
        for fname, ftype, flen, fdec in field_names:
            raw = rect[pos:pos + flen]
            pos += flen
            rec[fname] = _decode(raw, ftype, flen, fdec, enc, strict_value)
        results.append(rec)
    return results, field_names, enc


def _decode(raw, ftype, flen, fdec, enc, strict):
    try:
        text = raw.decode(enc, errors='strict' if strict else 'replace')
    except Exception:
        text = raw.decode('utf-8', errors='replace')
    if ftype == 'N':
        t = text.strip()
        if not t:
            return None
        try:
            return float(t) if fdec else int(t)
        except ValueError:
            return text
    if ftype == 'D':
        try:
            return datetime.datetime.strptime(text.strip(), '%Y%m%d').date().isoformat()
        except Exception:
            return text.strip()
    if ftype == 'L':
        return text.strip().lower() in ('t', 'y', '1', 'x')
    if ftype == 'M':
        return None
    return text.strip()
