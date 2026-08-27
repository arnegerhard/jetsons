<html>
<head>
<title>
Guestbook of scooterist.com
</title>

<!-- This Javascript has the sole purpose to provide the rollover effects.     Naming convention for gif files and their sizes:     xxxx.gif     = Image normally shown (165x30)     xxxx_h.gif   = Rollover image (165x30)-->

<script language="Javascript">
<!--
webbrowser=true   // eventually replace this by a browser check

if (webbrowser) {
  im=new ImArray(2);
             
  im[1].src = "guestbook" // names of gif files to be displayed at rollover
  im[2].src = "back"
}

function ImArray(n) {
  this.length = n
  for (var i = 1; i<=n; i++) {
    this[i] = new Image()
  }
  return this
}

function top(num) {
  if (webbrowser) { 
    // change the name of the image displayed at position num.
    // if there are more or different images than currently, this
    // hardcoded number will have to be altered
    document.images[num].src = im[num].src + "_h.gif"
  }
}

function bot(num) {
  if (webbrowser) {
    document.images[num].src = im[num].src + ".gif"
  }                   
}

// -->
</script>
<script language="Javascript">

	XYZImg = new Array()
	No = 2;
	XYZImg[1] = new Image()
	XYZImg[1].src = "guestbook_h.gif"
	XYZImg[2] = new Image()
	XYZImg[2].src = "back_h.gif"
	</script>

</head>


<body bgcolor="white" text="black" link="blue" vlink="blue">

<!-- define a table for the entire image, it should be centered -->

<table width="800" border="0" marginwidth="0" cellpadding="0" cellspacing="0">
<tr>

<!-- the following table data (td) contains the title. it spans     both table columns defined.-->

<td colspan="2">



<map NAME="MAP1">
<!--<AREA SHAPE="rect" coords="213,72 269,93" href="index.html"> <AREA SHAPE="rect" coords="277,72 336,91" href="index.html">-->
<area SHAPE="rect" coords="345,72 390,90" href="../index.html">
</map>
<img src="../title.gif" border="0" width="800" height="98" alt="scooterist.com" USEMAP="#MAP1"><br clear="all">
</td>
</tr>

<!-- the next column contains the selection bar-->

<tr width="165">
<td width="165" valign="top" border="0" marginwidth="0">
<nohref onmouseover="top(1); return true" onmouseout="bot(1)">
<img src="guestbook.gif" border="0" WIDTH="215" HEIGHT="35"></a><br clear="all">
<a href="../index.html" onmouseover="top(2); return true" onmouseout="bot(2)">
<img src="back.gif" border="0" WIDTH="215" HEIGHT="110"></a><br clear="all">

<!-- table data with actual content-->

<td valign="top">
<table width="600">
<tr>
	<td valign="top">
	<img src="guest_title.gif" width="328" height="118" border="0">
	<font face="arial" size="-1">
	<br><br><p align="center">&nbsp;</p>
<div align="center"><!--METADATA TYPE="DesignerControl" startspan
    <OBJECT ID="guests" WIDTH=291 HEIGHT=24
     CLASSID="CLSID:F602E721-A281-11CF-A5B7-0080C73AAC7E">
        <PARAM NAME="_Version" VALUE="65536">
        <PARAM NAME="_Version" VALUE="65536">
        <PARAM NAME="_ExtentX" VALUE="7690">
        <PARAM NAME="_ExtentY" VALUE="635">
        <PARAM NAME="_StockProps" VALUE="0">
        <PARAM NAME="DataConnection" VALUE="DataConn">
        <PARAM NAME="CommandText" VALUE="SELECT TblGuests.* FROM TblGuests ORDER BY Date DESC">
        <PARAM NAME="CursorType" VALUE="1">
        <PARAM NAME="RangeType" VALUE="2">
        <PARAM NAME="BarAlignment" VALUE="2">
        <PARAM NAME="PageSize" VALUE="10">
        <PARAM NAME="CacheRecordset" VALUE="1">
    </OBJECT>
-->
<%
fHideNavBar = False
fHideNumber = False
fHideRequery = False
fHideRule = False
stQueryString = ""
fEmptyRecordset = False
fFirstPass = True
fNeedRecordset = True
fNoRecordset = False
tBarAlignment = "Center"
tHeaderName = "guests"
tPageSize = 10
tPagingMove = ""
tRangeType = "Table"
tRecordsProcessed = 0
tPrevAbsolutePage = 0
intCurPos = 0
intNewPos = 0
fSupportsBookmarks = True
fMoveAbsolute = False

If Not IsEmpty(Request("guests_PagingMove")) Then
    tPagingMove = Trim(Request("guests_PagingMove"))
End If

If IsEmpty(Session("guests_Recordset")) Then
    fNeedRecordset = True
Else
    If Session("guests_Recordset") Is Nothing Then
        fNeedRecordset = True
    Else
        Set guests = Session("guests_Recordset")
    End If
End If

Dim DataConn
Dim AUTHDB_DSN

AUTHDB_DSN = "driver={Microsoft Access Driver (*.mdb)};DBQ=" & server.mappath("guest99_1.mdb")

If fNeedRecordset Then
   Set DataConn = Server.CreateObject("ADODB.Connection")
   DataConn.Open AUTHDB_DSN 
   Set cmdTemp = Server.CreateObject("ADODB.Command")
   Set guests = Server.CreateObject("ADODB.Recordset")
   cmdTemp.CommandText = "SELECT TblGuests.* FROM TblGuests ORDER BY Date DESC"
   cmdTemp.CommandType = 1
   Set cmdTemp.ActiveConnection = DataConn
   guests.Open cmdTemp, , 1, 1
End If

On Error Resume Next
If guests.BOF And guests.EOF Then fEmptyRecordset = True
On Error Goto 0

If Err Then fEmptyRecordset = True

If fNeedRecordset Then
	Set Session("guests_Recordset") = guests
End If

guests.PageSize = tPageSize

fSupportsBookmarks = guests.Supports(8192)

If Not IsEmpty(Session("guests_Filter")) And Not fEmptyRecordset Then
	guests.Filter = Session("guests_Filter")
	If guests.BOF And guests.EOF Then fEmptyRecordset = True
End If

If IsEmpty(Session("guests_PageSize")) Then Session("guests_PageSize") = tPageSize
If IsEmpty(Session("guests_AbsolutePage")) Then Session("guests_AbsolutePage") = 1

If Session("guests_PageSize") <> tPageSize Then
    tCurRec = ((Session("guests_AbsolutePage") - 1) * Session("guests_PageSize")) + 1
    tNewPage = Int(tCurRec / tPageSize)
    If tCurRec Mod tPageSize <> 0 Then
        tNewPage = tNewPage + 1
    End If
    If tNewPage = 0 Then tNewPage = 1
    Session("guests_PageSize") = tPageSize
    Session("guests_AbsolutePage") = tNewPage
End If

If fEmptyRecordset Then
    fHideNavBar = True
    fHideRule = True
Else
    tPrevAbsolutePage = Session("guests_AbsolutePage")
    Select Case tPagingMove
        Case ""
            fMoveAbsolute = True
        Case "Requery"
            guests.Requery
            fMoveAbsolute = True
        Case "<<"
            Session("guests_AbsolutePage") = 1
        Case "<"
            If Session("guests_AbsolutePage") > 1 Then
                Session("guests_AbsolutePage") = Session("guests_AbsolutePage") - 1
            End If
        Case ">"
            If Not guests.EOF Then
                Session("guests_AbsolutePage") = Session("guests_AbsolutePage") + 1
            End If
        Case ">>"
            If fSupportsBookmarks Then
                Session("guests_AbsolutePage") = guests.PageCount
            End If
    End Select
    Do
        If fSupportsBookmarks Then
            guests.AbsolutePage = Session("guests_AbsolutePage")
        Else
            If fNeedRecordset Or fMoveAbsolute Or guests.EOF Then
                guests.MoveFirst
                guests.Move (Session("guests_AbsolutePage") - 1) * tPageSize
            Else
                intCurPos = ((tPrevAbsolutePage - 1) * tPageSize) + tPageSize
                intNewPos = ((Session("guests_AbsolutePage") - 1) * tPageSize) + 1
                guests.Move intNewPos - intCurPos
            End If
            If guests.BOF Then guests.MoveNext
        End If
        If Not guests.EOF Then Exit Do
        Session("guests_AbsolutePage") = Session("guests_AbsolutePage") - 1
    Loop
End If

Do
    If fEmptyRecordset Then Exit Do
	' wenn Variable tPageSize=10 - Seitenumbruch nach 10 Einträgen 
	' wenn die folgende Variable ganz raus ist, - dann macht er endlos Einträge
	
	' If tRecordsProcessed = tPageSize Then Exit Do
    If Not fFirstPass Then
        guests.MoveNext
    Else
        fFirstPass = False
    End If
    If guests.EOF Then Exit Do
    tRecordsProcessed = tRecordsProcessed + 1

%>
<!--METADATA TYPE="DesignerControl" endspan-->


<table border="0" width="600">
  <tr>
    <td colspan="3"><font face="arial" size="1"><%= guests("Date") %></font></td>
  </tr>
  <tr>
    <td colspan="3"><font face="arial" size="2"><%= guests("Comment") %></font></td>
  </tr>
  <tr>
    <td align="left" width="30%"><font size="1"><i><%= guests("Name") %></i></font></td>
    <td align="left" width="30%"><font face="arial" size="1"><a href="mailto:<%= guests("Email") %>?Subject=Re: <%= Left(guests("Comment"),50) %>"><%= guests("Email") %></a></font></td>
    <td width="40%" align="right"><font size="1" face="arial"><a href="<%= guests("HomePage") %>" target="_new"><%= guests("HomePage") %></a></font>
</td>
    <td><br></td>
  </tr>
</table>
<br>
<hr width="33%" color="#121587" size="1" align="center">
<br>
<p><!--METADATA TYPE="DesignerControl" startspan
    <OBJECT ID="DataRangeFtr" WIDTH=151 HEIGHT=24
        CLASSID="clsid:F602E722-A281-11CF-A5B7-0080C73AAC7E">
    </OBJECT>
-->
<%
Loop
If tRangeType = "Table" Then Response.Write "</TABLE>"
If tPageSize > 0 Then
    If Not fHideRule Then Response.Write "<HR width=490>"
    If Not fHideNavBar Then
        %>
        <TABLE WIDTH=600 >
        <TR>
            <TD>
			<font color="red">View  <a href="view_old_guest.asp">older entries</a> of the guestbook (year'98-99)<font color=black>
			<br><br>
			
                <P ALIGN=<%= tBarAlignment %> >
                <FORM <%= "ACTION=""" & Request.ServerVariables("PATH_INFO") & stQueryString & """" %> METHOD="POST">
                    <INPUT TYPE="Submit" NAME="<%= tHeaderName & "_PagingMove" %>" VALUE="   &lt;&lt;   ">
                    <INPUT TYPE="Submit" NAME="<%= tHeaderName & "_PagingMove" %>" VALUE="   &lt;    ">
                    <INPUT TYPE="Submit" NAME="<%= tHeaderName & "_PagingMove" %>" VALUE="    &gt;   ">
                    <% If fSupportsBookmarks Then %>
                        <INPUT TYPE="Submit" NAME="<%= tHeaderName & "_PagingMove" %>" VALUE="   &gt;&gt;   ">
                    <% End If %>
                    <% If Not fHideRequery Then %>
                        <INPUT TYPE="Submit" NAME="<% =tHeaderName & "_PagingMove" %>" VALUE="   Refresh   ">
                    <% End If %>
                </FORM>
                </P>
            </TD>
            <TD VALIGN=MIDDLE ALIGN=RIGHT>
                <FONT SIZE=2>
                <%
                If Not fHideNumber Then
                    If tPageSize > 1 Then
                        Response.Write "<NOBR>Page: " & Session(tHeaderName & "_AbsolutePage") & "</NOBR></font>"
                    Else
                        Response.Write "<NOBR>Record: " & Session(tHeaderName & "_AbsolutePage") & "</NOBR>"
                    End If
                End If
                %>
                </FONT>
            </TD>
        </TR>
        </TABLE>
    <%
    End If
End If
%>
<!--METADATA TYPE="DesignerControl" endspan--> </p>
</div>
<br>
</td>
</tr>
</table>
</table>
</body>
</html>


