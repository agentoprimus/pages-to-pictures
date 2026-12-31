' Pages to Pictures: the part without a window. Every page asked for ends up in the report, as saved or as left out with a reason.
Option Explicit

Private Const MAX_SIDE = 16000
Private remark As String, done As String, waiting As Variant, reached As Long

' doc: an Impress or Draw document. format: png, jpg, svg. range: "" for all pages, or "1-3, 5, 8-".
' size: pixels across, or dots per inch if byDpi. naming: "number" or "name". replace: files that may be overwritten, one name per line.
' Gives back lines, each with fields between tabs: "saved" number file (remark) | "left" number reason | "error" text
Function ExportPages(doc As Object, folder As String, stem As String, kind As String, pages As String, wide As Long, byDpi As Boolean, glass As Boolean, naming As String, hidden As Boolean, allowed As String) As String
	Dim out As String, plan As Variant, i As Long, n As Long, note As String, files As Object, dir As String
	plan = MakePlan(doc, stem, kind, pages, naming, hidden)
	If plan(0)(0) = "error" Then ExportPages = Join(plan(0), Chr(9)) : Exit Function
	done = "" : reached = 0 : waiting = plan : dir = WithSlash(folder)
	files = CreateUnoService("com.sun.star.ucb.SimpleFileAccess")
	If Not IsFolder(files, dir) Then ExportPages = "error" & Chr(9) & "This folder does not exist: " & ConvertFromURL(dir) : Exit Function
	n = UBound(plan)
	For i = 0 To n
		If StopAsked() Then
			note = "not saved, you pressed Stop"
		ElseIf plan(i)(0) = "left" Then
			note = plan(i)(2)
		Else
			note = OnePage(doc, plan(i)(3), files, dir, plan(i)(2), kind, wide, byDpi, glass, InStr(1, Chr(10) & allowed & Chr(10), Chr(10) & plan(i)(2) & Chr(10), 0) > 0)
		End If
		If Len(out) > 0 Then out = out & Chr(10)
		If note = "" Then out = out & "saved" & Chr(9) & plan(i)(1) & Chr(9) & plan(i)(2) & IIf(remark = "", "", Chr(9) & remark) Else out = out & "left" & Chr(9) & plan(i)(1) & Chr(9) & note
		done = out : reached = i + 1
		Progress i + 1, n + 1
	Next i
	ExportPages = out
End Function

' The report as far as it got, for the case that something unexpected ends the export.
Function SoFar() As String
	Dim i As Long
	SoFar = done
	If Not IsArray(waiting) Then Exit Function
	For i = reached To UBound(waiting)
		SoFar = SoFar & IIf(SoFar = "", "", Chr(10)) & "left" & Chr(9) & waiting(i)(1) & Chr(9) & "not reached, because of the error"
	Next i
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

' One entry per page asked for: ("save", number, file name, the page itself: it stays the right one if pages are moved meanwhile) or ("left", number, reason). An error is the only entry: ("error", text)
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
			If Marks(root) Then root = root & " " & Right(String(places, "0") & k, places) ' a Mac takes "e + accent" and "é" for one name
			If root = "" Then root = SafeName(stem) & " " & Right(String(places, "0") & k, places)
			title = root : tries = 1
			Do While InStr(used, Chr(10) & LCase(title) & Chr(10)) > 0 ' two pages with one name; disks of Windows and Mac don't tell A from a
				tries = tries + 1 : title = root & " (" & tries & ")"
			Loop
			used = used & LCase(title) & Chr(10)
			plan(i) = Array("save", CStr(k), title & "." & kind, page)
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
		p = Trim(parts(i))
		If p <> "" Then
			at = InStr(p, "-")
			If at = 0 Then
				a = p : b = p
			Else
				a = Trim(Left(p, at - 1)) : b = Trim(Mid(p, at + 1))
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
Private Function OnePage(doc As Object, page As Object, files As Object, dir As String, title As String, kind As String, wide As Long, byDpi As Boolean, glass As Boolean, mayReplace As Boolean) As String
	Dim target As String, part As String, aside As Boolean, old As String, gone As Boolean, back As Boolean, inWay As Boolean, filter As Object, w As Double, h As Double, pw As Long, ph As Long, args(2) As New com.sun.star.beans.PropertyValue, fd(3) As New com.sun.star.beans.PropertyValue, got As Variant
	remark = ""
	On Error GoTo Failed
	target = dir & Encoded(title)
	If Not StillThere(doc, page) Then OnePage = "the page was deleted, or the document closed, before it was saved" : Exit Function
	If files.exists(target) And Not mayReplace Then OnePage = "a file with this name is there already: " & title : Exit Function
	If files.isFolder(target) Then OnePage = "a folder has this name: " & title : Exit Function
	w = page.Width : h = page.Height ' in 1/100 mm
	If byDpi Then pw = CLng(w / 2540 * wide) Else pw = wide
	If pw < 1 Then pw = 1
	ph = CLng(pw * h / w) : If ph < 1 Then ph = 1
	If kind <> "svg" Then OnePage = TooLarge(pw, ph, kind = "png" And glass) : If OnePage <> "" Then Exit Function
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
	If Not filter.filter(args()) Then OnePage = "LibreOffice could not write the picture. Is the disk full, or is writing not allowed in this folder?" : GoTo Clean
	If Not files.exists(part) Then OnePage = "LibreOffice wrote no picture" : Exit Function
	If files.getSize(part) = 0 Then OnePage = "LibreOffice wrote an empty picture (is the disk full?)" : GoTo Clean
	If kind <> "svg" Then
		got = PictureSize(part)
		If got(0) <> pw Or got(1) <> ph Then OnePage = "the picture came out in the wrong size (" & got(0) & " x " & got(1) & " instead of " & pw & " x " & ph & ")" : GoTo Clean
	End If
	If files.exists(target) And Not mayReplace Then OnePage = "a file with this name has appeared meanwhile: " & title : GoTo Clean
	If files.exists(target) Then ' LibreOffice's move deletes a file that is in the way first, so the old one steps aside until the new one is in place
		old = OldName(files, dir, title)
		files.move(target, dir & Encoded(old))
		aside = True
		files.move(part, target)
		aside = False
		gone = IsGone(files, dir & Encoded(old))
		If Not gone Then remark = "the old file could not be deleted and is now called " & old
	Else
		files.move(part, target)
	End If
	OnePage = ""
	Exit Function
Failed:
	OnePage = "it failed: " & Reason(Error$)
	Resume Clean
Clean:
	On Error Resume Next
	If aside Then
		back = False : inWay = True
		inWay = files.exists(target)
		If Not inWay Then
			files.move(dir & Encoded(old), target)
			back = files.exists(target)
		End If
		If Not back Then ' the old file is not back in its place: keep everything and say where it is
			OnePage = OnePage & ". Your old file is now called " & old & ", the new picture " & Mid(ConvertFromURL(part), Len(ConvertFromURL(dir)) + 1)
			Exit Function
		End If
	End If
	If part <> "" Then If files.exists(part) Then files.kill(part)
End Function

Private Function PictureSize(url As String) As Variant
	Dim p(0) As New com.sun.star.beans.PropertyValue, d As Object
	p(0).Name = "URL" : p(0).Value = url
	d = CreateUnoService("com.sun.star.graphic.GraphicProvider").queryGraphicDescriptor(p())
	PictureSize = Array(d.SizePixel.Width, d.SizePixel.Height)
End Function

' A name that explains itself, should LibreOffice be killed between two steps: "x 1 (old 123).png"
Private Function OldName(files As Object, dir As String, title As String) As String
	Dim at As Long, n As String
	at = InStrRev_(title, ".")
	Do
		n = Left(title, at - 1) & " (old " & CLng(Rnd() * 1000000000) & ")" & Mid(title, at)
	Loop While files.exists(dir & Encoded(n))
	OldName = n
End Function

Private Function IsGone(files As Object, url As String) As Boolean
	On Error Resume Next
	files.kill(url)
	IsGone = Not files.exists(url)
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
	Dim i As Long, c As String, out As String, up As String, n As Long, k As Long
	For i = 1 To Len(s)
		c = Mid(s, i, 1)
		If Asc(c) >= 0 And Asc(c) < 32 Then c = " "
		If InStr("/\:*?""<>|", c) > 0 Then c = "-"
		out = out & c
	Next i
	n = 0
	For i = 1 To Len(out) ' most disks allow 255 bytes; an ending and " (2)" must still fit
		k = Asc(Mid(out, i, 1)) : If k < 0 Then k = k + 65536
		n = n + IIf(k < 128, 1, IIf(k < 2048, 2, IIf(k >= 55296 And k <= 57343, 2, 3)))
		If i > 100 Or n > 190 Then
			If k >= 56320 And k <= 57343 Then i = i - 1 ' never half an emoji
			out = Left(out, i - 1) : Exit For
		End If
	Next i
	out = Trim(out)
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

' What LibreOffice says about an error, without its frame: the message, or else the kind of error.
Private Function Reason(s As String) As String
	Dim lines As Variant, i As Long, kind As String
	lines = Split(s, Chr(10)) : Reason = ""
	For i = 0 To UBound(lines)
		If Left(lines(i), 8) = "Message:" Then Reason = Trim(Mid(lines(i), 9))
		If Left(lines(i), 5) = "Type:" Then kind = Trim(Mid(lines(i), 6))
	Next i
	If Reason = "" And kind <> "" Then Reason = Mid(kind, InStrRev_(kind, ".") + 1)
	If Reason = "" Then Reason = Trim(lines(0))
	If Right(Reason, 1) = "." Then Reason = Left(Reason, Len(Reason) - 1)
End Function

Private Function InStrRev_(s As String, c As String) As Long
	Dim i As Long
	InStrRev_ = 0
	For i = 1 To Len(s)
		If Mid(s, i, 1) = c Then InStrRev_ = i
	Next i
End Function

Private Function StillThere(doc As Object, page As Object) As Boolean
	On Error Resume Next
	StillThere = False
	StillThere = EqualUnoObjects(doc.DrawPages.getByIndex(page.Number - 1), page)
End Function

' "" or why a picture of this size is not possible. LibreOffice shrinks transparent ones above 2^24 pixels without a word.
Function TooLarge(w As Long, h As Long, glass As Boolean) As String
	TooLarge = ""
	If w > MAX_SIDE Or h > MAX_SIDE Then TooLarge = "the picture would be too large: " & w & " x " & h & " pixels, at most " & MAX_SIDE & " are possible" : Exit Function
	If glass And CDbl(w) * h > 16777216 Then TooLarge = "too large for a transparent background: " & w & " x " & h & " pixels are more than 16.7 million. Choose a smaller size, or white"
End Function

Private Function Marks(s As String) As Boolean
	Dim i As Long, k As Long
	Marks = False
	For i = 1 To Len(s)
		k = Asc(Mid(s, i, 1)) : If k < 0 Then k = k + 65536
		If (k >= 768 And k <= 879) Or (k >= 4449 And k <= 4607) Or k = 12441 Or k = 12442 Then Marks = True : Exit Function
	Next i
End Function

' Numbers of the pages asked for that carry something on a hidden layer, as "2, 5 to 9". LibreOffice puts it into the picture although the screen doesn't show it.
Function OnHiddenLayers(doc As Object, pages As String, hidden As Boolean) As String
	Dim names As String, m As Object, i As Long, plan As Variant, out As String, k As Long, from As Long, till As Long, parts As Long, hit As Boolean
	OnHiddenLayers = "" : names = Chr(10) : m = doc.LayerManager
	For i = 0 To m.Count - 1
		If Not m.getByIndex(i).IsVisible Then names = names & m.getByIndex(i).Name & Chr(10)
	Next i
	If names = Chr(10) Then Exit Function
	plan = MakePlan(doc, "x", "png", pages, "number", hidden)
	For i = 0 To UBound(plan) + 1
		hit = False : k = 0
		If i <= UBound(plan) Then
			If plan(i)(0) = "save" Then k = plan(i)(1) : hit = PageOn(plan(i)(3), names)
		End If
		If from > 0 And (Not hit Or k <> till + 1) Then
			parts = parts + 1
			If parts <= 12 Then out = out & IIf(out = "", "", ", ") & IIf(from = till, from, from & " to " & till)
			from = 0
		End If
		If hit Then
			If from = 0 Then from = k
			till = k
		End If
	Next i
	If parts > 12 Then out = out & " and others"
	OnHiddenLayers = out
End Function

Private Function PageOn(page As Object, names As String) As Boolean
	Dim master As Boolean
	PageOn = AnyOn(page, names)
	If PageOn Then Exit Function
	master = True
	If page.PropertySetInfo.hasPropertyByName("IsBackgroundObjectsVisible") Then master = page.IsBackgroundObjectsVisible
	If master Then PageOn = AnyOn(page.MasterPage, names)
End Function

Private Function AnyOn(shapes As Object, names As String) As Boolean
	Dim i As Long, s As Object
	AnyOn = False
	For i = 0 To shapes.Count - 1
		s = shapes.getByIndex(i)
		If InStr(1, names, Chr(10) & s.LayerName & Chr(10), 0) > 0 Then
			If s.Visible Then AnyOn = True : Exit Function
		End If
		If s.supportsService("com.sun.star.drawing.GroupShape") Then
			If AnyOn(s, names) Then AnyOn = True : Exit Function
		End If
	Next i
End Function
