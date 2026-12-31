"""Copies of the extension with a planted fault, to see that the tests and the program notice."""
import zipfile
def plant(oxt, out, old, new, part='PagesToPictures/Core.xba'):
    with zipfile.ZipFile(oxt) as a, zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as b:
        for n in a.namelist():
            t = a.read(n)
            if n == part: assert t.decode().count(old) >= 1, old; t = t.decode().replace(old, new).encode()
            b.writestr(n, t)
    return out
