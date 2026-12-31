#!/usr/bin/python3
"""Linux only: operates the real window (needs Xvfb, openbox, xdotool, the gtk3 plugin): python3 test/window.py EXTENSION.oxt [FOLDER FOR SCREENSHOTS]"""
import os, sys, time, subprocess, tempfile, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import lo, uno
from PIL import Image
from com.sun.star.awt import Point, Size
DISP = ':93'; os.environ['DISPLAY'] = DISP; os.environ['GDK_BACKEND'] = 'x11'; bad = []; shots = sys.argv[2] if len(sys.argv) > 2 else None
def ok(what, good, more=''):
    if not good: bad.append(what); shot('bad-%d' % len(bad))
    print(('ok   ' if good else 'BAD  ') + what + ('' if good else '   ' + str(more)[:500]), flush=True)
def sh(*c): return subprocess.run(c, capture_output=True, text=True, timeout=20).stdout.strip()
def shot(n): shots and sh('import', '-window', 'root', f'{shots}/{n}.png')
def key(*k, d=.25):
    for x in k: sh('xdotool', 'key', '--clearmodifiers', x); time.sleep(d)
def typ(t): sh('xdotool', 'type', '--delay', '5', t); time.sleep(.3)
def wins(): return [n for n in (sh('xdotool', 'getwindowname', w) for w in sh('xdotool', 'search', '--onlyvisible', '--name', '.').split()) if n]
def has(t): return any(t.lower() in w.lower() for w in wins())
def until(f, s=20):
    for i in range(int(s * 5)):
        if f(): return True
        time.sleep(.2)
    return False
class Gui(lo.Office):
    def __init__(s, oxt):
        lo.Office.__init__(s, oxt, port=2919); s.desk.terminate(); s.p.wait(20)   # the profile is made, now with windows
        env = dict(os.environ, SAL_USE_VCLPLUGIN='gtk3'); s.p = subprocess.Popen(['soffice', '-env:UserInstallation=file://' + s.dir + '/profile', '--norestore', '--nologo', '--nofirststartwizard', '--accept=socket,host=127.0.0.1,port=2919;urp;'], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        l = uno.getComponentContext(); res = l.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver', l)
        for i in range(240):
            try: s.ctx = res.resolve('uno:socket,host=127.0.0.1,port=2919;urp;StarOffice.ComponentContext'); break
            except Exception: time.sleep(.25)
        s.sm = s.ctx.ServiceManager; s.desk = s.sm.createInstanceWithContext('com.sun.star.frame.Desktop', s.ctx)
        s.prov = s.sm.createInstanceWithContext('com.sun.star.script.provider.MasterScriptProviderFactory', s.ctx).createScriptProvider('')
    def open(s, kind, n):
        d = s.desk.loadComponentFromURL('private:factory/s' + kind, '_blank', 0, ())
        while d.DrawPages.Count < n: d.DrawPages.insertNewByIndex(d.DrawPages.Count)
        for i in range(n):
            p = d.DrawPages.getByIndex(i); p.Name = 'P%02d' % (i + 1); r = d.createInstance('com.sun.star.drawing.RectangleShape'); p.add(r); r.Position = Point(0, 0); r.Size = Size(p.Width, p.Height); r.FillColor = color(i)
        time.sleep(3); key('Escape'); return d
def color(i): return (i * 6 << 16) | (255 - i * 6 << 8)
def start(d):
    disp = o.sm.createInstanceWithContext('com.sun.star.frame.DispatchHelper', o.ctx); fr = d.CurrentController.Frame; fr.activate()
    for y in list(ROW) + [415, 432, 398, 448, 382, 464, 366, 480]:   # the line of the menu depends on version and font
        key('alt+f', d=1); sh('xdotool', 'mousemove', '100', str(y), 'click', '1')
        if until(lambda: has('as pictures'), 3): ROW[:] = [y]; return True
        key('Escape', 'Escape', d=.6)
    return False
ROW = []
def fresh(): return tempfile.mkdtemp(prefix='o', dir=o.dir)
def right(T, names):   # does every picture show the page it is named after?
    r = []
    for f in names:
        i = int(f[1:3]) - 1; c = Image.open(f'{T}/{f}').convert('RGB').getpixel((900, 500)); r += [(f, c)] if (c[0] << 16 | c[1] << 8 | c[2]) != color(i) else []
    return r
xs = [subprocess.Popen(['Xvfb', DISP, '-screen', '0', '1280x900x24'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)]; time.sleep(1); xs.append(subprocess.Popen(['openbox'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)); o = Gui(sys.argv[1])
RESULT = lambda: 'Pages to Pictures' in wins()
def raw(): return any('basic' in w.lower() for w in wins())
def begin(T, *keys):
    typ_folder(T); key('alt+m', *keys); key('alt+s'); return until(lambda: len(os.listdir(T)) >= 3, 10)
def typ_folder(T): key('alt+f'); key('ctrl+a'); typ(T)
from plant import plant
o0 = o.dir
def end(): o.p.kill(); sh('sh', '-c', "ps -eo pid,args | grep '[s]office.bin.*" + o.dir + "' | awk '{print $1}' | xargs -r kill -9"); o.close()
try:
    d = o.open('impress', 40); ok('the window opens from the File menu', start(d)); shot('1-window'); T = fresh()
    ok('an export runs', begin(T)); extra = d.DrawPages.insertNewByIndex(0); n = len(os.listdir(T)); ok('report comes after a slide was put in', until(RESULT, 40), wins()); shot('2-inserted')
    f = sorted(os.listdir(T)); ok(f'slide put in after {n} pictures: 40 pictures, each the right slide', n < 40 and len(f) == 40 and right(T, f) == [], (n, len(f), right(T, f)[:3])); key('Escape'); d.DrawPages.remove(extra)
    def cmd(c, *a): o.sm.createInstanceWithContext('com.sun.star.frame.DispatchHelper', o.ctx).executeDispatch(d.CurrentController.Frame, '.uno:' + c, '', 0, a)
    start(d); T = fresh(); begin(T); d.CurrentController.setCurrentPage(d.DrawPages.getByIndex(35)); cmd('MovePageFirst'); d.CurrentController.setCurrentPage(d.DrawPages.getByIndex(30)); cmd('DeletePage'); time.sleep(.3); cmd('Undo'); n = len(os.listdir(T)); until(RESULT, 40); f = sorted(os.listdir(T))
    first = d.DrawPages.getByIndex(0).Name; ok(f'moved to the front, deleted and undone after {n} pictures: 40 right ones', first == 'P36' and n < 30 and len(f) == 40 and right(T, f) == [], (first, n, len(f), right(T, f)[:3])); key('Escape'); cmd('MovePageLast')
    start(d); T = fresh(); begin(T); [d.DrawPages.remove(d.DrawPages.getByIndex(d.DrawPages.Count - 1)) for i in range(10)]; n = len(os.listdir(T))
    ok('report comes after ten slides were deleted', until(RESULT, 40) and not raw(), wins()); shot('3-deleted'); f = sorted(os.listdir(T)); ok(f'ten slides deleted after {n} pictures: 30 right ones', n < 30 and len(f) == 30 and right(T, f) == [], (n, len(f))); key('Escape')
    start(d); T = fresh(); begin(T); key('Escape'); ok('Escape stops', until(RESULT, 10)); n = len(os.listdir(T)); ok(f'stopped after {n}', 3 <= n < 30); shot('4-stopped'); key('Escape')
    start(d); T = fresh(); begin(T); d.setModified(False); n = len(os.listdir(T))
    try: d.close(True)
    except Exception as e: print('     close:', type(e).__name__)
    ok('report comes after the document was closed', until(RESULT, 20) and not raw(), wins()); shot('5-closed'); f = sorted(os.listdir(T)); ok(f'closed after {n} pictures: those are right, nothing half', n < 30 and len(f) >= n and all(x.endswith('.png') for x in f) and right(T, f) == [], f); key('Escape')
    d = o.open('draw', 3); m = d.LayerManager; y = m.insertNewByIndex(m.Count); y.Name = 'Secret'; y.IsVisible = False; p = d.DrawPages.getByIndex(1); r = d.createInstance('com.sun.star.drawing.RectangleShape'); p.add(r); r.Size = Size(3000, 3000); m.attachShapeToLayer(r, y)
    ok('hidden layer: found on page 2', o.call('OnHiddenLayers', d, '', False) == '2' and o.call('OnHiddenLayers', d, '1,3', False) == ''); start(d); T = fresh(); typ_folder(T); key('alt+s', d=1.5); shot('6-layer')
    ok('hidden layer: asks, nothing written yet', os.listdir(T) == [] and RESULT(), wins()); key('Return', d=1); ok('hidden layer: No is preset and writes nothing', os.listdir(T) == [] and has('as pictures'), (os.listdir(T), wins())); shot('8-back'); key('alt+p', 'alt+t'); sh('xdotool', 'key', 'alt+z'); key('ctrl+a'); typ('5000'); time.sleep(.5); shot('7-large'); key('Escape')
    for x in (d,): x.setModified(False); x.close(True)
    # an error nobody thought of, on page 4 of 8
    end(); o = Gui(plant(sys.argv[1], o0 + '.planted.oxt', 'Progress i + 1, n + 1', 'Progress i + 1, n + 1 : If i = 3 Then note = plan(999)(0)')); d = o.open('draw', 8); start(d); T = fresh(); typ_folder(T); key('alt+s'); time.sleep(4); shot('9-error')
    ok('unexpected error: a sentence, no raw error, no window left open', RESULT() and len(os.listdir(T)) == 4 and not raw() and not has('Saving'), (wins(), os.listdir(T))); key('Return', d=1); shot('10-after'); ok('then the report', RESULT() and len(os.listdir(T)) == 4, (wins(), os.listdir(T))); key('Escape', d=1)
    ok('the menu entry works again', start(d)); key('Escape')
finally:
    end(); os.path.exists(o0 + '.planted.oxt') and os.remove(o0 + '.planted.oxt'); [x.kill() for x in reversed(xs)]
print(f'{len(bad)} wrong'); sys.exit(1 if bad else 0)
