<%@ page contentType="text/plain; charset=UTF-8" session="true" %><%
  session.setAttribute("lab", "42795");
  String secret = request.getParameter("secret");
  if (secret == null) {
    secret = "LAB-42795-PLANT";
  }
  request.setAttribute("plantSecret", secret);
%>
<jsp:forward page="/recycle-inner.jsp"/>