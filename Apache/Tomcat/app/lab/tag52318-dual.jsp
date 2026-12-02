<%@ page contentType="text/plain; charset=UTF-8" session="false" trimDirectiveWhitespaces="true" %>
<%@ taglib uri="http://java.sun.com/jsp/jstl/core" prefix="c" %>
marker=dual
echo:<c:out value="${param.raw}" escapeXml="false"/>
echo:<c:out value="${param.safe}"/>
marker=end
