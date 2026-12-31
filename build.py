#!/usr/bin/env python3
"""Builds dist/pages-to-pictures-VERSION.oxt from src/. Same input, same bytes."""
import os, sys, zipfile
from xml.sax.saxutils import escape, quoteattr as q
here = os.path.dirname(os.path.abspath(__file__)); V = open(here + '/VERSION').read().strip(); LIB = 'PagesToPictures'; ID = 'io.github.agentoprimus.pages-to-pictures'
MACRO = 'vnd.sun.star.script:' + LIB + '.Ui.%s?language=Basic&location=application'
HEAD = '<?xml version="1.0" encoding="UTF-8"?>\n'

def ctl(kind, id, x, y, w, h, text=None, ev=None, **a):
    s = f'<dlg:{kind} dlg:id="{id}" dlg:tab-index="%d" dlg:left="{x}" dlg:top="{y}" dlg:width="{w}" dlg:height="{h}"'
    if text is not None: s += f' dlg:value={q(str(text))}'
    for k, v in a.items(): s += f' dlg:{k.replace("_", "-")}={q(str(v))}'
    e = ''.join(f'<script:event script:event-name="{n}" script:macro-name={q(MACRO % m)} script:language="Script"/>' for n, m in (ev or {}).items())
    return s + (f'>{e}</dlg:{kind}>' if e else '/>')

def dialog(id, title, w, h, rows, closeable=True):
    n = 0; out = []
    for r in rows:
        group = isinstance(r, list); part = []
        for c in (r if group else [r]): part.append(c.replace('%d', str(n), 1)); n += 1
        out.append('<dlg:radiogroup>' + ''.join(part) + '</dlg:radiogroup>' if group else part[0])
    return (HEAD + '<!DOCTYPE dlg:window PUBLIC "-//OpenOffice.org//DTD OfficeDocument 1.0//EN" "dialog.dtd">\n'
        f'<dlg:window xmlns:dlg="http://openoffice.org/2000/dialog" xmlns:script="http://openoffice.org/2000/script" dlg:id="{id}" dlg:left="80" dlg:top="40" dlg:width="{w}" dlg:height="{h}" dlg:closeable="{str(closeable).lower()}" dlg:moveable="true" dlg:title={q(title)}>'
        '<dlg:bulletinboard>' + '\n'.join(out) + '</dlg:bulletinboard></dlg:window>')

CH = {'on-itemstatechange': 'Changed'}; T = {'on-textchange': 'Changed'}
L, F, W, R, B = 10, 66, 290, 12, 17  # left edge, where the fields start, width of the window, height of a line, of a field or button
def label(id, y, text, h=R): return ctl('text', id, L, y, F - L - 4, h, text, valign='center')
window = dialog('Window', 'Save pages as pictures', W, 258, [
    label('L1', 10, 'Folder', B), ctl('textfield', 'Folder', F, 10, 154, B), ctl('button', 'Browse', 226, 10, 54, B, '~Browse...', {'on-performaction': 'Browse'}),
    label('L2', 32, 'File name', B), ctl('textfield', 'Stem', F, 32, 154, B, None, T),
    label('L3', 58, 'Pages'),
    [ctl('radio', 'All', F, 58, 150, R, '~All pages', CH, checked='true'),
     ctl('radio', 'Some', F, 75, 50, R, '~Only', CH, checked='false')],
    ctl('textfield', 'Pages', 118, 72, 102, B, None, T), ctl('text', 'L4', 226, 72, 56, B, '1-3, 5, 8-', valign='center', nolabel='true'),
    ctl('checkbox', 'Hidden', F, 92, 150, R, '~Hidden slides too', CH, checked='false'),
    label('L5', 112, 'Format'),
    [ctl('radio', 'Png', F, 112, 40, R, '~PNG', CH, checked='true'), ctl('radio', 'Jpg', 108, 112, 40, R, '~JPG', CH, checked='false'), ctl('radio', 'Svg', 150, 112, 40, R, 'S~VG', CH, checked='false')],
    label('L6', 130, 'Background'),
    [ctl('radio', 'White', F, 130, 40, R, '~White', CH, checked='true'), ctl('radio', 'Glass', 108, 130, 90, R, '~Transparent', CH, checked='false')],
    label('L7', 149, 'Size', B), ctl('textfield', 'Size', F, 149, 38, B, '1920', T, maxlength=6),
    ('<dlg:menulist dlg:id="Unit" dlg:tab-index="%d" dlg:left="108" dlg:top="149" dlg:width="84" dlg:height="17" dlg:spin="true">'
     '<dlg:menupopup><dlg:menuitem dlg:value="pixels wide"/><dlg:menuitem dlg:value="dpi"/></dlg:menupopup>'
     f'<script:event script:event-name="on-itemstatechange" script:macro-name={q(MACRO % "Changed")} script:language="Script"/></dlg:menulist>'),
    ctl('text', 'Info', F, 173, 214, 20, '', multiline='true', nolabel='true'),
    label('L8', 197, 'Names'),
    [ctl('radio', 'ByNumber', F, 197, 60, R, 'N~umbers', CH, checked='true'), ctl('radio', 'ByName', 130, 197, 90, R, 'Page na~mes', CH, checked='false')],
    ctl('text', 'Example', F, 211, 214, R, '', valign='center', nolabel='true'),
    ctl('button', 'Ok', 166, 232, 54, B, '~Save', button_type='ok', default='true'),
    ctl('button', 'Cancel', 226, 232, 54, B, 'Cancel', button_type='cancel')])
working = dialog('Working', 'Saving pictures', 180, 66, [
    ctl('text', 'Text', 10, 8, 160, 12, '', nolabel='true'),
    ctl('progressmeter', 'Bar', 10, 23, 160, 10, 0),
    ctl('button', 'Stop', 63, 41, 54, B, '~Stop', {'on-performaction': 'StopClicked', 'on-keydown': 'StopKey'})], False)
result = dialog('Result', 'Pages to Pictures', 250, 148, [
    ctl('text', 'Text', 10, 8, 230, R, '', nolabel='true'),
    ctl('text', 'Where', 10, 22, 230, 22, '', multiline='true', nolabel='true'),
    ctl('textfield', 'Left', 10, 48, 230, 68, None, None, multiline='true', readonly='true', vscroll='true'),
    ctl('button', 'Open', 122, 122, 58, B, '~Open folder', button_type='ok'),
    ctl('button', 'Close', 186, 122, 54, B, 'Close', button_type='cancel', default='true')])

def module(name): return (HEAD + '<!DOCTYPE script:module PUBLIC "-//OpenOffice.org//DTD OfficeDocument 1.0//EN" "module.dtd">\n'
    f'<script:module xmlns:script="http://openoffice.org/2000/script" script:name="{name}" script:language="StarBasic">' + escape(open(f'{here}/src/{name}.bas', encoding='utf-8').read()) + '</script:module>')
def lib(names): return (HEAD + '<!DOCTYPE library:library PUBLIC "-//OpenOffice.org//DTD OfficeDocument 1.0//EN" "library.dtd">\n'
    f'<library:library xmlns:library="http://openoffice.org/2000/library" library:name="{LIB}" library:readonly="false" library:passwordprotected="false">' + ''.join(f'<library:element library:name="{n}"/>' for n in names) + '</library:library>')

import json
texts = json.load(open(here + '/src/texts.json', encoding='utf-8')); LANGS = list(texts['folder'])
def bas(t): return '"' + t.replace('"', '""') + '"'
def table():   # one function per language: a Basic procedure has its limits
    out = ["' Made by build.py from src/texts.json. Do not edit.", 'Option Explicit', 'Private lang As String', '', "' The text KEY in the language of LibreOffice, with %1 to %4 filled in. English where there is no translation.",
        'Function T(key As String, Optional a, Optional b, Optional c, Optional d) As String', '\tDim i As Long, s As String', '\tIf lang = "" Then lang = Language()', '\tSelect Case lang']
    out += [f'\t\tCase "{l}" : T = T_{l}(key)' for l in LANGS if l != 'en'] + ['\tEnd Select', '\tIf T = "" Then T = T_en(key)', '\ts = T : T = ""',
        '\tFor i = 1 To Len(s) \' not with Replace: a file name may contain %1 itself', '\t\tIf Mid(s, i, 1) = "%" And InStr("1234", Mid(s & " ", i + 1, 1)) > 0 Then', '\t\t\ti = i + 1',
        '\t\t\tSelect Case Mid(s, i, 1)'] + [f'\t\t\t\tCase "{n}" : T = T & {v}' for n, v in zip('1234', 'abcd')] + ['\t\t\tEnd Select', '\t\tElse', '\t\t\tT = T & Mid(s, i, 1)', '\t\tEnd If', '\tNext i', 'End Function', '',
        'Function Language() As String', '\tDim p(0) As New com.sun.star.beans.PropertyValue', '\tLanguage = "en"', '\tOn Error Resume Next', '\tp(0).Name = "nodepath" : p(0).Value = "/org.openoffice.Setup/L10N"',
        '\tLanguage = LCase(Left(CreateUnoService("com.sun.star.configuration.ConfigurationProvider").createInstanceWithArguments("com.sun.star.configuration.ConfigurationAccess", p()).getByName("ooLocale"), 2))', '\tIf Language = "" Then Language = "en"', 'End Function', '']
    for l in LANGS: out += [f'Function T_{l}(key As String) As String', '\tSelect Case key'] + [f'\t\tCase "{k}" : T_{l} = {bas(v[l])}' for k, v in texts.items() if k not in ('about', 'menu_s', 'menu_p')] + ['\tEnd Select', 'End Function', '']
    return '\n'.join(out)
open(here + '/src/Texts.bas', 'w', encoding='utf-8').write(table())
XL = lambda l: {'en': 'en-US', 'pt': 'pt-BR'}.get(l, l)

BOTH = 'com.sun.star.presentation.PresentationDocument,com.sun.star.drawing.DrawingDocument'
def prop(n, v): return f'<prop oor:name="{n}" oor:type="xs:string"><value>{escape(v)}</value></prop>'
def merge(id, ctx, title): return (f'<node oor:name="{id}" oor:op="replace">' + prop('MergePoint', '.uno:PickList\\.uno:ExportTo') + prop('MergeCommand', 'AddAfter') + prop('MergeFallback', 'AddPath') + prop('MergeContext', ctx) +
    '<node oor:name="MenuItems"><node oor:name="m1" oor:op="replace">' + prop('Context', ctx) + prop('URL', MACRO % 'Main') + '<prop oor:name="Title" oor:type="xs:string">' + "".join(f'<value xml:lang="{x}">{escape(texts[title][l])}</value>' for l in LANGS for x in ([XL(l), "pt"] if l == "pt" else [XL(l)])) + '</prop>' + prop('Target', '_self') + '</node></node></node>')
addons = (HEAD + '<oor:component-data xmlns:oor="http://openoffice.org/2001/registry" xmlns:xs="http://www.w3.org/2001/XMLSchema" oor:name="Addons" oor:package="org.openoffice.Office"><node oor:name="AddonUI"><node oor:name="OfficeMenuBarMerging">'
    f'<node oor:name="{ID}" oor:op="replace">' + merge('impress', BOTH.split(',')[0], 'menu_s') + merge('draw', BOTH.split(',')[1], 'menu_p') + '</node></node></node></oor:component-data>')
manifest = (HEAD + '<manifest:manifest xmlns:manifest="http://openoffice.org/2001/manifest">'
    f'<manifest:file-entry manifest:full-path="{LIB}/" manifest:media-type="application/vnd.sun.star.basic-library"/>'
    '<manifest:file-entry manifest:full-path="Addons.xcu" manifest:media-type="application/vnd.sun.star.configuration-data"/></manifest:manifest>')
description = (HEAD + f'<description xmlns="http://openoffice.org/extensions/description/2006" xmlns:d="http://openoffice.org/extensions/description/2006" xmlns:xlink="http://www.w3.org/1999/xlink"><identifier value="{ID}"/><version value="{V}"/>'
    '<display-name><name lang="en">Pages to Pictures</name></display-name><publisher><name xlink:href="https://github.com/agentoprimus" lang="en">Agent Oprimus</name></publisher>'
    '<extension-description>' + ''.join(f'<src xlink:href="description/{l}.txt" lang="{l}"/>' for l in LANGS) + '</extension-description></description>')
files = {'META-INF/manifest.xml': manifest, 'description.xml': description, **{f'description/{l}.txt': texts['about'][l] for l in LANGS}, 'Addons.xcu': addons,
    f'{LIB}/script.xlb': lib(['Core', 'Ui', 'Texts']), f'{LIB}/dialog.xlb': lib(['Window', 'Working', 'Result']), f'{LIB}/Core.xba': module('Core'), f'{LIB}/Ui.xba': module('Ui'), f'{LIB}/Texts.xba': module('Texts'),
    f'{LIB}/Window.xdl': window, f'{LIB}/Working.xdl': working, f'{LIB}/Result.xdl': result}
import xml.dom.minidom
for n, t in files.items():
    if not n.endswith('.txt'): xml.dom.minidom.parseString(t.encode())
os.makedirs(here + '/dist', exist_ok=True); out = f'{here}/dist/pages-to-pictures-{V}.oxt'
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
    for n, t in files.items():
        i = zipfile.ZipInfo(n, (2026, 1, 1, 0, 0, 0)); i.compress_type = zipfile.ZIP_DEFLATED; i.external_attr = 0o644 << 16; z.writestr(i, t.encode())
print(out, os.path.getsize(out), 'bytes')
