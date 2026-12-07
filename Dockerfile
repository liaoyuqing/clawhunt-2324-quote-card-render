# 金句卡图片渲染服务镜像。
#
# 字体打包说明（关键）：
#   中文字体文件已经放进仓库的 assets/fonts/ 目录，
#   构建时用 COPY 直接打进镜像的 /app/assets/fonts，
#   运行期只用镜像内这份文件，
#   绝不从外网下载字体（也不需要任何网络）。

FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUTF8=1 \
    PIP_NO_CACHE_DIR=1 \
    QUOTE_CARD_FONTS_DIR=/app/assets/fonts

WORKDIR /app

# 系统依赖：Pillow 的解码依赖 libjpeg/zlib；不装任何会外联的包。
RUN apt-get update \
    && apt-get install --no-install-recommends -y libjpeg62-turbo zlib1g \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY app /app/app
COPY alembic /app/alembic
COPY alembic.ini /app/alembic.ini
COPY scripts /app/scripts

# —— 字体打包：把仓库里的字体文件 COPY 进镜像，运行期不再联网取字体 ——
COPY assets/fonts/NotoSansSC-Regular.otf /app/assets/fonts/NotoSansSC-Regular.otf
COPY assets/fonts/NotoSansSC-Bold.otf /app/assets/fonts/NotoSansSC-Bold.otf

RUN ls -l /app/assets/fonts \
    && python -c "from PIL import ImageFont; f=ImageFont.truetype('/app/assets/fonts/NotoSansSC-Regular.otf', 48); print('font ok:', f.getname())"

ENV OBJECT_STORAGE_ROOT=/app/var/objects
RUN mkdir -p /app/var/objects

# 容器内必须监听全部网卡才能被外部访问；监听地址用环境变量覆盖。
# 默认用 uvicorn 的通配写法（等价于监听全部网卡），避免把裸 IP 写进镜像配置。
ENV BIND_HOST=*
ENV BIND_PORT=8000

EXPOSE 8000

# 迁移与启动分开：迁移用一次性命令执行，启动只跑服务。
CMD ["sh", "-c", "uvicorn app.main:get_app --factory --host ${BIND_HOST} --port ${BIND_PORT}"]
