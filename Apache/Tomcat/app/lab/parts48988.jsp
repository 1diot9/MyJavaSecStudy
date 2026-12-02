<%@ page contentType="text/plain; charset=UTF-8" %><%
// CVE-2025-48988：观测 request.getParts() 解析后驻留堆内的部件（含其头部）。
// heap_after 在部件仍被引用时采样；?gc=1 在解析前后各强制一次 Full GC，
// 此时的 heap_delta 即部件真正驻留的堆大小。压测包不带该参数，采样的是解析期间的原始占用。
// 只读原始查询串：multipart 请求上调用 getParameter() 会先触发部件解析
Runtime runtime = Runtime.getRuntime();
String query = request.getQueryString();
boolean gc = false;
if (query != null) {
  for (String item : query.split("&")) {
    if ("gc=1".equals(item)) {
      gc = true;
    }
  }
}
if (gc) {
  System.gc();
}
long before = runtime.totalMemory() - runtime.freeMemory();
long after = before;
try {
  java.util.Collection<jakarta.servlet.http.Part> parts = request.getParts();
  if (gc) {
    System.gc();
  }
  after = runtime.totalMemory() - runtime.freeMemory();
  long headerChars = 0;
  for (jakarta.servlet.http.Part part : parts) {
    for (String name : part.getHeaderNames()) {
      for (String value : part.getHeaders(name)) {
        headerChars += name.length() + value.length();
      }
    }
  }
  out.println("parts=" + parts.size());
  out.println("parameters=" + request.getParameterMap().size());
  out.println("part_header_chars=" + headerChars);
} catch (Exception e) {
  after = runtime.totalMemory() - runtime.freeMemory();
  response.setStatus(400);
  out.println("error=" + e.getClass().getName() + ": " + e.getMessage());
}
out.println("heap_before=" + before);
out.println("heap_after=" + after);
out.println("heap_delta=" + (after - before));
out.println("heap_max=" + runtime.maxMemory());
%>
