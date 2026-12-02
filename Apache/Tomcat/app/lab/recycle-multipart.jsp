<%@ page contentType="text/plain; charset=UTF-8" session="true" %><%
  session.setAttribute("lab", "42795");
  String ct = request.getContentType();
  if (ct == null || !ct.toLowerCase().startsWith("multipart/")) {
    response.sendError(400, "multipart/form-data required");
    return;
  }
  int n = request.getParts().size();
  lab.fault.FaultPlantBridge.afterMultipartParsed(request);
  request.setAttribute("labMultipartParts", Integer.valueOf(n));
  String secret = request.getParameter("secret");
  if (secret == null || secret.isEmpty()) {
    secret = "LAB-42795-PLANT";
  }
  request.setAttribute("plantSecret", secret);
%><jsp:forward page="/recycle-inner.jsp"/>