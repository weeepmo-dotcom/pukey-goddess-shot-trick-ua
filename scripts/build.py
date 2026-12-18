"""Apply tr/*.json (key -> Ukrainian) over the Russian column and pack mod into out/.
Run: python scripts/build.py   (from E:/Клод/PUKEY_UA_Mod)"""
import glob, json, os, shutil, struct, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
import locdata as L

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'legacy')
STAGE = os.path.join(ROOT, 'build', 'legacy')
OUT = os.path.join(ROOT, 'out', 'PUKEY_UA_P.utoc')
ALL_COLUMNS = {'SYS_05BTN_LNG_050'}  # language menu label: show "Українська" in every UI language

def patch_i64(buf, old, new):
    pk = struct.pack('<q', old)
    assert buf.count(pk) == 1, f'size field {old} not unique'
    i = buf.index(pk); buf[i:i+8] = struct.pack('<q', new)

shutil.rmtree(os.path.join(ROOT, 'build'), ignore_errors=True)
shutil.copytree(SRC, STAGE, ignore=shutil.ignore_patterns('scriptobjects.bin'))
total = 0
for uexp in sorted(glob.glob(os.path.join(STAGE, '**', '*.uexp'), recursive=True)):
    name = os.path.basename(uexp)[20:-5]
    trf = os.path.join(ROOT, 'tr', name + '.json')
    if not os.path.exists(trf):
        os.remove(uexp); os.remove(uexp[:-5] + '.uasset'); continue
    tr = json.load(open(trf, encoding='utf-8'))
    old = open(uexp, 'rb').read()
    head, langs, entries, tail = L.parse(old)
    ru = langs.index('ru'); keys = {e[1] for e in entries}
    unknown = set(tr) - keys
    assert not unknown, f'{name}: unknown keys {unknown}'
    for e in entries:
        if e[1] in tr:
            src = e[2][ru]
            for ph in ('{0}', '{1}', '{2}', '{3}'):  # format placeholders must survive
                if src.count(ph) != tr[e[1]].count(ph):
                    raise SystemExit(f'{name}/{e[1]}: placeholder {ph} mismatch')
            if e[1] in ALL_COLUMNS: e[2] = [tr[e[1]]] * len(e[2])
            else: e[2][ru] = tr[e[1]]
    new = L.build(head, langs, entries, tail)
    assert L.parse(new)[2] == entries
    ua = uexp[:-5] + '.uasset'; hdr = bytearray(open(ua, 'rb').read())
    patch_i64(hdr, len(old) - 4, len(new) - 4)                       # export SerialSize
    patch_i64(hdr, len(hdr) + len(old) - 4, len(hdr) + len(new) - 4)  # BulkDataStartOffset
    open(ua, 'wb').write(hdr); open(uexp, 'wb').write(new)
    total += len(tr); print(f'{name}: {len(tr)}/{len(entries)}')

os.makedirs(os.path.dirname(OUT), exist_ok=True)
for ext in ('.utoc', '.ucas', '.pak'):
    if os.path.exists(OUT[:-5] + ext): os.remove(OUT[:-5] + ext)
subprocess.run([os.path.join(ROOT, 'tools', 'retoc.exe'), 'to-zen', '--version', 'UE5_7', STAGE, OUT], check=True)
print('strings translated:', total, '->', os.path.dirname(OUT))
