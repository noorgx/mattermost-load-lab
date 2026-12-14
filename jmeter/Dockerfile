# Apache JMeter 5.6.3 on Temurin 21 (no maintained official image).
FROM eclipse-temurin:21-jre
ARG JMETER_VERSION=5.6.3
RUN apt-get update && apt-get upgrade -y --no-install-recommends && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/* \
    && curl -fsSL https://archive.apache.org/dist/jmeter/binaries/apache-jmeter-${JMETER_VERSION}.tgz | tar -xz -C /opt \
    && ln -s /opt/apache-jmeter-${JMETER_VERSION}/bin/jmeter /usr/local/bin/jmeter
WORKDIR /work
ENTRYPOINT ["jmeter"]
