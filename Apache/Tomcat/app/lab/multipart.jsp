<%@ page contentType="text/plain; charset=UTF-8" %><%
try {
  out.println("parts=" + request.getParts().size());
  out.println("parameters=" + request.getParameterMap().size());
} catch (Exception e) {
  response.setStatus(400);
  out.println(e.getClass().getName() + ": " + e.getMessage());
}
%>
