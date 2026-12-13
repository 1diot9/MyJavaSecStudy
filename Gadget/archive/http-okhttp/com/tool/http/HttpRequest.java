package com.tool.http;

import okhttp3.FormBody;
import okhttp3.HttpUrl;
import okhttp3.MediaType;
import okhttp3.OkHttpClient;
import okhttp3.Request;
import okhttp3.RequestBody;
import okhttp3.Response;
import okio.Buffer;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.concurrent.TimeUnit;

public class HttpRequest {
    private static final OkHttpClient CLIENT = new OkHttpClient();
    private final String method;
    private final String url;
    private final Map<String, String> headers = new LinkedHashMap<>();
    private final Map<String, String> params = new LinkedHashMap<>();
    private byte[] body;
    private String contentType;
    private int timeoutSeconds = 10;
    private boolean followRedirects = true;

    /**
     * 创建请求配置；默认连接、读取和写入超时各为 10 秒，并跟随重定向。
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
        FormBody.Builder form = new FormBody.Builder();
        for (Map.Entry<String, String> field : fields.entrySet()) {
            form.add(field.getKey(), field.getValue());
        }
        FormBody formBody = form.build();
        Buffer buffer = new Buffer();
        formBody.writeTo(buffer);
        this.body = buffer.readByteArray();
        this.contentType = "application/x-www-form-urlencoded";
        return this;
    }

    /**
     * 同时设置连接、读取和写入的超时时间，默认各为 10 秒。
     * @param seconds 每项超时时间，单位为秒，必须大于零
     * @return 当前请求对象，便于链式调用
     * @throws IllegalArgumentException 超时时间不大于零时抛出
     */
    public HttpRequest timeout(int seconds) {
        if (seconds <= 0) {
            throw new IllegalArgumentException("Timeout must be greater than zero");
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
     * @return 包含状态码、响应头和响应体的对象
     * @throws IOException 连接、发送或读取响应失败时抛出
     * @throws IllegalArgumentException 地址、请求方法或请求配置无效时抛出
     */
    public HttpResponse send() throws IOException {
        HttpUrl parsedUrl = HttpUrl.parse(url);
        if (parsedUrl == null) {
            throw new IllegalArgumentException("Invalid HTTP URL: " + url);
        }
        HttpUrl.Builder urlBuilder = parsedUrl.newBuilder();
        for (Map.Entry<String, String> param : params.entrySet()) {
            urlBuilder.addQueryParameter(param.getKey(), param.getValue());
        }

        Request.Builder request = new Request.Builder().url(urlBuilder.build());
        String requestContentType = contentType;
        for (Map.Entry<String, String> header : headers.entrySet()) {
            request.header(header.getKey(), header.getValue());
            if (header.getKey().equalsIgnoreCase("Content-Type")) {
                requestContentType = header.getValue();
            }
        }
        RequestBody requestBody = body == null ? null : RequestBody.create(
                requestContentType == null ? null : MediaType.parse(requestContentType), body);
        if (requestBody == null && (method.equals("POST") || method.equals("PUT") || method.equals("PATCH"))) {
            requestBody = RequestBody.create(null, new byte[0]);
        }
        request.method(method, requestBody);
        OkHttpClient client = CLIENT.newBuilder()
                .connectTimeout(timeoutSeconds, TimeUnit.SECONDS)
                .readTimeout(timeoutSeconds, TimeUnit.SECONDS)
                .writeTimeout(timeoutSeconds, TimeUnit.SECONDS)
                .followRedirects(followRedirects)
                .followSslRedirects(followRedirects)
                .build();
        try (Response response = client.newCall(request.build()).execute()) {
            return new HttpResponse(response);
        }
    }
}
