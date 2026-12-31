#!/usr/bin/python3
"""Linux only, needs strace: replacing a picture while the system refuses to rename. Whatever fails, the old file or the new picture must be there."""
import os, sys, tempfile, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); bad = 0; base = tempfile.mkdtemp(prefix='lo-replace.', dir=sys.argv[2] if len(sys.argv) > 2 else None)
import lo
for when in ('1', '2', '3', '1+', '2+', '2..3', '3+'):
    T = f'{base}/t{when}'; os.mkdir(T); w = f'{base}/bin{when}'; os.mkdir(w)
    open(w + '/soffice', 'w').write(f'#!/bin/sh\nexec strace -f -qq -o {base}/trace{when} -P "{T}/x 1.png" -e trace=rename,renameat,renameat2 -e inject=rename,renameat,renameat2:error=EACCES:when={when} soffice "$@"\n'); os.chmod(w + '/soffice', 0o755)
    open(w + '/unopkg', 'w').write('#!/bin/sh\nexec unopkg "$@"\n'); os.chmod(w + '/unopkg', 0o755)
    lo.SO = w + '/soffice'; o = lo.Office(sys.argv[1], port=2918, keep=base)
    try:
        d = o.new('draw', 1); open(T + '/x 1.png', 'w').write('OLD PICTURE'); r = o.call('ExportPages', d, T, 'x', 'png', '', 300, False, False, 'number', False, 'x 1.png'); d.close(True)
    finally: o.close()
    have = {f: ('old' if open(f'{T}/{f}', 'rb').read(11) == b'OLD PICTURE' else 'new') for f in os.listdir(T)}; hit = open(f'{base}/trace{when}').read().count('INJECTED')
    if r.startswith('saved'): good = have == {'x 1.png': 'new'}
    else: good = 'old' in have.values() and (have.get('x 1.png') == 'old' and len(have) == 1 or all(f in r for f, v in have.items() if v == 'old'))
    bad += not good; print('ok  ' if good else 'BAD ', f'rename fails at {when} ({hit} times):', have, repr(r))
shutil.rmtree(base); sys.exit(bad > 0)
