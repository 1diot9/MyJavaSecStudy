package com.tool.http;

import java.nio.charset.Charset;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class HttpResponse {
    private final int statusCode;
    private final Map<String, List<String>> headers;
    private final byte[] body;
    private final Charset charset;

    /**
     * 保存 HTTP 响应状态、响应头和完整响应体。
     * @param statusCode HTTP 状态码
     * @param responseHeaders 响应头
     * @param body 响应体字节
     */
    HttpResponse(int statusCode, Map<String, List<String>> responseHeaders, byte[] body) {
        this.statusCode = statusCode;
        Map<String, List<String>> copiedHeaders = new LinkedHashMap<>();
        for (Map.Entry<String, List<String>> header : responseHeaders.entrySet()) {
            if (header.getKey() != null) {
                List<String> values = new ArrayList<>(header.getValue());
                Collections.reverse(values);
                copiedHeaders.put(header.getKey(), Collections.unmodifiableList(values));
            }
        }
        this.headers = Collections.unmodifiableMap(copiedHeaders);
        this.body = body;
        this.charset = findCharset(getHeader("Content-Type"));
    }

    private static Charset findCharset(String contentType) {
        if (contentType != null) {
            Matcher matcher = Pattern.compile("(?i)(?:^|;)\\s*charset\\s*=\\s*(?:\"([^\"]+)\"|([^;\\s]+))").matcher(contentType);
            if (matcher.find()) {
                try {
                    return Charset.forName(matcher.group(1) != null ? matcher.group(1) : matcher.group(2));
                } catch (IllegalArgumentException ignored) { }
            }
        }
        return StandardCharsets.UTF_8;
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
