<%@ page contentType="text/plain; charset=UTF-8" %><%
out.println("path=" + request.getRequestURI());
String remote = request.getRemoteUser();
out.println("user=" + (remote == null ? "(anonymous)" : remote));
out.println("auth=" + (request.getUserPrincipal() != null));
out.println("content=secret-level3-65182");
%>
