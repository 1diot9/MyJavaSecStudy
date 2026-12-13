package com.tool.http;

import java.io.IOException;

public class HttpTools {
    /**
     * 创建可链式配置的 HTTP 请求，调用 {@link HttpRequest#send()} 后才会发送。
     * @param method HTTP 方法，例如 GET、POST 或 PATCH
     * @param url HTTP 或 HTTPS 地址
     * @return 请求配置对象
     */
    public static HttpRequest request(String method, String url) {
        return new HttpRequest(method, url);
    }

    /**
     * 发送 GET 请求。
     * @param url 请求地址
     * @return HTTP 响应，包括非 2xx 响应
     * @throws IOException 连接、发送或读取响应失败时抛出
     */
    public static HttpResponse get(String url) throws IOException {
        return request("GET", url).send();
    }

    /**
     * 发送不带请求体的 DELETE 请求。
     * @param url 请求地址
     * @return HTTP 响应，包括非 2xx 响应
     * @throws IOException 连接、发送或读取响应失败时抛出
     */
    public static HttpResponse delete(String url) throws IOException {
        return request("DELETE", url).send();
    }

    /**
     * 发送 UTF-8 文本作为 POST 请求体，默认内容类型为 text/plain。
     * @param url 请求地址
     * @param body 请求体文本
     * @return HTTP 响应，包括非 2xx 响应
     * @throws IOException 连接、发送或读取响应失败时抛出
     */
    public static HttpResponse post(String url, String body) throws IOException {
        return request("POST", url).body(body).send();
    }

    /**
     * 发送原始字节作为 POST 请求体，默认内容类型为 application/octet-stream。
     * @param url 请求地址
     * @param body 请求体字节
     * @return HTTP 响应，包括非 2xx 响应
     * @throws IOException 连接、发送或读取响应失败时抛出
     */
    public static HttpResponse postResponse(String url, byte[] body) throws IOException {
        return request("POST", url).body(body).send();
    }

    /**
     * 发送原始字节作为 POST 请求体，并只返回响应体字节。
     * @param url 请求地址
     * @param body 请求体字节
     * @return 响应体字节，包括非 2xx 响应的响应体
     * @throws IOException 连接、发送或读取响应失败时抛出
     */
    public static byte[] post(String url, byte[] body) throws IOException {
        return postResponse(url, body).getBody();
    }

    /**
     * 发送 UTF-8 文本作为 PUT 请求体，默认内容类型为 text/plain。
     * @param url 请求地址
     * @param body 请求体文本
     * @return HTTP 响应，包括非 2xx 响应
     * @throws IOException 连接、发送或读取响应失败时抛出
     */
    public static HttpResponse put(String url, String body) throws IOException {
        return request("PUT", url).body(body).send();
    }

    /**
     * 发送 UTF-8 文本作为 PATCH 请求体，默认内容类型为 text/plain。
     * @param url 请求地址
     * @param body 请求体文本
     * @return HTTP 响应，包括非 2xx 响应
     * @throws IOException 连接、发送或读取响应失败时抛出
     */
    public static HttpResponse patch(String url, String body) throws IOException {
        return request("PATCH", url).body(body).send();
    }
}
