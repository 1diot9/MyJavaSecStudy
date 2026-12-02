FROM eclipse-temurin:17-jdk
ARG TOMCAT_VERSION
COPY artifacts/apache-tomcat-${TOMCAT_VERSION}.tar.gz /tmp/tomcat.tar.gz
RUN mkdir -p /opt/tomcat && tar -xzf /tmp/tomcat.tar.gz --strip-components=1 -C /opt/tomcat && rm /tmp/tomcat.tar.gz
COPY app/lab /opt/tomcat/webapps/lab
COPY app/cve-config/CVE-2025-24813 /opt/lab-case-config/cve-2025-24813
COPY app/cve-config/CVE-2025-55752 /opt/lab-case-config/cve-2025-55752
COPY app/cve-config/CVE-2026-65182 /opt/lab-case-config/cve-2026-65182
COPY app/cve-config/CVE-2024-52318 /opt/lab-case-config/cve-2024-52318
COPY artifacts/taglibs-standard-spec-1.2.5-migrated-0.0.1.jar /opt/lab-case-config/cve-2024-52318/lib/
COPY artifacts/taglibs-standard-impl-1.2.5-migrated-0.0.1.jar /opt/lab-case-config/cve-2024-52318/lib/
COPY app/cve-config/CVE-2023-28708/web.xml /opt/lab-case-config/cve-2023-28708/web.xml
COPY app/cve-config/CVE-2023-42795/context.xml /opt/lab-case-config/cve-2023-42795/context.xml
COPY app/cve-config/CVE-2023-42795/web.xml /opt/lab-case-config/cve-2023-42795/web.xml
COPY app/cve-config/CVE-2023-42795/web-inject.xml /opt/lab-case-config/cve-2023-42795/web-inject.xml
COPY app/cve-config/CVE-2023-42795/web-realistic.xml /opt/lab-case-config/cve-2023-42795/web-realistic.xml
COPY app/cve-config/CVE-2023-42795/java /tmp/cve-2023-42795-java
RUN mkdir -p /opt/lab-case-config/cve-2023-42795/classes && \
    javac -encoding UTF-8 -cp "/opt/tomcat/lib/*" -d /opt/lab-case-config/cve-2023-42795/classes /tmp/cve-2023-42795-java/lab/fault/*.java && \
    jar cf /opt/lab-case-config/cve-2023-42795/lab-fault.jar -C /opt/lab-case-config/cve-2023-42795/classes .
COPY app/cve-config/CVE-2026-65182/java /tmp/cve-2026-65182-java
RUN mkdir -p /opt/lab-case-config/cve-2026-65182/classes && \
    javac -encoding UTF-8 -cp "/opt/tomcat/lib/*" -d /opt/lab-case-config/cve-2026-65182/classes /tmp/cve-2026-65182-java/lab/security65182/*.java && \
    jar cf /opt/lab-case-config/cve-2026-65182/lab-65182-constraints.jar -C /opt/lab-case-config/cve-2026-65182/classes .
COPY scripts/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh
ENV CATALINA_HOME=/opt/tomcat
WORKDIR /opt/tomcat
EXPOSE 8080 5005
ENTRYPOINT ["/entrypoint.sh"]
