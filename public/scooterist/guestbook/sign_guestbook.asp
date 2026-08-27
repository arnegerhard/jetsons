<%
   ' Create an array of data validation error messages
   Dim dctErrMsg        ' Scripting.Dictionary object of error messages
   Dim ary              ' Array used to display error messages
   Dim ii               ' Counter for displaying error messages

   Set dctErrMsg = CreateObject("Scripting.Dictionary")

   '// Validate form entries. If errors found
   If Request.Form("Name") = "" Then
      dctErrMsg.Add "1", "Name Missing"
   End If
   
   If Request.Form("Email") = "" Then
      dctErrMsg.Add "2", "Email Missing"
   End If

   If Request.Form("Comment") = "" Then
      dctErrMsg.Add "3", "Comment Missing"
   End If

   ary = dctErrMsg.Items      ' Store error messages in an array for looping
   
   If dctErrMsg.Count = 0 Then
      ' User entered valid data. Insert into database.
      Dim szValues               ' Single quoted, comma delimited list of 
                                 ' values to insert into DB.
      Dim objConn                ' DB connection object instance
      Dim szInsert               ' SQL for insert query
      Dim qryInsert              ' Insert response. Not really used
      Dim szMailMsg              ' Indicates status of SendMail command
      
      dim Comment
      Comment = Replace(Request.Form("Comment"),"'","''")

      '// Build query
      szValues = "'" & Request.Form("Name") &_
         "', '"& Request.Form("Email") &_
         "', '"& Request.Form("HomePage") &_
         "', '"& Comment & "'"

      '// Set up connection and run query
	Dim AUTHDB_DSN

	AUTHDB_DSN = "driver={Microsoft Access Driver (*.mdb)};DBQ=" & server.mappath("guest99_1.mdb")

      Set objConn = Server.CreateObject("ADODB.Connection")  
      objConn.Open AUTHDB_DSN
      szInsert = "INSERT INTO TblGuests ( Name, Email, HomePage, Comment ) VALUES(" & szValues & ")"
      Set qryInsert = objConn.Execute(szInsert)
      objConn.Close
%>
<html>

<head>
<title>Thanks</title>
</head>

<h2 align="center"><font color="Arial">Thanks for signing the guestbook</font></h2>

<p align="center"><font face="Arial">I am pleased to receive your comments.</font></p>

<p align="center"><font face="Arial">Now you can <a href="view_guestbook.asp"><strong>Browse</strong></a>
the guestbook</font></p>

<hr>
<%
	      	' Build error message by iterating through the Scripting.Dictionary
	      	' of error messages generated above.
    	   	If dctErrMsg.Count > 1 Then
				Response.Write( "<ul>")
				Response.Write( "<li><p align='left'><font face='Verdana'>")
				Response.Write( "<h2 align='center'><font color='#FF0000' face='Verdana'>Warning! Errors in data validation </font></h2>")
				Response.Write( "	<p align='center'><font face='Verdana'>You've inserted invalid data </font></p>")
				For ii = 0 To dctErrMsg.Count -1 'Iterate the array
					Response.Write( "<LI> " & ary(ii) & "<P>" )
				Next
				Response.Write( "</font></p></li>")
				Response.Write( "</ul>")
				Response.Write( "<p align='center'><font face='Verdana'>Please, return and retry. </font></p>")
				Response.Write("<hr>")
		  	End if
	%>
</body>
</html>
<% Else %>
<!-- Build error message page -->
<%
   End If
%>
