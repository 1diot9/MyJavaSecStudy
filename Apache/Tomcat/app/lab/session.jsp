<%@ page session="false" contentType="text/plain; charset=UTF-8" import="java.io.File" %><%
File workDir = (File) application.getAttribute(jakarta.servlet.ServletContext.TEMPDIR);
File planted = new File(workDir, ".payload.session");
out.println("plantedFile=" + planted.exists());
jakarta.servlet.http.HttpSession session = request.getSession(false);
String requested = request.getRequestedSessionId();
if (session == null) {
    out.println("marker=absent");
    out.println("requestedSessionId=" + (requested == null ? "-" : requested));
    out.println("fromCookie=" + request.isRequestedSessionIdFromCookie());
    return;
}
String marker = (String) session.getAttribute("lab.marker");
if (marker == null) {
    marker = "new";
}
out.println("marker=" + marker);
out.println("sessionId=" + session.getId());
%>