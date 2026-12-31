#!/usr/bin/python3
"""Linux only: opens the window in every language and takes pictures: python3 test/languages.py EXTENSION.oxt FOLDER. Needs LibreOffice's language packs."""
import os, sys, time, subprocess, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ['DISPLAY'] = ':94'; import lo, uno
here = os.path.dirname(os.path.abspath(__file__)); X = json.load(open(here + '/../src/texts.json', encoding='utf-8')); bad = 0; out = sys.argv[2]; os.makedirs(out, exist_ok=True)
def sh(*c): return subprocess.run(c, capture_output=True, text=True, timeout=20).stdout.strip()
def wins(): return [n for n in (sh('xdotool', 'getwindowname', w) for w in sh('xdotool', 'search', '--onlyvisible', '--name', '.').split()) if n]
def until(f, s):
    for i in range(int(s * 5)):
        if f(): return True
        time.sleep(.2)
    return False
xs = [subprocess.Popen(['Xvfb', ':94', '-screen', '0', '1280x900x24'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)]; time.sleep(1); xs.append(subprocess.Popen(['openbox'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
try:
    for l in (sys.argv[3].split(',') if len(sys.argv) > 3 else X['folder']):
        o = lo.Office(sys.argv[1], port=2920)
        cp = o.sm.createInstanceWithContext('com.sun.star.configuration.ConfigurationProvider', o.ctx); c = cp.createInstanceWithArguments('com.sun.star.configuration.ConfigurationUpdateAccess', (lo.P('nodepath', '/org.openoffice.Office.Linguistic/General'),)); c.UILocale = {'en': 'en-US', 'pt': 'pt-BR'}.get(l, l); c.commitChanges(); o.desk.terminate(); o.p.wait(20)
        def begin(gui):
            env = dict(os.environ); gui and env.update(SAL_USE_VCLPLUGIN='gtk3'); o.p = subprocess.Popen(['soffice', '-env:UserInstallation=file://' + o.dir + '/profile', '--norestore', '--nologo', '--nofirststartwizard', '--accept=socket,host=127.0.0.1,port=2920;urp;'], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            lc = uno.getComponentContext(); res = lc.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver', lc)
            for i in range(240):
                try: o.ctx = res.resolve('uno:socket,host=127.0.0.1,port=2920;urp;StarOffice.ComponentContext'); break
                except Exception: time.sleep(.25)
            o.sm = o.ctx.ServiceManager; o.desk = o.sm.createInstanceWithContext('com.sun.star.frame.Desktop', o.ctx)
        begin(True); d = o.desk.loadComponentFromURL('private:factory/simpress', '_blank', 0, ())
        while d.DrawPages.Count < 12: d.DrawPages.insertNewByIndex(0)
        d.DrawPages.getByIndex(4).Visible = False; time.sleep(3); sh('xdotool', 'key', 'Escape'); ok = False
        for y in (415, 398, 432, 382, 448):
            sh('xdotool', 'mousemove', '14', '27', 'click', '1'); time.sleep(1); y == 415 and sh('import', '-window', 'root', f'{out}/{l}-0menu.png'); sh('xdotool', 'mousemove', '100', str(y), 'click', '1')
            if until(lambda: X['win_s'][l] in wins(), 3): ok = True; break
            sh('xdotool', 'key', 'Escape', 'Escape'); time.sleep(.5)
        sh('import', '-window', 'root', f'{out}/{l}-1window.png'); sh('xdotool', 'key', 'ctrl+a'); sh('xdotool', 'type', o.dir); time.sleep(.3); sh('xdotool', 'key', 'Return'); done = until(lambda: 'Pages to Pictures' in wins(), 25); time.sleep(.5); sh('import', '-window', 'root', f'{out}/{l}-2result.png')
        n = len([f for f in os.listdir(o.dir) if f.endswith('.png')]); good = ok and done and n == 11; bad += not good; print('ok  ' if good else 'BAD ', l, X['win_s'][l], n, 'pictures', '' if good else wins(), flush=True)
        o.p.kill(); sh('sh', '-c', "ps -eo pid,args | grep '[s]office.bin.*" + o.dir + "' | awk '{print $1}' | xargs -r kill -9"); o.close()
finally: [x.kill() for x in reversed(xs)]
sys.exit(bad > 0)
