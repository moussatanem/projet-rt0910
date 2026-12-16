FROM quay.io/wildfly/wildfly:latest-jdk17

# Le WAR est produit par l'etape Build du pipeline (mvn package)
COPY target/covoiturage.war /opt/jboss/wildfly/standalone/deployments/

EXPOSE 8080
