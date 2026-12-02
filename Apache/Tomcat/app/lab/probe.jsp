<%@ page contentType="text/plain; charset=UTF-8" %><%
out.println("method=" + request.getMethod());
out.println("path=" + request.getRequestURI());
out.println("marker=" + request.getParameter("marker"));
%>
