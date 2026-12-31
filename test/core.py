#!/usr/bin/python3
"""The export without its window: python3 test/core.py EXTENSION.oxt. Looks at the pictures themselves, not only at the report."""
import os, sys, tempfile, hashlib, stat
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import lo
from PIL import Image
from com.sun.star.awt import Point, Size
WIN = os.name == 'nt'; bad = []; n = 0
def ok(what, good, more=''):
    global n; n += 1
    if not good: bad.append(what)
    print(('ok   ' if good else 'BAD  ') + what + ('' if good else '   ' + str(more)[:400]))
COL = [0xd03010, 0x1060c0, 0x209040, 0xc0a010, 0x8030a0]
def rgb(c): return (c >> 16, c >> 8 & 255, c & 255)
def paint(d, i, color):   # a coloured box in the middle, the rest of the page empty
    p = d.DrawPages.getByIndex(i); s = d.createInstance('com.sun.star.drawing.RectangleShape'); s.Size = Size(p.Width // 2, p.Height // 2); s.Position = Point(p.Width // 4, p.Height // 4); p.add(s); s.FillColor = color
def px(path): i = Image.open(path); r = i.convert('RGBA'); return i.size, r.getpixel((i.width // 2, i.height // 2)), r.getpixel((2, 2))
def near(a, b, t=6): return all(abs(x - y) <= t for x, y in zip(a, b))
o = lo.Office(sys.argv[1])
def export(d, t, stem='x', kind='png', pages='', size=400, dpi=False, clear=False, naming='number', hidden=False, replace=''):
    r = o.call('ExportPages', d, t, stem, kind, pages, size, dpi, clear, naming, hidden, replace); return [tuple(l.split('\t')) for l in r.split('\n')]
def fresh(): return tempfile.mkdtemp(prefix='o', dir=o.dir)
def saved(r): return [x[2] for x in r if x[0] == 'saved']
try:
    # page numbers
    R = lambda s, c=10: o.call('ParseRange', s, c)
    for s, want in (('', tuple(range(1, 11))), ('1-3, 5, 8-', (1, 2, 3, 5, 8, 9, 10)), ('-3', (1, 2, 3)), ('3', (3,)), ('5,1', (5, 1)), ('2,2,1-3', (2, 1, 3)), (' 4 - 5 ;7', (4, 5, 7)), ('2\u20134', (2, 3, 4)), ('10', (10,)), ('1,,2,', (1, 2))): ok(f'pages "{s}"', R(s) == want, R(s))
    for s in ('0', '11', '1 0', '1 2-3', 'x', '1-x', '5-2', '-', '1-2-3', ',', '1.5', '99999999999', '-0', '+1', '1e3', '&H2'): ok(f'pages "{s}" refused with a sentence', isinstance(R(s), str) and len(R(s)) > 10, R(s))
    # names
    N = lambda s: o.call('SafeName', s)
    for s, want in (('a/b\\c:d*e?f"g<h>i|j', 'a-b-c-d-e-f-g-h-i-j'), ('CON', '_CON'), ('con.txt', '_con.txt'), ('console', 'console'), (' ..x. . ', 'x'), ('...', ''), ('', ''), ('Größe 日本 😀', 'Größe 日本 😀'), ('a\nb\tc', 'a b c'), ('100% #1 & [x]', '100% #1 & [x]'), ('../../etc/x', '-..-etc-x')): ok(f'name {s!r}', N(s) == want, repr(N(s)))
    ok('name of 300 characters is cut', len(N('y' * 300)) == 100)
    # the pictures, in both programs
    for prog in ('draw', 'impress'):
        d = o.new(prog, 5); W, H = d.DrawPages.getByIndex(0).Width, d.DrawPages.getByIndex(0).Height
        for i in range(5):
            if prog == 'impress': d.DrawPages.getByIndex(i).Layout = 20
            paint(d, i, COL[i])
        for kind, clear, corner in (('png', False, (255, 255, 255, 255)), ('png', True, (0, 0, 0, 0)), ('jpg', False, (255, 255, 255, 255))):
            t = fresh(); r = export(d, t, kind=kind, clear=clear); P = [px(f'{t}/x {i}.{kind}') for i in range(1, 6)]
            ok(f'{prog} {kind} clear={clear}: five pages, each its own colour', len(saved(r)) == 5 and all(near(P[i][1], rgb(COL[i]) + (255,)) for i in range(5)), (r, P))
            ok(f'{prog} {kind} clear={clear}: background', all(p[2][3] == 0 if clear else near(p[2], corner, 3) for p in P), P)
            ok(f'{prog} {kind} clear={clear}: size', all(p[0] == (400, round(400 * H / W)) for p in P), P)
            ok(f'{prog} {kind} clear={clear}: nothing else in the folder', sorted(os.listdir(t)) == sorted(saved(r)), os.listdir(t))
        t = fresh(); r = export(d, t, kind='svg'); body = [open(f'{t}/{f}', encoding='utf-8').read() for f in saved(r)]
        ok(f'{prog} svg: five pages, each its own colour', len(body) == 5 and all('<svg' in b and 'rgb(%d,%d,%d)' % rgb(COL[i]) in b for i, b in enumerate(body)), [b[:300] for b in body])
        t = fresh(); export(d, t, size=96, dpi=True, pages='1'); w = px(t + '/x 1.png')[0]; ok(f'{prog} 96 dpi', w == (round(W / 2540 * 96), round(round(W / 2540 * 96) * H / W)), w)
        t = fresh(); r = export(d, t, pages='4,2'); ok(f'{prog} range: these pages under their own numbers', saved(r) == ['x 4.png', 'x 2.png'] and near(px(t + '/x 4.png')[1], rgb(COL[3]) + (255,)), r)
        r = export(d, t, pages='7'); ok(f'{prog} page that is not there: error, nothing written', r[0][0] == 'error' and len(os.listdir(t)) == 2, r)
        r = export(d, t, size=20000, pages='1', stem='big'); ok(f'{prog} too large: said, nothing written', r[0][0] == 'left' and 'too large' in r[0][2] and len(os.listdir(t)) == 2, r)
        # never over a file that nobody agreed to
        t = fresh(); open(t + '/x 2.png', 'w').write('mine'); there = o.call('Existing', d, t, 'x', 'png', '', 'number', False)
        ok(f'{prog} finds the file that is there', there == 'x 2.png', there); r = export(d, t)
        ok(f'{prog} without a yes it stays, the others are saved', open(t + '/x 2.png').read() == 'mine' and len(saved(r)) == 4 and r[1][0] == 'left' and r[1][2].endswith(': x 2.png'), r)
        r = export(d, t, pages='2', replace='x 2.png'); ok(f'{prog} with a yes it is replaced', saved(r) == ['x 2.png'] and px(t + '/x 2.png')[0][0] == 400, r)
        t = fresh(); os.mkdir(t + '/x 3.png'); r = export(d, t, replace='x 3.png'); ok(f'{prog} a folder with the name is left alone', os.path.isdir(t + '/x 3.png') and r[2][0] == 'left' and r[2][2].endswith(': x 3.png') and len(saved(r)) == 4, r)
        r = export(d, t + '/none'); ok(f'{prog} folder that is not there', r[0][0] == 'error', r)
        if not WIN and os.getuid():
            t = fresh(); open(t + '/x 1.png', 'w').write('old'); os.chmod(t, 0o555); r = export(d, t, replace='x 1.png'); os.chmod(t, 0o755)
            ok(f'{prog} read-only folder: every page left out with a reason, old file whole', all(x[0] == 'left' and len(x[2]) > 5 for x in r) and len(r) == 5 and open(t + '/x 1.png').read() == 'old' and os.listdir(t) == ['x 1.png'], (r, os.listdir(t)))
        d.close(True)
    # page names
    names = ['Plan', 'plan', 'a/b: "c"', 'Größe 日本 😀 100% #1', None, 'CON', 'Plan', '..', 'Plan (2)', 'x' * 150]; d = o.new('draw', 10, names)
    t = fresh(); r = export(d, t, naming='name', stem='Doc'); s = saved(r)
    ok('ten page names, ten files, none twice on Windows either', len(s) == 10 and len({x.lower() for x in s}) == 10 and sorted(os.listdir(t)) == sorted(s), r); print('    ', s)
    t = fresh(); r = export(d, t, stem='S 100% #a?b'); ok('number with a leading zero', saved(r)[0] == 'S 100% #a-b 01.png' and saved(r)[9] == 'S 100% #a-b 10.png' and sorted(os.listdir(t)) == saved(r), r)
    t2 = t + '/Fö lder %20 #x'; os.mkdir(t2); r = export(d, t2, pages='1'); ok('folder with blanks, %20 and #', os.listdir(t2) == ['x 01.png'], (r, os.listdir(t2)))
    d.close(True)
    # names at the limits
    for c, most in (('日', 63), ('😀', 47), ('é', 95), ('y', 100)): v = N(c * 150); ok(f'150 times {c} is cut to {most} whole ones', v == c * most, (len(v), v[-3:]))
    d = o.new('draw', 3, ['日' * 100, '日' * 100, 'e\u0301t']); t = fresh(); r = export(d, t, naming='name'); ok('long Japanese names, twice the same, and an accent stored apart', len(saved(r)) == 3 and sorted(os.listdir(t)) == sorted(saved(r)) and saved(r)[2] == 'e\u0301t 3.png', r)
    t = fresh(); r = export(d, t, stem='z' * 200); ok('a long file name keeps its number', saved(r) == ['z' * 100 + f' {i}.png' for i in (1, 2, 3)], r)
    # above 2^24 pixels LibreOffice shrinks transparent pictures
    H = d.DrawPages.getByIndex(0).Height / d.DrawPages.getByIndex(0).Width; r = export(d, t, size=5000, clear=True, pages='1'); ok('transparent and too large: said, with what to do', r[0][0] == 'left' and 'transparent' in r[0][2] and 'smaller' in r[0][2], r)
    w = int((16777216 / H) ** .5) - 2; t = fresh(); r = export(d, t, size=w, clear=True, pages='1'); ok(f'transparent just below the limit ({w} wide)', len(saved(r)) == 1 and Image.open(f'{t}/{saved(r)[0]}').size[0] == w, r)
    if not WIN:
        t = fresh(); t2 = fresh(); open(t2 + '/other', 'w').write('mine'); os.symlink(t2 + '/other', t + '/x 1.png'); r = export(d, t, pages='1', replace='x 1.png'); ok('replacing a link leaves the file behind it alone', open(t2 + '/other').read() == 'mine' and len(saved(r)) == 1 and os.path.getsize(t + '/x 1.png') > 500, (r, os.listdir(t), os.listdir(t2)))
    d.close(True)
    # file name with an accent stored apart: the number stays single
    d = o.new('draw', 1); t = fresh(); r = export(d, t, stem='Pra\u0308sentation'); ok('accent stored apart in the file name', saved(r) == ['Pra\u0308sentation 1.png'], r); d.close(True)
    # hidden layers: on the page, in a group, on the master page; not if the thing itself is invisible or the master is switched off
    def box(d, page, layer=None):
        s = d.createInstance('com.sun.star.drawing.RectangleShape'); page.add(s); s.Size = Size(3000, 3000); layer and d.LayerManager.attachShapeToLayer(s, layer); return s
    for prog in ('draw', 'impress'):
        d = o.new(prog, 40); P = d.DrawPages; m = d.LayerManager; y = m.insertNewByIndex(m.Count); y.Name = 'Secret'; y.IsVisible = True; H = lambda pages='', hidden=False: o.call('OnHiddenLayers', d, pages, hidden)
        box(d, P.getByIndex(1), y); ok(f'{prog} layer visible: no warning', H() == '', H()); y.IsVisible = False; z = m.insertNewByIndex(m.Count); z.Name = 'SECRET'; z.IsVisible = True; box(d, P.getByIndex(3), z)   # only the upper case differs
        ok(f'{prog} on the page', H() == '2' and H('1,3-') == '', H()); [box(d, P.getByIndex(i), y) for i in (4, 5, 6)]; ok(f'{prog} neighbours become a range', H() == '2, 5\u20137' and H('5,7') == '5, 7', (H(), H('5,7')))
        c = d.createInstance('com.sun.star.drawing.GroupShape'); P.getByIndex(8).add(c); a = d.createInstance('com.sun.star.drawing.RectangleShape'); b = d.createInstance('com.sun.star.drawing.RectangleShape'); c.add(a); c.add(b); m.attachShapeToLayer(b, y); m.attachShapeToLayer(c, m.getByIndex(0)); b.LayerName = 'Secret'
        ok(f'{prog} inside a group', H('9') == '9', (H('9'), c.LayerName, b.LayerName)); s = box(d, P.getByIndex(10), y); s.Visible = False; ok(f'{prog} invisible itself: no warning', H('11') == '', H('11'))
        [box(d, P.getByIndex(i), y) for i in range(1, 40, 2)]; ok(f'{prog} many pages: the list stays short', len(H()) < 80 and H().endswith(', \u2026'), H())
        if prog == 'impress': P.getByIndex(2).IsBackgroundObjectsVisible = False
        box(d, P.getByIndex(0).MasterPage, y); ok(f'{prog} on the master page', H('1') == '1' and H('3') == ('' if prog == 'impress' else '3'), (H('1'), H('3'))); d.close(True)
    # texts: every language, every place filled in, a % in a file name stays what it is
    import json; X = json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/../src/texts.json', encoding='utf-8')); T = lambda k, *a: o.call('T', k, *a, module='Texts')
    ok('a file name with %1 in a text', T('r_size', '%2', '%1', '5%', '100%') == 'the picture came out in the wrong size (%2 x %1 instead of 5% x 100%)', T('r_size', '%2', '%1', '5%', '100%'))
    for l in X['folder']:
        wrong = [k for k in X if k not in ('about', 'menu_s', 'menu_p') and o.call('T_' + l, k, module='Texts') != X[k][l]]; ok(f'texts in {l} arrive unchanged', wrong == [], wrong)
    # hidden slides
    d = o.new('impress', 3); d.DrawPages.getByIndex(1).Visible = False
    r = export(d, fresh()); ok('hidden slide is left out and said', r[1] == ('left', '2', 'hidden slide') and len(saved(r)) == 2, r)
    r = export(d, fresh(), hidden=True); ok('hidden slide on request', len(saved(r)) == 3, r); d.setModified(False); export(d, fresh()); ok('the document stays unmodified', not d.isModified()); d.close(True)
    # odd page sizes
    for w, h, size, want in ((200000, 1000, 300, (300, 2)), (1000, 50000, 300, (300, 15000)), (1000, 60000, 300, None)): # all pages of a drawing have one size
        d = o.new('draw', 1); p = d.DrawPages.getByIndex(0); p.Width, p.Height = w, h; t = fresh(); r = export(d, t, size=size); got = Image.open(t + '/x 1.png').size if saved(r) else None
        ok(f'page of {w} x {h}: {want}', got == want and (want or 'too large' in r[0][2]), (r, got)); d.close(True)
finally: o.close()
print(f'{n - len(bad)} of {n} right'); sys.exit(1 if bad else 0)
