"""Starts LibreOffice without a window with a profile of its own and calls the macros of the extension."""
import os, sys, time, subprocess, tempfile, shutil, uno
from com.sun.star.beans import PropertyValue
SO = os.environ.get('SOFFICE', 'soffice')
def P(n, v): p = PropertyValue(); p.Name = n; p.Value = v; return p
class Office:
    def __init__(s, oxt, port=2917, keep=None):
        s.dir = tempfile.mkdtemp(prefix='lo-pages.', dir=keep); prof = '-env:UserInstallation=' + uno.systemPathToFileUrl(s.dir + '/profile')
        env = {k: v for k, v in os.environ.items() if k != 'SAL_USE_VCLPLUGIN'}
        r = subprocess.run([os.path.join(os.path.dirname(SO), 'unopkg') if os.path.dirname(SO) else 'unopkg', 'add', '-s', '-f', prof, oxt], capture_output=True, text=True, stdin=subprocess.DEVNULL, env=env, timeout=120)
        if r.returncode: raise SystemExit('unopkg: ' + r.stdout + r.stderr)
        s.p = subprocess.Popen([SO, prof, '--headless', '--norestore', '--nologo', f'--accept=socket,host=127.0.0.1,port={port};urp;'], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        l = uno.getComponentContext(); res = l.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver', l)
        for i in range(240):
            try: s.ctx = res.resolve(f'uno:socket,host=127.0.0.1,port={port};urp;StarOffice.ComponentContext'); break
            except Exception: time.sleep(.25)
        else: raise SystemExit('LibreOffice does not answer')
        s.sm = s.ctx.ServiceManager; s.desk = s.sm.createInstanceWithContext('com.sun.star.frame.Desktop', s.ctx)
        s.prov = s.sm.createInstanceWithContext('com.sun.star.script.provider.MasterScriptProviderFactory', s.ctx).createScriptProvider('')
    def call(s, name, *a, module='Core'):
        a = tuple(uno.Any('long', x) if type(x) is int else x for x in a)   # as Basic itself passes numbers; versions before 24 make 0 of Python's short ones
        return uno.invoke(s.prov.getScript(f'vnd.sun.star.script:PagesToPictures.{module}.{name}?language=Basic&location=application'), 'invoke', (a, (), ()))[0]
    def new(s, kind, n, names=None):
        d = s.desk.loadComponentFromURL('private:factory/s' + kind, '_blank', 0, (P('Hidden', True),)); g = d.DrawPages
        while g.Count < n: g.insertNewByIndex(g.Count)
        for i in range(n):
            if names and names[i]: g.getByIndex(i).Name = names[i]
        return d
    def close(s):
        try: s.desk.terminate()
        except Exception: pass
        try: s.p.wait(20)
        except Exception: s.p.kill()
        shutil.rmtree(s.dir, ignore_errors=True)
