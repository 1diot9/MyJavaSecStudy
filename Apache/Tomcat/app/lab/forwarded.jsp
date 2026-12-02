<%@ page contentType="text/plain; charset=UTF-8" %><%
String proto = request.getHeader("X-Forwarded-Proto");
out.println("isSecure=" + request.isSecure());
out.println("scheme=" + request.getScheme());
out.println("serverPort=" + request.getServerPort());
out.println("remoteAddr=" + request.getRemoteAddr());
out.println("xForwardedProto=" + (proto == null ? "-" : proto));
if ("1".equals(request.getParameter("rotate"))) {
    request.changeSessionId();
}
out.println("sessionId=" + session.getId());
%>