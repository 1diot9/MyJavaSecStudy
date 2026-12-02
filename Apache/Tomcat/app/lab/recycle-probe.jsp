<%@ page contentType="text/plain; charset=UTF-8" session="false" %><%
out.println("marker=probe");
java.util.Enumeration<String> names = request.getHeaderNames();
if (names != null) {
  while (names.hasMoreElements()) {
    String name = names.nextElement();
    out.println("header=" + name + ":" + request.getHeader(name));
  }
}
Object secret = request.getAttribute("plantSecret");
out.println("plantSecret=" + (secret == null ? "" : secret.toString()));
java.util.Enumeration<String> attrs = request.getAttributeNames();
while (attrs != null && attrs.hasMoreElements()) {
  String name = attrs.nextElement();
  if ("plantSecret".equals(name) || name.startsWith("lab")) {
    out.println("attr=" + name + ":" + request.getAttribute(name));
  }
}
%>