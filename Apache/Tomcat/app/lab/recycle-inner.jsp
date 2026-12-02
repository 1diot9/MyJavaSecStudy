<%@ page contentType="text/plain; charset=UTF-8" session="true" %><%
out.println("marker=plant");
out.println("plant=ok");
Object injected = request.getAttribute("labPartInjected");
out.println("partInjected=" + (Boolean.TRUE.equals(injected) ? "true" : "false"));
Object mp = request.getAttribute("labMultipartParts");
out.println(
    "multipartParts=" + (mp == null ? "" : mp.toString()));
Object deleteFail = request.getAttribute("labMultipartDeleteFail");
out.println(
    "multipartDeleteFail=" + (Boolean.TRUE.equals(deleteFail) ? "true" : "false"));
Object secret = request.getAttribute("plantSecret");
if (secret != null) {
  out.println("plantSecret=" + secret);
}
%>