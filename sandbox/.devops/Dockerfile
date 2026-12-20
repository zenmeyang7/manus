FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive
ENV UV_PROJECT_ENVIRONMENT="/venv"
ENV UV_LINK_MODE=copy

RUN apt-get update && apt-get install -y \
    ca-certificates git curl openssh-server\
    && rm -rf /var/lib/apt/lists/* \
    && mkdir /var/run/sshd

RUN echo 'root:root' | chpasswd && \
    sed -i 's/#PermitRootLogin prohibit-password/PermitRootLogin yes/' /etc/ssh/sshd_config

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /workspace

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen

# 开放SSH端口 22 和 应用端口(8080)
EXPOSE 22 8080

CMD ["/usr/sbin/sshd","-D"]