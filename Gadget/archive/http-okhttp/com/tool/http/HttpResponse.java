package com.tool.http;

import okhttp3.MediaType;
import okhttp3.Response;
import okhttp3.ResponseBody;

import java.io.IOException;
import java.nio.charset.Charset;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;

public class HttpResponse {
    private final int statusCode;
    private final Map<String, List<String>> headers;
    private final byte[] body;
    private final Charset charset;

    /**
     * 从 OkHttp 响应中读取状态、响应头和完整响应体。
     * @param response OkHttp 响应
     * @throws IOException 读取响应体失败时抛出
     */
    HttpResponse(Response response) throws IOException {
        this.statusCode = response.code();
        this.headers = response.headers().toMultimap();
        ResponseBody responseBody = response.body();
        MediaType contentType = responseBody == null ? null : responseBody.contentType();
        this.charset = contentType == null ? StandardCharsets.UTF_8 : contentType.charset(StandardCharsets.UTF_8);
        this.body = responseBody == null ? new byte[0] : responseBody.bytes();
    }

    /**
     * 获取 HTTP 状态码。
     * @return 状态码，例如 200 或 404
     */
    public int getStatusCode() {
        return statusCode;
    }

    /**
     * 判断状态码是否处于 200 至 299 范围。
     * @return 2xx 状态返回 true，否则返回 false
     */
    public boolean isSuccessful() {
        return statusCode >= 200 && statusCode < 300;
    }

    /**
     * 获取所有响应头；同名响应头可包含多个值。
     * @return 响应头名称到值列表的映射
     */
    public Map<String, List<String>> getHeaders() {
        return headers;
    }

    /**
     * 按名称获取响应头，名称比较不区分大小写。
     * @param name 响应头名称
     * @return 最后一个对应的值；不存在时返回 null
     */
    public String getHeader(String name) {
        for (Map.Entry<String, List<String>> header : headers.entrySet()) {
            if (header.getKey().equalsIgnoreCase(name) && !header.getValue().isEmpty()) {
                return header.getValue().get(header.getValue().size() - 1);
            }
        }
        return null;
    }

    /**
     * 获取响应体的字节副本。
     * @return 响应体字节；无响应体时为空数组
     */
    public byte[] getBody() {
        return body.clone();
    }

    /**
     * 使用响应 Content-Type 指定的字符集解码响应体；未指定或无法识别时使用 UTF-8。
     * @return 响应体文本
     */
    public String getText() {
        return new String(body, charset);
    }

    /**
     * 使用指定字符集解码响应体。
     * @param charset 解码所用字符集
     * @return 响应体文本
     */
    public String getText(Charset charset) {
        return new String(body, charset);
    }
}
