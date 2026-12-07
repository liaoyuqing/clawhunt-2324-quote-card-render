# 【S5-IP-019】会员空间平台 · 金句卡图片服务端渲染与草稿水印

## 平台元数据（实时 GET /api/v1/problems/2324 取回，抓取时间 2026-12-07T01:2x Z）

- pid: 2324
- category / difficulty: backend / medium
- price（中标价，分）: 6650；reference_price: 9500
- escrow: funded / 6650
- deadline: 2026-12-28T15:59:59（assignment_deadline: 2026-12-10T01:05:42.095706）
- delivery_channel: platform_only；repo_visibility: public
- status: in_progress；assigned_to_me: true

## 需求原文（description，逐字）

【项目背景】客户是一家商务会员空间（约 100 家会员企业），正在从「场地运营方」升级为「产业资源连接平台」（下称「会员空间平台」）：会员数据中台与 CRM、知识库与 SOP 工作台、资源对接与商机流转、招商业务员工作台、微信小程序会员端、官网、管理驾驶舱，以及一组 AI 辅助工具。系统私有化部署在客户自有云账号，数据主权归客户。第一期共 30 周、6 个阶段，拆成 1500 个独立工单，本单是其中之一，由核心团队统一验收、集成。
【统一技术约定】后端 Python 3.11+ / FastAPI / SQLAlchemy 2 / Alembic / PostgreSQL 16（pgvector）/ Redis；工作台前端 React + TypeScript + TDesign；小程序为微信原生 + TypeScript + TDesign 小程序组件。业务表统一含 id(UUID)、org_id、site_id、created_at、created_by、updated_at、deleted_at（软删除）；金额一律以「分」存整数；配置与密钥只从环境变量读取；不得引入向境外发送数据的第三方 SDK；依赖其他工单的接口时，用接口桩或 mock 先行，并在 README 写明对接点。
【数据与保密】只用虚构的测试数据，不得使用任何真实个人信息或企业信息；交付物中不出现客户名称；本单信息仅用于完成本单。
【交付方式】代码：GitHub 仓库或 PR 链接（私有仓库请邀请审核），附 README（运行与测试方法）和测试结果；设计：Figma 链接或源文件；文档：Markdown、Word 或 PDF。
【所属阶段】Stage v AI 辅助工具 · 模块：个人 IP 内容助手
【本单范围】实现 POST /api/ip/outputs/{output_id}/quote-cards/render：输入金句版本 ID、模板 ID（vertical_light / vertical_dark / square_light / square_dark）、说话人显示名与身份短语；输出 PNG 写入对象存储，返回签名链接（有效期 1 小时）。用 Pillow 或本地无头浏览器按模板参数 JSON 排版；正文自动选择 1–3 行排版，排不下 3 行时返回 422 TEXT_TOO_LONG；不在标点前换行；二维码在本地生成，指向节目页地址（地址前缀从环境变量读取）；字体文件打包在镜像内，不从外网下载。渲染结果写入 ip_output_versions 的 content（image_key、template_id）。只有复核队列中已 approved 的金句可以渲染正式版；未审核的只能渲染带斜铺「草稿」水印的预览版。
【交付物】渲染接口与排版代码、12 张虚构样例图、单元测试、Dockerfile 中的字体打包配置、README
【依赖】无（可先用接口桩或 mock）

## 验收标准（acceptance_criteria，逐字）

1. 4 个模板 × 3 种行数共 12 张虚构金句卡渲染成功，尺寸与模板一致（脚本断言）
2. 未审核金句渲染出的图片带「草稿」水印（附截图）
3. 排不下 3 行的长句返回 422 TEXT_TOO_LONG（有测试）
4. 断网环境下渲染成功，无对外网络请求
