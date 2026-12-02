#!/bin/sh
set -eu
if [ "${LAB_CASE:-}" = "CVE-2022-45143" ] && ! grep -q 'errorReportValveClass=' "$CATALINA_HOME/conf/server.xml"; then
  sed -i 's/<Host name="localhost"/<Host errorReportValveClass="org.apache.catalina.valves.JsonErrorReportValve" name="localhost"/' "$CATALINA_HOME/conf/server.xml"
fi

if [ "${LAB_CASE:-}" = "CVE-2025-24813" ]; then
  mkdir -p "$CATALINA_HOME/webapps/lab/META-INF"
  cp /opt/lab-case-config/cve-2025-24813/context.xml "$CATALINA_HOME/webapps/lab/META-INF/context.xml"
  if ! grep -q '<param-name>readonly</param-name>' "$CATALINA_HOME/conf/web.xml"; then
    sed -i '/<param-name>listings<\/param-name>/,/<\/init-param>/{
      /<\/init-param>/a\
        <init-param>\
            <param-name>readonly</param-name>\
            <param-value>false</param-value>\
        </init-param>
    }' "$CATALINA_HOME/conf/web.xml"
  fi
fi

if [ "${LAB_CASE:-}" = "CVE-2023-42795" ]; then
  mkdir -p "$CATALINA_HOME/webapps/lab/META-INF"
  cp /opt/lab-case-config/cve-2023-42795/context.xml "$CATALINA_HOME/webapps/lab/META-INF/context.xml"
  fault_profile="${LAB_42795_FAULT:-inject}"
  web_xml="/opt/lab-case-config/cve-2023-42795/web-${fault_profile}.xml"
  if [ ! -f "$web_xml" ]; then
    web_xml="/opt/lab-case-config/cve-2023-42795/web-inject.xml"
  fi
  cp "$web_xml" "$CATALINA_HOME/webapps/lab/WEB-INF/web.xml"
  mkdir -p "$CATALINA_HOME/webapps/lab/WEB-INF/lib"
  cp /opt/lab-case-config/cve-2023-42795/lab-fault.jar "$CATALINA_HOME/webapps/lab/WEB-INF/lib/lab-fault.jar"
fi

if [ "${LAB_CASE:-}" = "CVE-2024-52318" ]; then
  mkdir -p "$CATALINA_HOME/webapps/lab/META-INF" "$CATALINA_HOME/webapps/lab/WEB-INF/lib"
  cp /opt/lab-case-config/cve-2024-52318/context.xml "$CATALINA_HOME/webapps/lab/META-INF/context.xml"
  cp /opt/lab-case-config/cve-2024-52318/web.xml "$CATALINA_HOME/webapps/lab/WEB-INF/web.xml"
  cp /opt/lab-case-config/cve-2024-52318/lib/*.jar "$CATALINA_HOME/webapps/lab/WEB-INF/lib/"
fi

if [ "${LAB_CASE:-}" = "CVE-2023-28708" ]; then
  mkdir -p "$CATALINA_HOME/webapps/lab/WEB-INF"
  cp /opt/lab-case-config/cve-2023-28708/web.xml "$CATALINA_HOME/webapps/lab/WEB-INF/web.xml"
fi

if [ "${LAB_CASE:-}" = "CVE-2025-55752" ]; then
  mkdir -p "$CATALINA_HOME/webapps/lab/META-INF" "$CATALINA_HOME/webapps/lab/WEB-INF"
  cp /opt/lab-case-config/cve-2025-55752/context.xml "$CATALINA_HOME/webapps/lab/META-INF/context.xml"
  cp /opt/lab-case-config/cve-2025-55752/rewrite.config "$CATALINA_HOME/webapps/lab/WEB-INF/rewrite.config"
  if ! grep -q '<param-name>readonly</param-name>' "$CATALINA_HOME/conf/web.xml"; then
    sed -i '/<param-name>listings<\/param-name>/,/<\/init-param>/{
      /<\/init-param>/a\
        <init-param>\
            <param-name>readonly</param-name>\
            <param-value>false</param-value>\
        </init-param>
    }' "$CATALINA_HOME/conf/web.xml"
  fi
fi

if [ "${LAB_CASE:-}" = "CVE-2026-65182" ]; then
  mkdir -p "$CATALINA_HOME/webapps/lab/META-INF" "$CATALINA_HOME/webapps/lab/WEB-INF"
  cp /opt/lab-case-config/cve-2026-65182/web.xml "$CATALINA_HOME/webapps/lab/WEB-INF/web.xml"
  cp /opt/lab-case-config/cve-2026-65182/context.xml "$CATALINA_HOME/webapps/lab/META-INF/context.xml"
  cp /opt/lab-case-config/cve-2026-65182/lab-65182-constraints.jar "$CATALINA_HOME/lib/lab-65182-constraints.jar"
  cp /opt/lab-case-config/cve-2026-65182/tomcat-users.xml "$CATALINA_HOME/conf/tomcat-users.xml"
fi

if [ "${LAB_CASE:-}" = "CVE-2024-50379" ]; then
  if ! grep -q '<param-name>readonly</param-name>' "$CATALINA_HOME/conf/web.xml"; then
    sed -i '/<param-name>listings<\/param-name>/,/<\/init-param>/{
      /<\/init-param>/a\
        <init-param>\
            <param-name>readonly</param-name>\
            <param-value>false</param-value>\
        </init-param>
    }' "$CATALINA_HOME/conf/web.xml"
  fi
fi

if [ "${LAB_CASE:-}" = "CVE-2023-42795" ] && [ "${LAB_42795_FAULT:-}" = "realistic" ]; then
  if ! id -u labtomcat >/dev/null 2>&1; then
    useradd -r -u 1001 -M -s /usr/sbin/nologin labtomcat
  fi
  mkdir -p /var/lab-42795-upload
  chown labtomcat:labtomcat /var/lab-42795-upload
  chmod 755 /var/lab-42795-upload
  chown -R labtomcat:labtomcat "$CATALINA_HOME"
  exec runuser -u labtomcat -g labtomcat -- "$CATALINA_HOME/bin/catalina.sh" run
fi

exec "$CATALINA_HOME/bin/catalina.sh" run
