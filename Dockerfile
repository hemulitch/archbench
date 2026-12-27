# syntax=docker/dockerfile:1
FROM golang:1.27.5-bookworm AS go
FROM golang:1.18.10-bullseye AS go18
FROM rust:1.93.1-bookworm AS rust
FROM eclipse-temurin:17-jdk AS java17
FROM eclipse-temurin:21-jdk AS java21
FROM mcr.microsoft.com/dotnet/sdk:8.0-bookworm-slim AS dotnet8
FROM mcr.microsoft.com/dotnet/runtime:9.0-bookworm-slim AS dotnet9
FROM mcr.microsoft.com/dotnet/sdk:10.0 AS dotnet10
FROM ghcr.io/astral-sh/uv:0.9.26 AS uv
FROM node:25.8.1-bookworm

ARG ARCHBENCH_COMMIT=unknown
ARG ARCHBENCH_DIRTY=true
ENV ARCHBENCH_COMMIT=$ARCHBENCH_COMMIT ARCHBENCH_DIRTY=$ARCHBENCH_DIRTY
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates curl git build-essential pkg-config libssl-dev libffi-dev \
    libxml2-dev libxslt1-dev libsqlite3-dev libicu72 libgssapi-krb5-2 zlib1g \
    unzip procps && rm -rf /var/lib/apt/lists/*
COPY --from=go /usr/local/go /opt/go
COPY --from=go18 /usr/local/go /opt/go18
COPY --from=rust /usr/local/cargo /usr/local/cargo
COPY --from=rust /usr/local/rustup /usr/local/rustup
COPY --from=java17 /opt/java/openjdk /opt/jdk17
COPY --from=java21 /opt/java/openjdk /opt/jdk21
COPY --from=dotnet8 /usr/share/dotnet /opt/dotnet8
COPY --from=dotnet9 /usr/share/dotnet /opt/dotnet10
COPY --from=dotnet10 /usr/share/dotnet /opt/dotnet10
COPY --from=uv /uv /uvx /usr/local/bin/
ARG MAVEN_VERSION=3.9.11
RUN set -eux; url="https://repo.maven.apache.org/maven2/org/apache/maven/apache-maven/${MAVEN_VERSION}/apache-maven-${MAVEN_VERSION}-bin.tar.gz"; \
    curl -fsSL "$url" -o /tmp/maven.tar.gz; \
    curl -fsSL "$url.sha512" -o /tmp/maven.sha512; \
    echo "$(awk '{print $1}' /tmp/maven.sha512)  /tmp/maven.tar.gz" | sha512sum -c -; \
    mkdir /opt/maven; tar -xzf /tmp/maven.tar.gz -C /opt/maven --strip-components=1; \
    rm /tmp/maven.*
ENV PATH="/opt/go/bin:/usr/local/cargo/bin:/opt/jdk21/bin:/opt/maven/bin:/opt/dotnet10:$PATH" \
    JAVA_HOME=/opt/jdk21 ARCHBENCH_JAVA_17_HOME=/opt/jdk17 ARCHBENCH_JAVA_21_HOME=/opt/jdk21 \
    ARCHBENCH_CADDY_GO=/opt/go18/bin/go RUSTUP_HOME=/usr/local/rustup CARGO_HOME=/home/node/.cache/archbench/cargo \
    GOPATH=/home/node/.cache/archbench/go GOCACHE=/home/node/.cache/archbench/go-build \
    GRADLE_USER_HOME=/home/node/.cache/archbench/gradle MAVEN_OPTS=-Dmaven.repo.local=/home/node/.cache/archbench/maven \
    DOTNET_ROOT=/opt/dotnet10 ARCHBENCH_DOTNET_8_ROOT=/opt/dotnet8 ARCHBENCH_DOTNET_10_ROOT=/opt/dotnet10 \
    DOTNET_CLI_HOME=/home/node/.cache/archbench/dotnet NUGET_PACKAGES=/home/node/.cache/archbench/nuget \
    DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_SKIP_FIRST_TIME_EXPERIENCE=1 \
    UV_PYTHON_INSTALL_DIR=/opt/archbench-python UV_CACHE_DIR=/home/node/.cache/archbench/uv \
    PYTHONUNBUFFERED=1
RUN npm install -g opencode-ai@1.2.27 && \
    mkdir -p /opt/archbench /opt/archbench-python /home/node/.cache/archbench && \
    chown -R node:node /opt/archbench /opt/archbench-python /home/node/.cache/archbench
WORKDIR /opt/archbench
COPY --chown=node:node . .
USER node
RUN uv python install 3.12 3.11 3.10.19 && \
    bash docker/install-dependencies.sh && \
    mkdir -p .sources runs reports tasks/t31_tokio_broadcast_close/test/target
ENV PATH="/opt/archbench/.venv/bin:$PATH"
ENTRYPOINT ["bash", "/opt/archbench/docker/entrypoint.sh"]
CMD ["help"]
