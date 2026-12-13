package com.tool.http;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.lang.reflect.Field;
import java.net.HttpURLConnection;
import java.net.ProtocolException;
import java.net.URL;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashMap;
import java.util.Map;

public class HttpRequest {
    private final String method;
    private final String url;
    private final Map<String, String> headers = new LinkedHashMap<>();
    private final Map<String, String> params = new LinkedHashMap<>();
    private byte[] body;
    private String contentType;
    private int timeoutSeconds = 10;
    private boolean followRedirects = true;

    /**
     * 创建请求配置；默认连接和读取超时各为 10 秒，并跟随重定向。
     * @param method HTTP 方法，大小写不限
     * @param url HTTP 或 HTTPS 地址
     */
    public HttpRequest(String method, String url) {
        this.method = method.toUpperCase(java.util.Locale.ROOT);
        this.url = url;
    }

    /**
     * 设置请求头；自定义 Content-Type 可覆盖请求体的默认内容类型。
     * @param name 请求头名称
     * @param value 请求头值
     * @return 当前请求对象，便于链式调用
     */
    public HttpRequest header(String name, String value) {
        headers.put(name, value);
        return this;
    }

    /**
     * 设置查询参数，发送时会进行 URL 编码；相同名称的后一次设置会覆盖前一次。
     * @param name 参数名称
     * @param value 参数值
     * @return 当前请求对象，便于链式调用
     */
    public HttpRequest param(String name, String value) {
        params.put(name, value);
        return this;
    }

    /**
     * 设置原始字节请求体，默认内容类型为 application/octet-stream。
     * 请求体不会复制，发送前应避免修改传入的数组。
     * @param body 请求体字节
     * @return 当前请求对象，便于链式调用
     */
    public HttpRequest body(byte[] body) {
        this.body = body;
        this.contentType = "application/octet-stream";
        return this;
    }

    /**
     * 设置 UTF-8 文本请求体，默认内容类型为 text/plain。
     * @param body 请求体文本
     * @return 当前请求对象，便于链式调用
     */
    public HttpRequest body(String body) {
        this.body = body.getBytes(StandardCharsets.UTF_8);
        this.contentType = "text/plain; charset=utf-8";
        return this;
    }

    /**
     * 设置 UTF-8 JSON 文本请求体，不进行 JSON 格式校验。
     * @param json JSON 文本
     * @return 当前请求对象，便于链式调用
     */
    public HttpRequest json(String json) {
        this.body = json.getBytes(StandardCharsets.UTF_8);
        this.contentType = "application/json; charset=utf-8";
        return this;
    }

    /**
     * 设置 URL 编码表单请求体；会替换之前设置的请求体。
     * @param fields 表单字段及其值
     * @return 当前请求对象，便于链式调用
     * @throws IOException 写入表单数据失败时抛出
     */
    public HttpRequest form(Map<String, String> fields) throws IOException {
        StringBuilder form = new StringBuilder();
        for (Map.Entry<String, String> field : fields.entrySet()) {
            if (form.length() > 0) form.append('&');
            form.append(URLEncoder.encode(field.getKey(), "UTF-8"));
            form.append('=');
            form.append(URLEncoder.encode(field.getValue(), "UTF-8"));
        }
        this.body = form.toString().getBytes(StandardCharsets.UTF_8);
        this.contentType = "application/x-www-form-urlencoded";
        return this;
    }

    /**
     * 同时设置连接和读取的超时时间，默认各为 10 秒。JDK 8 不提供独立的写入超时。
     * @param seconds 每项超时时间，单位为秒，必须大于零
     * @return 当前请求对象，便于链式调用
     * @throws IllegalArgumentException 超时时间不大于零时抛出
     */
    public HttpRequest timeout(int seconds) {
        if (seconds <= 0 || seconds > Integer.MAX_VALUE / 1000) {
            throw new IllegalArgumentException("Timeout is out of range");
        }
        this.timeoutSeconds = seconds;
        return this;
    }

    /**
     * 设置是否自动跟随 HTTP 和 HTTPS 重定向，默认跟随。
     * @param followRedirects 是否跟随重定向
     * @return 当前请求对象，便于链式调用
     */
    public HttpRequest followRedirects(boolean followRedirects) {
        this.followRedirects = followRedirects;
        return this;
    }

    /**
     * 发送请求并将完整响应体读入内存；HTTP 非 2xx 状态不会作为异常抛出。
     * POST、PUT 和 PATCH 未设置请求体时发送空请求体。
     * PATCH 在 JDK 8 上通过反射设置，较新 JDK 的模块访问限制可能导致失败。
     * @return 包含状态码、响应头和响应体的对象
     * @throws IOException 连接、发送或读取响应失败时抛出
     * @throws IllegalArgumentException 地址、请求方法或请求配置无效时抛出
     */
    public HttpResponse send() throws IOException {
        URL target = new URL(url);
        StringBuilder query = new StringBuilder();
        for (Map.Entry<String, String> param : params.entrySet()) {
            if (query.length() > 0) query.append('&');
            query.append(URLEncoder.encode(param.getKey(), "UTF-8"));
            if (param.getValue() != null) {
                query.append('=').append(URLEncoder.encode(param.getValue(), "UTF-8"));
            }
        }
        if (query.length() > 0) {
            String address = target.toExternalForm();
            int fragment = address.indexOf('#');
            if (fragment >= 0) address = address.substring(0, fragment);
            target = new URL(address + (target.getQuery() == null ? "?" : "&") + query);
        }
        String currentMethod = method;
        byte[] currentBody = body;
        boolean forwardSensitiveHeaders = true;
        boolean droppedBody = false;
        for (int redirects = 0; ; redirects++) {
            if (!target.getProtocol().equalsIgnoreCase("http") && !target.getProtocol().equalsIgnoreCase("https")) {
                throw new IllegalArgumentException("URL must use HTTP or HTTPS");
            }
            if (currentBody != null && (currentMethod.equals("GET") || currentMethod.equals("HEAD"))) {
                throw new IllegalArgumentException(currentMethod + " does not support a request body");
            }
            HttpURLConnection connection = (HttpURLConnection) target.openConnection();
            try {
                connection.setInstanceFollowRedirects(false);
                connection.setConnectTimeout(timeoutSeconds * 1000);
                connection.setReadTimeout(timeoutSeconds * 1000);
                setMethod(connection, currentMethod);
                if (currentBody != null && contentType != null) connection.setRequestProperty("Content-Type", contentType);
                for (Map.Entry<String, String> header : headers.entrySet()) {
                    String name = header.getKey();
                    if (!forwardSensitiveHeaders && (name.equalsIgnoreCase("Authorization") || name.equalsIgnoreCase("Cookie") || name.equalsIgnoreCase("Proxy-Authorization"))) continue;
                    if (droppedBody && (name.equalsIgnoreCase("Content-Type") || name.equalsIgnoreCase("Content-Length"))) continue;
                    connection.setRequestProperty(name, header.getValue());
                }
                if (currentBody != null || currentMethod.equals("POST") || currentMethod.equals("PUT") || currentMethod.equals("PATCH")) {
                    byte[] data = currentBody == null ? new byte[0] : currentBody;
                    connection.setDoOutput(true);
                    connection.setFixedLengthStreamingMode(data.length);
                    try (OutputStream output = connection.getOutputStream()) { output.write(data); }
                }
                int status = connection.getResponseCode();
                String location = connection.getHeaderField("Location");
                if (followRedirects && location != null && (status == 301 || status == 302 || status == 303 || status == 307 || status == 308)) {
                    if (redirects >= 20) throw new ProtocolException("Too many redirects");
                    URL next = new URL(target, location);
                    if (!sameOrigin(target, next)) forwardSensitiveHeaders = false;
                    if ((status == 301 || status == 302 || status == 303) && !currentMethod.equals("GET") && !currentMethod.equals("HEAD")) {
                        currentMethod = "GET";
                        currentBody = null;
                        droppedBody = true;
                    }
                    target = next;
                    continue;
                }
                InputStream stream = status >= 400 ? connection.getErrorStream() : connection.getInputStream();
                ByteArrayOutputStream result = new ByteArrayOutputStream();
                if (stream != null) {
                    try (InputStream input = stream) {
                        byte[] buffer = new byte[4096];
                        int count;
                        while ((count = input.read(buffer)) != -1) result.write(buffer, 0, count);
                    }
                }
                return new HttpResponse(status, connection.getHeaderFields(), result.toByteArray());
            } finally {
                connection.disconnect();
            }
        }
    }

    private static boolean sameOrigin(URL first, URL second) {
        int firstPort = first.getPort() < 0 ? first.getDefaultPort() : first.getPort();
        int secondPort = second.getPort() < 0 ? second.getDefaultPort() : second.getPort();
        return first.getProtocol().equalsIgnoreCase(second.getProtocol()) && first.getHost().equalsIgnoreCase(second.getHost()) && firstPort == secondPort;
    }

    private static void setMethod(HttpURLConnection connection, String method) throws IOException {
        try {
            connection.setRequestMethod(method);
        } catch (ProtocolException e) {
            if (!method.equals("PATCH")) throw e;
            try {
                Object target = connection;
                for (Class<?> type = target.getClass(); type != null; type = type.getSuperclass()) {
                    try {
                        Field delegate = type.getDeclaredField("delegate");
                        delegate.setAccessible(true);
                        target = delegate.get(target);
                        break;
                    } catch (NoSuchFieldException ignored) { }
                }
                Field field = HttpURLConnection.class.getDeclaredField("method");
                field.setAccessible(true);
                field.set(target, method);
            } catch (ReflectiveOperationException | RuntimeException ex) {
                throw new ProtocolException("PATCH is unavailable: JDK access to HttpURLConnection is restricted: " + ex);
            }
        }
    }
}
