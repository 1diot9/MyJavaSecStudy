<%@ page contentType="text/plain; charset=UTF-8" %>
<%
String query = request.getQueryString();
String marker = "";
if (query != null) {
    for (String part : query.split("&")) {
        if (part.startsWith("marker=")) {
            marker = part.substring("marker=".length());
        }
    }
}
out.println("method=" + request.getMethod());
out.println("uri=" + request.getRequestURI());
out.println("marker=" + marker);
try {
    java.io.InputStream body = request.getInputStream();
    while (body.read() != -1) {
    }
    out.println("body=ok");
} catch (java.io.IOException ex) {
    out.println("body=swallowed");
}
%>
