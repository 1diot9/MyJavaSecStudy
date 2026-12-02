import json
from pathlib import Path
root = Path(__file__).resolve().parents[1]
cases = [
('CVE-2023-45648','10.1.13','10.1.14','非法 trailer 与代理请求边界；需要前置代理和原始 HTTP 请求。'),
('CVE-2023-46589','10.1.15','10.1.16','超限 trailer 与代理请求边界；需要前置代理和头部限制。'),
('CVE-2025-24813','10.1.34','10.1.35','需要可写 DefaultServlet、partial PUT；持久化会话及依赖是条件型 RCE 的额外前提。'),
('CVE-2025-55752','10.1.44','10.1.45','需要 RewriteValve 规则及适当的写入配置。'),
('CVE-2023-42795','10.1.13','10.1.14','需要构造导致对象清理异常的应用及请求序列。'),
('CVE-2024-52318','10.1.31','10.1.33','需要使用受影响标签处理方式的 JSP 与可复用标签实例；10.1.32 未正式发布。'),
('CVE-2024-50379','10.1.33','10.1.34','需要可写 DefaultServlet、大小写不敏感文件系统及并发；Linux 容器默认文件系统不满足条件。'),
('CVE-2024-56337','10.1.34','10.1.35','对照 10.1.33/34/35；JDK、规范路径缓存和大小写不敏感文件系统共同影响缓解。'),
('CVE-2023-24998','10.1.4','10.1.5','需要会解析 multipart 的应用和大量部件。'),
('CVE-2023-28709','10.1.7','10.1.8','需要 multipart 应用、非默认 maxParameterCount 和查询参数边界。'),
('CVE-2025-48988','10.1.41','10.1.42','需要 multipart 应用和部件头资源消耗观测。'),
('CVE-2026-65182','10.1.57','10.1.59','需要重叠安全约束、声明顺序与 pattern 顺序；10.1.58 未正式发布。'),
('CVE-2022-45143','10.1.1','10.1.2','需要配置 JsonErrorReportValve 并构造含特殊字符的错误字段。'),
('CVE-2026-29146','10.1.52','10.1.53','需要 Tribes 集群、EncryptInterceptor 和可观察的反馈路径。'),
('CVE-2026-34486','10.1.53','10.1.54','需要 Tribes 集群与 EncryptInterceptor；和 29146 进行三版本对照。'),
('CVE-2023-28708','10.1.5','10.1.6','需要 RemoteIpFilter、明文 HTTP 上的 X-Forwarded-Proto: https 和新建会话；端口按 CVE 号取。',(28708,38710)),
]
for i,(cve,vuln,fixed,notes,*ports) in enumerate(cases):
    http,debug = ports[0] if ports else (18080+i*2,15005+i*2)
    p=root/'cases'/cve
    p.mkdir(parents=True,exist_ok=True)
    data={'cve':cve,'vulnerable':vuln,'fixed':fixed,'jdk':'17','http_ports':{'vulnerable':http,'fixed':http+1},'debug_ports':{'vulnerable':debug,'fixed':debug+1},'conditions':notes,'status':'版本环境待验证；漏洞触发条件和对照尚未实现或验证'}
    (p/'case.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    lines=['name: lab-'+cve.lower(),'services:']
    for mode,ver in [('vulnerable',vuln),('fixed',fixed)]:
        hp=data['http_ports'][mode]; dp=data['debug_ports'][mode]
        lines += [f'  {mode}:',f'    profiles: ["{mode}"]','    build:', '      context: ../..','      dockerfile: Dockerfile', '      args:',f'        TOMCAT_VERSION: "{ver}"',f'    image: tomcat-cve-lab:{ver}', '    ports:',f'      - "127.0.0.1:{hp}:8080"',f'      - "127.0.0.1:{dp}:5005"', '    environment:', f'      LAB_CASE: {cve}', '      CATALINA_OPTS: "-agentlib:jdwp=transport=dt_socket,server=y,suspend=n,address=*:5005"', '    volumes:',f'      - ../../sources/apache-tomcat-{ver}-src:/workspace/tomcat:ro']
    (p/'compose.yml').write_text('\n'.join(lines)+'\n',encoding='utf-8')
(root/'cases'/'index.json').write_text(json.dumps([x[0] for x in cases],indent=2)+'\n',encoding='utf-8')
