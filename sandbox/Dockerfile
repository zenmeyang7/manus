FROM debian:trixie

ENV DEBIAN_FRONTEND=noninteractive
ENV HOSTNAME=sandbox

# 网络不稳时自动重试，避免大包下载中途 Connection failed
RUN printf 'Acquire::Retries "10";\nAcquire::http::Timeout "120";\nAcquire::https::Timeout "120";\n' \
      > /etc/apt/apt.conf.d/99-retries

# 使用国内镜像源（Debian 官方仓库里 chromium 是真实二进制包，不是 snap 过渡包）
RUN rm -f /etc/apt/sources.list /etc/apt/sources.list.d/*.sources && \
    printf '%s\n' \
      'deb http://mirrors.aliyun.com/debian trixie main contrib non-free non-free-firmware' \
      'deb http://mirrors.aliyun.com/debian trixie-updates main contrib non-free non-free-firmware' \
      'deb http://mirrors.aliyun.com/debian-security trixie-security main contrib non-free non-free-firmware' \
      > /etc/apt/sources.list

# 更新安装基础软件
RUN apt-get update && apt-get install -y \
    sudo bc curl wget gnupg supervisor \
    xterm socat xvfb x11vnc websockify \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -d /home/ubuntu -s /bin/bash ubuntu && \
    echo "ubuntu ALL=(ALL) NOPASSWD:ALL" > /etc/sudoers.d/ubuntu

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libssl-dev zlib1g-dev libncurses-dev libreadline-dev \
    libsqlite3-dev libffi-dev libbz2-dev liblzma-dev libgdbm-dev wget ca-certificates && \
    wget https://repo.huaweicloud.com/python/3.12.7/Python-3.12.7.tgz && \
    tar xf Python-3.12.7.tgz && cd Python-3.12.7 && \
    ./configure --enable-optimizations --with-ensurepip=install && \
    make -j$(nproc) && make altinstall && \
    ln -sf /usr/local/bin/python3.12 /usr/bin/python3.12 && \
    ln -sf /usr/local/bin/pip3.12 /usr/bin/pip3.12 && \
    apt-get clean && rm -rf /var/lib/apt/lists/*

# 使用 pip3.12 设置pip源
RUN pip3.12 config set global.index-url https://mirrors.aliyun.com/pypi/simple/

# 安装node.js 24.x版本(LTS)
RUN mkdir -p /etc/apt/keyrings && \
    curl -fsSL https://deb.nodesource.com/gpgkey/nodesource-repo.gpg.key | gpg --dearmor -o /etc/apt/keyrings/nodesource.gpg && \
    echo "deb [signed-by=/etc/apt/keyrings/nodesource.gpg] https://deb.nodesource.com/node_24.x nodistro main" > /etc/apt/sources.list.d/nodesource.list && \
    apt-get update && \
    apt-get install -y nodejs && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

RUN npm config set registry https://registry.npmmirror.com

RUN apt-get update && apt-get install -y --no-install-recommends chromium && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

RUN apt-get update && apt-get install -y \
    fonts-noto-cjk \
    fonts-noto-color-emoji \
    locales \
    && sed -i '/^# *zh_CN.UTF-8/s/^# *//' /etc/locale.gen \
    && locale-gen \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

ENV LANG=zh_CN.UTF-8 \
    LANGUAGE=zh_CN:zh \
    LC_ALL=zh_CN.UTF-8

WORKDIR /sandbox

COPY requirements.txt .

RUN pip3.12 install --no-cache-dir -r requirements.txt

COPY . .

COPY supervisord.conf /etc/supervisor/conf.d/sandbox.conf

# 8080(fastapi) 9222(CDP) 5900(VNC) 5901(Websocket)
EXPOSE 8080 9222 5900 5901

ENV CHROME_ARGS=""
ENV UVI_ARGS=""

CMD ["supervisord","-n","-c","/sandbox/supervisord.conf"]