"""Read/write DA_LocalizeTextData_* (.uexp) - custom flat layout of LocalizeSystem plugin."""
import struct

def rstr(d, p):
    n, = struct.unpack_from('<i', d, p); p += 4
    if n == 0: return '', p
    if n > 0: s = d[p:p+n-1].decode('latin-1'); return s, p+n   # shortcut: ANSI strings decoded latin-1 (UE behaviour)
    n = -n; s = d[p:p+2*n-2].decode('utf-16le'); return s, p+2*n

def wstr(s):
    if s == '': return struct.pack('<i', 0)
    try:
        b = s.encode('latin-1')
        if all(c < 128 for c in b): return struct.pack('<i', len(b)+1) + b + b'\0'
    except UnicodeEncodeError: pass
    b = s.encode('utf-16le'); return struct.pack('<i', -(len(b)//2+1)) + b + b'\0\0'

def parse(d):
    p = 2  # 2-byte unversioned header
    nl, = struct.unpack_from('<i', d, p); p += 4
    langs = []
    for _ in range(nl): s, p = rstr(d, p); langs.append(s)
    ne, = struct.unpack_from('<i', d, p); p += 4
    entries = []
    for _ in range(ne):
        pre = d[p:p+2]; p += 2
        key, p = rstr(d, p)
        nv, = struct.unpack_from('<i', d, p); p += 4
        vals = []
        for _ in range(nv): s, p = rstr(d, p); vals.append(s)
        entries.append([pre, key, vals])
    return d[:2], langs, entries, d[p:]

def build(head, langs, entries, tail):
    out = [head, struct.pack('<i', len(langs))] + [wstr(s) for s in langs] + [struct.pack('<i', len(entries))]
    for pre, key, vals in entries:
        out += [pre, wstr(key), struct.pack('<i', len(vals))] + [wstr(s) for s in vals]
    return b''.join(out) + tail
