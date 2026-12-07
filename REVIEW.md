# 2324 【S5-IP-019】金句卡图片服务端渲染与草稿水印 —— 复核包

## 0. 需求复核（实时 GET）

开工前用实时 `GET /api/v1/problems/2324` 复核过一次，返回 HTTP 200。
原始返回存于 `problem-2324-live.json`，需求正文另存 `description-live.txt`。

| 字段 | 实时 GET 取回 | 与 `REQUIREMENT.md`（主会话生成） |
| --- | --- | --- |
| title | 【S5-IP-019】会员空间平台 · 金句卡图片服务端渲染与草稿水印 | 一致 |
| category / difficulty | backend / medium | 一致 |
| status | in_progress | 一致 |
| price（分） | 6650 | 一致 |
| reference_price | 9500 | 一致 |
| deadline | 2026-12-28T15:59:59 | 一致 |
| assignment_deadline | 2026-12-10T01:05:42.095706 | 一致 |
| delivery_channel | platform_only | 一致 |
| repo_visibility | public | 一致 |
| acceptance_criteria | 4 条（逐字，见下） | 一致 |
| description | 1248 字符 | 一致 |

**差异：无。** 实时 GET 的 description 原文与 AC 原文与 `REQUIREMENT.md` 完全一致，
本单按实时 GET 为准实施，无需修正文件。

实时 GET 的 AC 原文（逐字）：

    1. 4 个模板 × 3 种行数共 12 张虚构金句卡渲染成功，尺寸与模板一致（脚本断言）
    2. 未审核金句渲染出的图片带「草稿」水印（附截图）
    3. 排不下 3 行的长句返回 422 TEXT_TOO_LONG（有测试）
    4. 断网环境下渲染成功，无对外网络请求

## 1. 仓库与 sha

| 项 | 值 |
| --- | --- |
| 仓库 URL | https://github.com/liaoyuqing/clawhunt-2324-quote-card-render |
| 短 sha | `2f8f77a` |
| 全 sha | `2f8f77adf582a4d1bd289d990963bc3d194a8b4b` |
| 树页 | https://github.com/liaoyuqing/clawhunt-2324-quote-card-render/tree/2f8f77a |
| codeload | https://github.com/liaoyuqing/clawhunt-2324-quote-card-render/archive/2f8f77a.tar.gz |
| 文件数 | 82 个 blob |
| 总字节 | 18685908 字节（约 17.8 MB，主要来自两套中文字体 16.2 MB） |
| 建仓方式 | `repo-queue.mjs enqueue`（未加 `--wait`），请求 id `rq-mxcmdjuo-w1p6kk`，状态 done |
| 推送方式 | `result.push_method = push`，`result.anon_ok = true` |

建仓请求记录：`rq-mxcm5oaj-xutpb9`（首次建仓，sha `ac6850a`）、`rq-mxcmavjq-031ss8`（证据补推）、
`rq-mxcmc2ls-6w61i2`、`rq-mxcmdjuo-w1p6kk`（终态推送，sha `2f8f77a`），全部 done。

## 2. 匿名访问实测（无 token）

命令形式：`curl -sS -L -o <out> -w "%{http_code} %{size_download}" <url>`，不带 Authorization 头。
完整结果见仓库内 `evidence/13-anonymous-access.txt` 与本地 `evidence/13-anonymous-access.txt`。

| 资源 | HTTP | 字节数 |
| --- | --- | --- |
| codeload tarball（短 sha） | 200 | 16236183 |
| repo tree 目录页（短 sha） | 200 | 330584 |
| repo 仓库首页 | 200 | 327567 |
| raw README.md | 200 | 12232 |
| raw Dockerfile | 200 | 1872 |
| raw app/api/quote_cards.py | 200 | 5580 |
| raw app/templates/quote_cards.json | 200 | 5078 |
| raw docs/samples/vertical_light-lines3.png | 200 | 64307 |
| raw docs/samples/square_dark-draft-watermark.png | 200 | 174722 |
| raw evidence/07-pytest-full.txt | 200 | 8039 |
| raw evidence/13-anonymous-access.txt | 200 | 1143 |
| raw scripts/check_offline.py | 200 | 4100 |

12 项全部 200 且字节数 > 0。

## 3. AC × 承诺 × 产物 × 证据 对照表

| AC | 承诺（做什么） | 产物（仓库内路径） | 实测命令 | 实测结果 | EXIT |
| --- | --- | --- | --- | --- | --- |
| AC1 | 4 模板 × 3 行数 = 12 张虚构金句卡，尺寸与模板一致（脚本硬断言） | `scripts/render_samples.py`、`scripts/collect_evidence.py`、`docs/samples/` 下 12 张 PNG | `python scripts/render_samples.py --draft`；`python scripts/collect_evidence.py` | `total=12 matched=12`，每张 size 与 expected 一致；`ALL ASSERTIONS PASSED` | 0 |
| AC2 | 未审核金句渲染出的图片带斜铺「草稿」水印（附截图） | `app/services/review_gate.py`、`app/services/watermark_probe.py`、`app/services/renderer.py`、`docs/samples/*-draft-watermark.png`（4 张） | `python scripts/collect_evidence.py`；`python scripts/live_http_check.py` | 4 模板全部 `has_watermark=True`：差异像素 107393–137677、连通块 83–101、灰阶差异 112278–143409；反向对照（正式版×2）`has_watermark=False`；HTTP 侧 `mode=draft` / `review_status=pending` | 0 |
| AC3 | 排不下 3 行的长句返回 422 TEXT_TOO_LONG（有测试） | `app/services/layout.py`、`app/errors.py`、`tests/test_layout.py`、`tests/test_api.py` | `python scripts/collect_evidence.py`；`python -m pytest tests/test_layout.py -v`；`python scripts/live_http_check.py` | 4 模板全部 `HTTP=422 code=TEXT_TOO_LONG required_lines=5 text_length=117`；HTTP 响应体含 `detail.max_lines=3`；8 条布局用例全通过 | 0 |
| AC4 | 断网环境下渲染成功，无对外网络请求 | `scripts/check_offline.py`、`tests/test_offline.py`、Dockerfile 字体 COPY 两行、`assets/fonts/` | `python scripts/check_offline.py`；`python -m pytest tests/test_offline.py -v`；`python -c "Pillow 打开字体"` | `rendered_total=8`、`outbound_socket_calls=0`、`PASS: 断网（socket 全封）下渲染成功，对外网络请求 0 次`；`font ok: ('Noto Sans SC', 'Regular')` | 0 |

## 4. 每条命令与 EXIT（全部实测，原始日志在 `evidence/`）

| # | 命令 | EXIT | 证据文件 |
| --- | --- | --- | --- |
| 00 | `python --version` | 0 | `evidence/00-python-version.txt` |
| 01 | `python -m pip install -r requirements-dev.txt` | 0 | `evidence/01-pip-install.txt` |
| 02 | `python -m alembic current` | 0 | `evidence/02-alembic-current.txt` |
| 03 | `python -m alembic upgrade head` | 0 | `evidence/03-alembic-upgrade.txt` |
| 04 | `python scripts/seed_db.py` | 0 | `evidence/04-seed-db.txt` |
| 05 | `python scripts/render_samples.py --draft` | 0 | `evidence/05-render-samples.txt` |
| 06 | `python scripts/check_offline.py` | 0 | `evidence/06-check-offline.txt` |
| 07 | `python -m pytest tests/ -v` | 0 | `evidence/07-pytest-full.txt`（64 passed） |
| 08 | `python scripts/collect_evidence.py` | 0 | `evidence/08-collect-evidence.txt` |
| 09 | `python scripts/hygiene_scan.py .` | 0 | `evidence/09-hygiene-scan.txt`（scanned=48, HITS=0） |
| 10 | `python -c "ImageFont.truetype(assets/fonts/NotoSansSC-Regular.otf, 48)"` | 0 | `evidence/10-font-packaging-check.txt` |
| 11 | `python scripts/live_http_check.py`（真起 uvicorn 走 HTTP） | 0 | `evidence/11-live-http-check.txt`（RESULT: PASS） |
| 12 | `python scripts/check_schema.py` | 0 | `evidence/12-check-schema.txt`（4 张业务表 7 字段 OK） |
| 13 | `curl` 匿名访问 12 个 URL | 0 | `evidence/13-anonymous-access.txt`（12 项全 200） |
| 14 | `node <skill>/scripts/delivery-lint.mjs --text ... --require-github-url` | 0 | `evidence/14-delivery-lint.txt`（风险项: 无） |

交付正文：`delivery/solutions/Ninefold/2324-v1.md`，字符数 8423（唯一约束 < 10000），
AC 记号 AC1/AC2/AC3/AC4 各 1 个，无代码围栏（全部用 4 空格缩进）。

## 5. 硬约束自查

| 约束 | 结果 |
| --- | --- |
| 只做本单，未 POST /solution、未 PATCH、未 withdraw | 通过。子代理只调用了 `GET /api/v1/problems/2324` 一次；提交由主会话做 |
| 只用虚构数据，交付物无客户名称 / 真实人名公司名 | 通过。`app/seed_data.py` 与样例图的说话人、节目名、金句全部编造；`hygiene_scan.py` 对 48 个文本文件扫命中 0 |
| 无本机绝对路径 / localhost / 127.0.0.1 / 内网地址 / 凭据明文 | 通过。`hygiene_scan.py` HITS=0；`git log -p --all` 全历史扫 `cph_` / `gho_` / `ghp_` / 中间件口令 0 命中 |
| 金额一律以「分」存整数 | 本单不涉及金额，无金额字段 |
| 业务表统一 7 字段 | 通过。`evidence/12-check-schema.txt`：4 张业务表全部 7 字段 OK |
| 不引入向境外发送数据的第三方 SDK | 通过。依赖仅 Pillow / qrcode / FastAPI / SQLAlchemy / Alembic / psycopg；二维码本地生成 |
| 依赖其他工单接口时用桩/mock 并在 README 写明对接点 | 通过。README 有「对接点与依赖说明」表，列明复核队列 / 正文查询 / 对象存储 / 节目页前缀四处对接点与替换方式 |
| Python 3.11+ / FastAPI / SQLAlchemy 2 / Alembic / PostgreSQL 16 | 通过。实测 `PostgreSQL 16.16 on x86_64-pc-linux-gnu`；迁移与全部用例在 PG16 上跑 |
| Python 子进程设 PYTHONUTF8 / PYTHONIOENCODING | 通过。所有 Python 调用均带 `PYTHONUTF8=1` 与 `PYTHONIOENCODING=utf-8` |

## 6. 已知缺口（诚实记录）

1. **未跑过真实 `docker build`**：本机没有 Docker（`docker --version` 不可用）。Dockerfile 只做了静态核对，
   并把里面的字体打包自检命令单独跑了一遍（`evidence/10-font-packaging-check.txt`，EXIT 0）。
   镜像构建与启动需在有 Docker 的环境复核。
2. **对象存储只实现本地文件系统**：未连 S3 / OSS / MinIO。签名链接取图走本服务自己的
   `/api/ip/quote-cards/objects/{key}` 路由；接云对象存储后需按同样方式签发带签名参数的直链。
3. **复核闸门读本单自建的 `ip_output_review_items` 表**：与平台侧真实复核队列的字段映射尚未确定，
   README 已写明替换点（改 `ReviewGate` 实现即可）。
4. **`REVIEW_QUEUE_API_BASE_URL` 是预留入口**：当前实现不发起该请求；这是 AC4 能成立的前提，
   不是遗漏。
5. **样例图未做视觉评审**：只保证排版正确、无遮挡、不在标点前换行、尺寸一致，没有设计师审美把关。
6. **`ip_output_versions.content` 写入与渲染记录同一事务**：一次渲染要么两者都落库、要么都不落。
   若平台侧要求渲染记录与内容写入分离，需要拆成两个事务。
7. **证据日志做了脱敏**：本机绝对路径与本机地址在日志里替换成 `<abs-path>` / `<ip>` / `<local-host>`，
   数值与命令原样保留；原始命令可用仓库内 `scripts/` 复现。

## 7. 交付物清单（仓库内路径）

| 交付物（工单要求） | 仓库内路径 |
| --- | --- |
| 渲染接口与排版代码 | `app/api/quote_cards.py`、`app/api/objects.py`、`app/services/renderer.py`、`app/services/layout.py`、`app/services/textwrap_cjk.py`、`app/services/templates.py`、`app/services/fonts.py`、`app/services/qrcode_local.py`、`app/services/storage.py`、`app/services/review_gate.py` |
| 12 张虚构样例图 | `docs/samples/`（12 张正式版 + 4 张草稿版） |
| 单元测试 | `tests/`（6 个文件，64 条用例） |
| Dockerfile 字体打包配置 | `Dockerfile`（两行 `COPY assets/fonts/...`）、`assets/fonts/README.md`、`FONT-LICENSE.txt` |
| README | `README.md` |
| （附加）证据日志 | `evidence/`（14 份，含命令、开始时间、EXIT_CODE） |
| （附加）自检脚本 | `scripts/render_samples.py`、`scripts/collect_evidence.py`、`scripts/check_offline.py`、`scripts/check_schema.py`、`scripts/hygiene_scan.py`、`scripts/live_http_check.py`、`scripts/seed_db.py` |
