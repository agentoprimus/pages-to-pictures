#!/usr/bin/python3
"""Linux only, needs strace: replacing a picture while the system refuses to rename. Whatever fails, the old file or the new picture must be there."""
import os, sys, tempfile, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); bad = 0; base = tempfile.mkdtemp(prefix='lo-replace.', dir=sys.argv[2] if len(sys.argv) > 2 else None)
import lo
from plant import plant
N = 'x 1 (old 7).png'; fixed = plant(sys.argv[1], base + '/fixed.oxt', 'CLng(Rnd() * 1000000000)', '7')   # known names for the files that step aside
ALL = ['x 1.png', N, '~pages-to-pictures-7.tmp']   # on x86 strace looks only at the first name of a rename
CASES = [(f'rename fails at {w}', fixed, ALL, f'-e trace=rename,renameat,renameat2 -e inject=rename,renameat,renameat2:error=EACCES:when={w}') for w in ('1', '2', '1+', '2+', '2..3')]
CASES += [('the old file cannot be deleted', fixed, [N], '-e trace=unlink,unlinkat -e inject=unlink,unlinkat:error=EACCES')]
CASES += [(f'killed right after rename {w}', fixed, ALL, f'-e trace=rename,renameat,renameat2 -e inject=rename,renameat,renameat2:signal=KILL:when={w}') for w in ('1', '2')]
for k, (what, oxt, watch, how) in enumerate(CASES):
    T = f'{base}/t{k}'; os.mkdir(T); w = f'{base}/bin{k}'; os.mkdir(w)
    paths = ' '.join('-P "%s/%s"' % (T, f) for f in watch)
    open(w + '/soffice', 'w').write(f'#!/bin/sh\nexec strace -f -o {base}/trace{k} {paths} {how} soffice "$@"\n'); os.chmod(w + '/soffice', 0o755)
    open(w + '/unopkg', 'w').write('#!/bin/sh\nexec unopkg "$@"\n'); os.chmod(w + '/unopkg', 0o755)
    lo.SO = w + '/soffice'; o = lo.Office(oxt, port=2918, keep=base)
    try:
        d = o.new('draw', 1); open(T + '/x 1.png', 'w').write('OLD PICTURE')
        try: r = o.call('ExportPages', d, T, 'x', 'png', '', 300, False, False, 'number', False, 'x 1.png'); d.close(True)
        except Exception as e: r = 'gone'
    finally: o.close()
    have = {f: ('old' if open(f'{T}/{f}', 'rb').read(11) == b'OLD PICTURE' else 'new') for f in os.listdir(T)}; t = open(f'{base}/trace{k}').read(); hit = t.count('INJECTED') if 'error=' in how else t.count('killed by SIGKILL')
    olds = [f for f, v in have.items() if v == 'old']
    if r == 'gone': good = olds in ([N], ['x 1.png'])
    elif r.startswith('saved'): good = have.get('x 1.png') == 'new' and all(f in r for f in olds)
    else: good = olds == ['x 1.png'] and len(have) == 1 or len(olds) == 1 and all(f in r for f in have)
    good = good and hit > 0   # a fault that never happened proves nothing
    bad += not good; print('ok  ' if good else 'BAD ', what, f'({hit} times):', have, repr(r))
shutil.rmtree(base); sys.exit(bad > 0)
