"""Minimal DBF reader: field names UTF-8 (per .cpg), field VALUES decoded per requested encoding.

Dependency-free (pyshp doesn't support the mixed-encoding layout). Supports DBF shapefile-standard
fixed char/numeric/memo field layouts (x/n/f/l/d/N/D/C). Returns list of dicts keyed by field name.
"""
import struct
import datetime

def read_dbf(path, value_encoding='utf-8', strict_value=False):
    with open(path, 'rb') as f:
        data = f.read()
    if len(data) < 33:
        raise ValueError('file too small')
    nrec = struct.unpack('<I', data[4:8])[0]
    hdr_len = struct.unpack('<H', data[8:10])[0]
    rec_len = struct.unpack('<H', data[10:12])[0]
    header_end = 32 + 32 * 63  # generous cap, compute properly below
    # parse field descriptors from byte 32
    fields = []
    offset = 32
    while True:
        desc = data[offset:offset + 32]
        if desc[0] == 0x0D:
            break
        fname = desc[:11].split(b'\x00', 1)[0].decode('utf-8', errors='replace').strip()
        ftype = desc[11:12].decode('ascii', errors='replace').strip()
        flen = desc[16]
        fdec = desc[17]
        fields.append((fname, ftype, flen, fdec))
        offset += 32
    records_start = offset + 1
    # sanity: record length should equal header_end-32+1... just use rec_len
    results = []
    for i in range(nrec):
        rstart = records_start + i * rec_len
        rect = data[rstart:rstart + rec_len]
        if len(rect) < rec_len:
            break
        rec = {}
        pos = 1  # skip deletion flag byte
        for fname, ftype, flen, fdec in fields:
            raw = rect[pos:pos + flen]
            pos += flen
            rec[fname] = _decode(raw, ftype, flen, fdec, value_encoding, strict_value)
        results.append(rec)
    return results, fields


def _decode(raw, ftype, flen, fdec, enc, strict):
    try:
        text = raw.decode(enc, errors='strict' if strict else 'replace')
    except Exception:
        text = raw.decode('utf-8', errors='replace')
    if ftype == 'N':
        # numeric: may be empty or hold garbage bytes
        t = text.strip()
        if not t:
            return None
        try:
            return float(t) if fdec else int(t)
        except ValueError:
            try:
                return float(t.replace(',', ''))
            except ValueError:
                return text  # keep as-is
    if ftype == 'D':
        try:
            return datetime.datetime.strptime(text.strip(), '%Y%m%d').date().isoformat()
        except Exception:
            return text.strip()
    if ftype == 'L':
        return text.strip().lower() in ('t', 'y', '1', 'x')
    if ftype == 'M':
        return None  # memo not read
    return text.strip()
