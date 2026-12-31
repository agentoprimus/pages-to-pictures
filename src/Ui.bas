' Pages to Pictures: the window.
Option Explicit

Private box As Object, bar As Object, stopNow As Boolean, running As Boolean, doc As Object
' what was chosen last, until LibreOffice is closed. Global, because LibreOffice forgets Private ones after every run.
Global ptpKind As Long, ptpSize As String, ptpUnit As Long, ptpGlass As Long, ptpNaming As Long, ptpHidden As Long, ptpChosen As Boolean

Sub Main()
	Dim result As String, folder As String, word As String, problem As String
	If Not IsNull(box) Then Exit Sub ' the window is open already
	running = False
	doc = StarDesktop.CurrentComponent
	If IsNull(doc) Then Exit Sub
	If Not (HasUnoInterfaces(doc, "com.sun.star.drawing.XDrawPagesSupplier") And (doc.supportsService("com.sun.star.presentation.PresentationDocument") Or doc.supportsService("com.sun.star.drawing.DrawingDocument"))) Then
		MsgBox "This works with presentations and drawings.", 48, "Pages to Pictures" : Exit Sub
	End If
	word = IIf(doc.supportsService("com.sun.star.presentation.PresentationDocument"), "slide", "page")
	On Error GoTo Failed
	DialogLibraries.loadLibrary("PagesToPictures")
	box = CreateUnoDialog(DialogLibraries.PagesToPictures.Window)
	Prepare
	Do While box.execute() = 1
		folder = box.getControl("Folder").Text
		result = Run(folder)
		If result <> "" Then
			If Left(result, 6) = "error" & Chr(9) Then
				MsgBox Mid(result, 7), 48, "Pages to Pictures"
			Else
				Exit Do
			End If
		End If
	Loop
	Remember
	box.dispose() : box = Nothing
	If result <> "" And Left(result, 6) <> "error" & Chr(9) Then ShowResult(result, folder, word)
	doc = Nothing
	Exit Sub
Failed:
	problem = Error$
	Resume Clean
Clean:
	On Error Resume Next
	If Not IsNull(bar) Then bar.dispose()
	If Not IsNull(box) Then box.dispose()
	bar = Nothing : box = Nothing : doc = Nothing
	If running Then result = SoFar() Else result = ""
	MsgBox "Something went wrong, sorry: " & problem & IIf(result = "", "", Chr(10) & Chr(10) & "The next window shows what was done until then."), 16, "Pages to Pictures"
	If result <> "" Then ShowResult(result, folder, word)
End Sub

Private Sub Prepare()
	Dim path As String, slides As Boolean, page As Object
	slides = doc.supportsService("com.sun.star.presentation.PresentationDocument")
	box.getControl("Stem").Text = SafeName(PlainTitle())
	box.getControl("Folder").Text = StartFolder()
	If slides Then
		box.Title = "Save slides as pictures" : box.getControl("All").Label = "~All " & doc.DrawPages.Count & " slides"
		box.getControl("ByName").Label = "Slide na~mes" : box.getControl("L3").Text = "Slides"
	Else
		box.Title = "Save pages as pictures" : box.getControl("All").Label = "~All " & doc.DrawPages.Count & " pages"
		box.getControl("Hidden").setVisible(False)
	End If
	If doc.DrawPages.Count = 1 Then box.getControl("All").Label = IIf(slides, "The slide", "The page")
	page = doc.DrawPages.getByIndex(0)
	If ptpChosen Then
		box.getControl(Array("Png", "Jpg", "Svg")(ptpKind)).State = True
		box.getControl("Size").Text = ptpSize : box.getControl("Unit").selectItemPos(IIf(ptpUnit = 1, 1, 0), True)
		box.getControl(IIf(ptpGlass = 1, "Glass", "White")).State = True
		box.getControl(IIf(ptpNaming = 1, "ByName", "ByNumber")).State = True
		box.getControl("Hidden").State = ptpHidden
	Else
		box.getControl("Unit").selectItemPos(0, True)
	End If
	Changed
End Sub

Private Sub Remember()
	ptpChosen = True
	ptpKind = IIf(box.getControl("Png").State, 0, IIf(box.getControl("Jpg").State, 1, 2))
	ptpSize = box.getControl("Size").Text : ptpUnit = IIf(box.getControl("Unit").SelectedItemPos = 1, 1, 0)
	ptpGlass = IIf(box.getControl("Glass").State, 1, 0) : ptpNaming = IIf(box.getControl("ByName").State, 1, 0)
	ptpHidden = box.getControl("Hidden").State
End Sub

' called when something in the window is clicked or typed: what doesn't apply is switched off, and the size is shown in words
Sub Changed(Optional ev As Object)
	Dim page As Object, n As Double, w As Long, h As Long, s As String, plan As Variant, i As Long
	If IsNull(box) Then Exit Sub
	box.getControl("Pages").setEnable(box.getControl("Some").State)
	box.getControl("White").setEnable(box.getControl("Png").State) : box.getControl("Glass").setEnable(box.getControl("Png").State)
	box.getControl("Size").setEnable(Not box.getControl("Svg").State) : box.getControl("Unit").setEnable(Not box.getControl("Svg").State)
	If box.getControl("Svg").State Then
		s = "An SVG can be shown in any size."
	Else
		page = doc.DrawPages.getByIndex(0) : n = SizeGiven()
		If n > 0 Then
			w = IIf(box.getControl("Unit").SelectedItemPos = 1, page.Width / 2540 * n, n) : h = w * page.Height / page.Width
			s = TooLarge(w, h, box.getControl("Png").State And box.getControl("Glass").State)
			If s <> "" Then s = UCase(Left(s, 1)) & Mid(s, 2) & "." Else s = "Each picture: " & w & " x " & h & " pixels."
		End If
	End If
	box.getControl("Info").Text = s
	plan = MakePlan(doc, StemGiven(), KindGiven(), PagesGiven(), IIf(box.getControl("ByName").State, "name", "number"), box.getControl("Hidden").State = 1)
	s = ""
	For i = 0 To UBound(plan)
		If plan(i)(0) = "save" Then s = "First file: " & plan(i)(2) : Exit For
		If plan(i)(0) = "error" And PagesGiven() <> "" Then s = plan(i)(1)
	Next i
	box.getControl("Example").Text = s
End Sub

Private Function KindGiven() As String
	KindGiven = IIf(box.getControl("Png").State, "png", IIf(box.getControl("Jpg").State, "jpg", "svg"))
End Function
Private Function PagesGiven() As String
	PagesGiven = IIf(box.getControl("Some").State, Trim(box.getControl("Pages").Text), "")
End Function
Private Function StemGiven() As String
	StemGiven = SafeName(box.getControl("Stem").Text)
	If StemGiven = "" Then StemGiven = "Page"
End Function
Private Function SizeGiven() As Long
	Dim s As String, i As Long
	s = Replace(Trim(box.getControl("Size").Text), " ", "")
	SizeGiven = 0
	If Len(s) = 0 Or Len(s) > 6 Then Exit Function
	For i = 1 To Len(s)
		If InStr("0123456789", Mid(s, i, 1)) = 0 Then Exit Function
	Next i
	SizeGiven = CLng(s)
End Function

Sub Browse(Optional ev As Object)
	Dim p As Object
	p = CreateUnoService("com.sun.star.ui.dialogs.FolderPicker")
	On Error Resume Next
	p.setDisplayDirectory(ConvertToURL(box.getControl("Folder").Text))
	On Error GoTo 0
	If p.execute() = 1 Then box.getControl("Folder").Text = ConvertFromURL(p.getDirectory())
End Sub

' "" = back to the window without a message
Private Function Run(folder As String) As String
	Dim kind As String, pages As String, naming As String, stem As String, there As String, there2 As String, word As String, list As Variant, n As Long, q As String, i As Long, size As Long, problem As Variant
	kind = KindGiven() : pages = PagesGiven() : stem = StemGiven()
	If box.getControl("Some").State Then
		If pages = "" Then Run = "error" & Chr(9) & "Which pages? Write them like this: 1-3, 5, 8-" : Exit Function
	End If
	problem = ParseRange(pages, doc.DrawPages.Count)
	If VarType(problem) = 8 Then Run = "error" & Chr(9) & problem : Exit Function
	If Trim(folder) = "" Then Run = "error" & Chr(9) & "Please choose a folder." : Exit Function
	naming = IIf(box.getControl("ByName").State, "name", "number")
	size = SizeGiven()
	If size < 1 And kind <> "svg" Then Run = "error" & Chr(9) & "Please write the size as a whole number, for example 1920." : Exit Function
	there = Existing(doc, folder, stem, kind, pages, naming, box.getControl("Hidden").State = 1)
	If there <> "" Then
		list = Split(there, Chr(10)) : n = UBound(list) + 1
		For i = 0 To IIf(n > 5, 4, n - 1) : q = q & Chr(10) & "    " & list(i) : Next i
		If n > 5 Then q = q & Chr(10) & "    and " & (n - 5) & " more"
		If MsgBox(IIf(n = 1, "This file is there already:", "These " & n & " files are there already:") & Chr(10) & q & Chr(10) & Chr(10) & IIf(n = 1, "Replace it?", "Replace them?"), 4 + 32 + 256, "Pages to Pictures") <> 6 Then Exit Function
	End If
	there2 = OnHiddenLayers(doc, pages, box.getControl("Hidden").State = 1)
	If there2 <> "" Then
		word = IIf(doc.supportsService("com.sun.star.presentation.PresentationDocument"), "slide", "page")
		If MsgBox("There is something on a hidden layer. You don't see it on the screen, but the pictures will show it." & Chr(10) & Chr(10) & "This concerns " & word & " " & there2 & "." & Chr(10) & Chr(10) & "Save anyway?", 4 + 48 + 256, "Pages to Pictures") <> 6 Then Exit Function
	End If
	stopNow = False
	running = True
	bar = CreateUnoDialog(DialogLibraries.PagesToPictures.Working) : bar.setVisible(True)
	Run = ExportPages(doc, folder, stem, kind, pages, size, box.getControl("Unit").SelectedItemPos = 1, box.getControl("Glass").State, naming, box.getControl("Hidden").State = 1, there)
	bar.setVisible(False) : bar.dispose() : bar = Nothing
End Function

Sub StopKey(ev As Object)
	If ev.KeyCode = com.sun.star.awt.Key.ESCAPE Then stopNow = True
End Sub
Sub StopClicked(Optional ev As Object)
	stopNow = True
End Sub
Function StopAsked() As Boolean
	StopAsked = False
	If Not IsNull(bar) Then StopAsked = stopNow
End Function
Sub Progress(done As Long, total As Long)
	If IsNull(bar) Then Exit Sub
	bar.getControl("Bar").Value = CLng(done / total * 100)
	bar.getControl("Text").Text = done & " of " & total
	Wait 1 ' lets the window draw itself and take a click on Stop
End Sub

Private Sub ShowResult(result As String, folder As String, word As String)
	Dim list As Variant, i As Long, f As Variant, saved As Long, left_ As String, n As Long, w As Object, t As String, names As String, from As String, till As String, why As String, same As Boolean
	list = Split(result & Chr(10) & "end", Chr(10))
	For i = 0 To UBound(list)
		f = Split(list(i), Chr(9))
		If from <> "" Then ' neighbours with the same reason become one line
			If f(0) = "left" Then same = (f(2) = why) Else same = False
			If Not same Then
				left_ = left_ & IIf(left_ = "", "", Chr(10)) & UCase(Left(word, 1)) & Mid(word, 2) & IIf(from = till, " " & from, "s " & from & " to " & till) & ": " & why
				from = ""
			End If
		End If
		If f(0) = "saved" Then saved = saved + 1 : names = names & Chr(10) & f(2)
		If f(0) = "saved" And UBound(f) > 2 Then names = names & " (" & f(3) & ")"
		If f(0) = "left" Then
			n = n + 1 : till = f(1) : why = f(2)
			If from = "" Then from = f(1)
		End If
	Next i
	t = IIf(saved = 1, "1 picture saved", saved & " pictures saved") & IIf(n = 0, ":", ", " & n & " " & word & IIf(n = 1, "", "s") & " left out:")
	w = CreateUnoDialog(DialogLibraries.PagesToPictures.Result)
	w.getControl("Text").Text = t : w.getControl("Where").Text = folder
	w.getControl("Left").Text = left_ & IIf(n = 0, "", IIf(saved = 0, "", Chr(10) & Chr(10) & "Saved:" & Chr(10))) & Mid(names, 2)
	If w.execute() = 1 Then CreateUnoService("com.sun.star.system.SystemShellExecute").execute(ConvertToURL(folder), "", 0)
	w.dispose()
End Sub

Private Function PlainTitle() As String
	Dim t As String, at As Long
	t = doc.Title
	If doc.hasLocation() Then
		t = ConvertFromURL(doc.URL) : at = Len(t)
		Do While at > 0 And Mid(t, at, 1) <> "/" And Mid(t, at, 1) <> "\" : at = at - 1 : Loop
		t = Mid(t, at + 1) : at = Len(t)
		Do While at > 1 And Mid(t, at, 1) <> "." : at = at - 1 : Loop
		If at > 1 Then t = Left(t, at - 1)
	End If
	PlainTitle = t
End Function

Private Function StartFolder() As String
	Dim u As String, at As Long
	u = CreateUnoService("com.sun.star.util.PathSettings").Work
	If doc.hasLocation() Then
		If Left(doc.URL, 8) = "file:///" Then
			u = doc.URL : at = Len(u)
			Do While Mid(u, at, 1) <> "/" : at = at - 1 : Loop
			u = Left(u, at - 1)
		End If
	End If
	StartFolder = ConvertFromURL(u)
End Function
