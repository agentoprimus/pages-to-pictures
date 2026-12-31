' Pages to Pictures: the part without a window. Every page asked for ends up in the report, as saved or as left out with a reason.
Option Explicit

Private Const MAX_SIDE = 16000

' doc: an Impress or Draw document. format: png, jpg, svg. range: "" for all pages, or "1-3, 5, 8-".
' size: pixels across, or dots per inch if byDpi. naming: "number" or "name". replace: files that may be overwritten, one name per line.
' Gives back lines, each with fields between tabs: "saved" number file | "left" number reason | "error" text
Function ExportPages(doc As Object, folder As String, stem As String, kind As String, pages As String, wide As Long, byDpi As Boolean, glass As Boolean, naming As String, hidden As Boolean, allowed As String) As String
	Dim out As String, plan As Variant, i As Long, n As Long, note As String, files As Object, dir As String
	plan = MakePlan(doc, stem, kind, pages, naming, hidden)
	If plan(0)(0) = "error" Then ExportPages = Join(plan(0), Chr(9)) : Exit Function
	dir = WithSlash(folder)
	files = CreateUnoService("com.sun.star.ucb.SimpleFileAccess")
	If Not IsFolder(files, dir) Then ExportPages = "error" & Chr(9) & "This folder does not exist: " & ConvertFromURL(dir) : Exit Function
	n = UBound(plan)
	For i = 0 To n
		If StopAsked() Then
			note = "not saved, you pressed Stop"
		ElseIf plan(i)(0) = "left" Then
			note = plan(i)(2)
		Else
			note = OnePage(doc.DrawPages.getByIndex(CLng(plan(i)(1)) - 1), files, dir, plan(i)(2), kind, wide, byDpi, glass, InStr(Chr(10) & allowed & Chr(10), Chr(10) & plan(i)(2) & Chr(10)) > 0)
		End If
		If Len(out) > 0 Then out = out & Chr(10)
		If note = "" Then out = out & "saved" & Chr(9) & plan(i)(1) & Chr(9) & plan(i)(2) Else out = out & "left" & Chr(9) & plan(i)(1) & Chr(9) & note
		Progress i + 1, n + 1
	Next i
	ExportPages = out
End Function

' Names of the files this export would write and that are there already, one per line.
Function Existing(doc As Object, folder As String, stem As String, kind As String, pages As String, naming As String, hidden As Boolean) As String
	Dim plan As Variant, i As Long, files As Object, out As String, dir As String
	dir = WithSlash(folder)
	plan = MakePlan(doc, stem, kind, pages, naming, hidden)
	files = CreateUnoService("com.sun.star.ucb.SimpleFileAccess")
	For i = 0 To UBound(plan)
		If plan(i)(0) = "save" Then
			If files.exists(dir & Encoded(plan(i)(2))) Then
				If Len(out) > 0 Then out = out & Chr(10)
				out = out & plan(i)(2)
			End If
		End If
	Next i
	Existing = out
End Function

' One entry per page asked for: ("save", number, file name) or ("left", number, reason). An error is the only entry: ("error", text)
Function MakePlan(doc As Object, stem As String, kind As String, pages As String, naming As String, hidden As Boolean) As Variant
	Dim count As Long, wanted As Variant, i As Long, k As Long, plan() As Variant, used As String, title As String, root As String, places As Long, page As Object, tries As Long
	count = doc.DrawPages.Count
	wanted = ParseRange(pages, count)
	If VarType(wanted) = 8 Then MakePlan = Array(Array("error", wanted)) : Exit Function
	places = Len(CStr(count)) : used = Chr(10)
	ReDim plan(UBound(wanted))
	For i = 0 To UBound(wanted)
		k = wanted(i)
		page = doc.DrawPages.getByIndex(k - 1)
		If Not hidden And IsHidden(page) Then
			plan(i) = Array("left", CStr(k), "hidden slide")
		Else
			root = ""
			If naming = "name" Then root = SafeName(page.Name)
			If root = "" Then root = SafeName(stem & " " & Right(String(places, "0") & k, places))
			title = root : tries = 1
			Do While InStr(used, Chr(10) & LCase(title) & Chr(10)) > 0 ' two pages with one name; disks of Windows and Mac don't tell A from a
				tries = tries + 1 : title = root & " (" & tries & ")"
			Loop
			used = used & LCase(title) & Chr(10)
			plan(i) = Array("save", CStr(k), title & "." & kind)
		End If
	Next i
	MakePlan = plan
End Function

' The pages of "1-3, 5, 8-" as numbers in this order, each once; a text if it cannot be understood.
Function ParseRange(pages As String, count As Long) As Variant
	Dim parts As Variant, i As Long, k As Long, p As String, a As String, b As String, at As Long, x As Long, y As Long, list() As Long, n As Long, seen As String
	If Trim(pages) = "" Then pages = "1-"
	parts = Split(Replace(Replace(pages, ";", ","), Chr(8211), "-"), ",")
	n = -1 : seen = ","
	For i = 0 To UBound(parts)
		p = Replace(parts(i), " ", "")
		If p <> "" Then
			at = InStr(p, "-")
			If at = 0 Then
				a = p : b = p
			Else
				a = Left(p, at - 1) : b = Mid(p, at + 1)
				If a = "" And b = "" Then ParseRange = "I don't understand """ & Trim(parts(i)) & """. Write pages like this: 1-3, 5, 8-" : Exit Function
				If a = "" Then a = "1"
				If b = "" Then b = CStr(count)
			End If
			If Not Digits(a) Or Not Digits(b) Then ParseRange = "I don't understand """ & Trim(parts(i)) & """. Write pages like this: 1-3, 5, 8-" : Exit Function
			x = CLng(a) : y = CLng(b)
			If x < 1 Or y < 1 Or x > count Or y > count Then ParseRange = "There is no page " & IIf(x < 1 Or x > count, x, y) & ". This document has " & count & IIf(count = 1, " page.", " pages.") : Exit Function
			If x > y Then ParseRange = """" & Trim(parts(i)) & """ runs backwards. Write the smaller number first." : Exit Function
			For k = x To y
				If InStr(seen, "," & k & ",") = 0 Then
					n = n + 1 : ReDim Preserve list(n) : list(n) = k : seen = seen & k & ","
				End If
			Next k
		End If
	Next i
	If n < 0 Then ParseRange = "No pages are given." Else ParseRange = list
End Function

Private Function Digits(s As String) As Boolean
	Dim i As Long
	Digits = Len(s) > 0 And Len(s) < 7
	For i = 1 To Len(s)
		If InStr("0123456789", Mid(s, i, 1)) = 0 Then Digits = False
	Next i
End Function

' "" if the picture is there, otherwise the reason. The picture gets its real name only when it is complete.
Private Function OnePage(page As Object, files As Object, dir As String, title As String, kind As String, wide As Long, byDpi As Boolean, glass As Boolean, mayReplace As Boolean) As String
	Dim target As String, part As String, filter As Object, w As Double, h As Double, pw As Long, ph As Long, args(2) As New com.sun.star.beans.PropertyValue, fd(3) As New com.sun.star.beans.PropertyValue, got As Variant
	On Error GoTo Failed
	target = dir & Encoded(title)
	If files.exists(target) And Not mayReplace Then OnePage = "a file with this name is there already: " & title : Exit Function
	If files.isFolder(target) Then OnePage = "a folder has this name: " & title : Exit Function
	w = page.Width : h = page.Height ' in 1/100 mm
	If byDpi Then pw = CLng(w / 2540 * wide) Else pw = wide
	If pw < 1 Then pw = 1
	ph = CLng(pw * h / w) : If ph < 1 Then ph = 1
	If kind <> "svg" And (pw > MAX_SIDE Or ph > MAX_SIDE) Then OnePage = "the picture would be too large (" & pw & " x " & ph & " pixels, at most " & MAX_SIDE & " are possible)" : Exit Function
	part = dir & Encoded(TempName(files, dir))
	filter = CreateUnoService("com.sun.star.drawing.GraphicExportFilter")
	filter.setSourceDocument(page)
	args(0).Name = "URL" : args(0).Value = part
	args(1).Name = "MediaType" : args(1).Value = IIf(kind = "png", "image/png", IIf(kind = "jpg", "image/jpeg", "image/svg+xml"))
	If kind <> "svg" Then
		fd(0).Name = "PixelWidth" : fd(0).Value = pw
		fd(1).Name = "PixelHeight" : fd(1).Value = ph
		If kind = "png" Then
			fd(2).Name = "Translucent" : fd(2).Value = CLng(IIf(glass, 1, 0))
		Else
			fd(2).Name = "Quality" : fd(2).Value = CLng(92)
		End If
		fd(3).Name = "Compression" : fd(3).Value = CLng(6)
		args(2).Name = "FilterData" : args(2).Value = fd()
	End If
	If Not filter.filter(args()) Then OnePage = "LibreOffice could not write the picture" : GoTo Clean
	If Not files.exists(part) Then OnePage = "LibreOffice wrote no picture" : Exit Function
	If files.getSize(part) = 0 Then OnePage = "LibreOffice wrote an empty picture (is the disk full?)" : GoTo Clean
	If kind <> "svg" Then
		got = PictureSize(part)
		If got(0) <> pw Or got(1) <> ph Then OnePage = "the picture came out in the wrong size (" & got(0) & " x " & got(1) & " instead of " & pw & " x " & ph & ")" : GoTo Clean
	End If
	If files.exists(target) And Not mayReplace Then OnePage = "a file with this name has appeared meanwhile: " & title : GoTo Clean
	files.move(part, target) ' takes the place of the old file in one step: it is never deleted first
	OnePage = ""
	Exit Function
Failed:
	OnePage = "it failed: " & FirstLine(Error$)
	Resume Clean
Clean:
	On Error Resume Next
	If part <> "" Then If files.exists(part) Then files.kill(part)
End Function

Private Function PictureSize(url As String) As Variant
	Dim p(0) As New com.sun.star.beans.PropertyValue, d As Object
	p(0).Name = "URL" : p(0).Value = url
	d = CreateUnoService("com.sun.star.graphic.GraphicProvider").queryGraphicDescriptor(p())
	PictureSize = Array(d.SizePixel.Width, d.SizePixel.Height)
End Function

Private Function TempName(files As Object, dir As String) As String
	Dim n As String
	Do
		n = "~pages-to-pictures-" & CLng(Rnd() * 1000000000) & ".tmp"
	Loop While files.exists(dir & n)
	TempName = n
End Function

' A name every system accepts: no / \ : * ? " < > | or control characters, no dot or blank at the ends, not CON or NUL, at most 100 characters.
Function SafeName(s As String) As String
	Dim i As Long, c As String, out As String, up As String
	For i = 1 To Len(s)
		c = Mid(s, i, 1)
		If Asc(c) >= 0 And Asc(c) < 32 Then c = " "
		If InStr("/\:*?""<>|", c) > 0 Then c = "-"
		out = out & c
	Next i
	out = Trim(Left(out, 100))
	Do While Len(out) > 0 And (Right(out, 1) = "." Or Right(out, 1) = " ") : out = Left(out, Len(out) - 1) : Loop
	Do While Len(out) > 0 And (Left(out, 1) = "." Or Left(out, 1) = " ") : out = Mid(out, 2) : Loop
	up = UCase(out) : If InStr(up, ".") > 0 Then up = Left(up, InStr(up, ".") - 1)
	If InStr("|CON|PRN|AUX|NUL|COM1|COM2|COM3|COM4|COM5|COM6|COM7|COM8|COM9|LPT1|LPT2|LPT3|LPT4|LPT5|LPT6|LPT7|LPT8|LPT9|", "|" & up & "|") > 0 And up <> "" Then out = "_" & out
	SafeName = out
End Function

' A file name as part of a file: address. ConvertToURL would read it as a path.
Function Encoded(title As String) As String
	Dim t As String
	t = ConvertToURL(IIf(GetPathSeparator() = "\", "C:\x\", "/x/") & title)
	Encoded = Mid(t, InStr(t, "/x/") + 3)
End Function

Private Function WithSlash(folder As String) As String
	WithSlash = ConvertToURL(folder)
	If Right(WithSlash, 1) <> "/" Then WithSlash = WithSlash & "/"
End Function

Private Function IsFolder(files As Object, url As String) As Boolean
	On Error Resume Next
	IsFolder = False
	IsFolder = files.isFolder(url)
End Function

Private Function IsHidden(page As Object) As Boolean
	IsHidden = False
	If page.PropertySetInfo.hasPropertyByName("Visible") Then IsHidden = Not page.Visible
End Function

Private Function FirstLine(s As String) As String
	Dim at As Long
	FirstLine = Trim(s) : at = InStr(FirstLine, Chr(10))
	If at > 0 Then FirstLine = Trim(Left(FirstLine, at - 1))
End Function
