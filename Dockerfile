FROM quay.io/wildfly/wildfly:latest-jdk17

# Pilote JDBC PostgreSQL, installe comme module WildFly
ARG PG_JDBC_VERSION=42.7.4
ADD --chown=jboss:jboss https://repo1.maven.org/maven2/org/postgresql/postgresql/${PG_JDBC_VERSION}/postgresql-${PG_JDBC_VERSION}.jar /tmp/postgresql.jar
COPY --chown=jboss:jboss docker/datasource.cli /tmp/datasource.cli

# Ajoute la datasource CovoitDS, puis efface les traces du serveur embarque
RUN /opt/jboss/wildfly/bin/jboss-cli.sh --file=/tmp/datasource.cli \
 && rm -rf /tmp/postgresql.jar /tmp/datasource.cli \
           /opt/jboss/wildfly/standalone/configuration/standalone_xml_history \
           /opt/jboss/wildfly/standalone/data /opt/jboss/wildfly/standalone/log

# Le WAR est produit par l'etape Build du pipeline (mvn package)
COPY target/covoiturage.war /opt/jboss/wildfly/standalone/deployments/

EXPOSE 8080
