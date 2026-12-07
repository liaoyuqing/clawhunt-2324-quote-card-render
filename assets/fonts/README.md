# 字体打包说明

本目录的字体文件会随 Docker 镜像一起打包，运行期**不从外网下载字体**。

## 打包方式

`Dockerfile` 里用 `COPY` 直接把文件放进镜像：

    COPY assets/fonts/NotoSansSC-Regular.otf /app/assets/fonts/NotoSansSC-Regular.otf
    COPY assets/fonts/NotoSansSC-Bold.otf    /app/assets/fonts/NotoSansSC-Bold.otf

镜像构建后会立刻自检一次（字体能否被 Pillow 打开）：

    RUN ls -l /app/assets/fonts \
        && python -c "from PIL import ImageFont; f=ImageFont.truetype('/app/assets/fonts/NotoSansSC-Regular.otf', 48); print('font ok:', f.getname())"

运行期由 `QUOTE_CARD_FONTS_DIR`（镜像里设为 `/app/assets/fonts`）告诉服务去哪读；
也可以用 `QUOTE_CARD_FONT_REGULAR` / `QUOTE_CARD_FONT_BOLD` 单独指定两个字体路径。

## 字体信息

| 文件 | 字体名 | 版本 | 授权 |
| --- | --- | --- | --- |
| `NotoSansSC-Regular.otf` | Noto Sans SC Regular | Version 2.002 | SIL Open Font License 1.1 |
| `NotoSansSC-Bold.otf` | Noto Sans SC Bold | Version 2.002 | SIL Open Font License 1.1 |

两套字体均为 SIL Open Font License 1.1，允许随软件一起分发与嵌入，
授权全文见仓库根目录的 `FONT-LICENSE.txt`。

## 替换字体的做法

把新字体文件放进本目录（文件名可自定义），改 `Dockerfile` 里对应的 `COPY` 行，
再用 `QUOTE_CARD_FONT_REGULAR` / `QUOTE_CARD_FONT_BOLD` 指向新文件即可。
代码不依赖具体字体文件名，只依赖「能显示中文的 TTF/OTF」这一条件。
