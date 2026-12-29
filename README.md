# 每日免费代理

[![每日检测](https://github.com/matthewdailytools/freeproxy/actions/workflows/daily.yml/badge.svg)](https://github.com/matthewdailytools/freeproxy/actions/workflows/daily.yml)

每天北京时间 06:23 计划运行，GitHub 排队可能延迟。也可在 Actions 中选择 **Daily proxy check → Run workflow** 手动更新。

| 下载最近一次成功结果 | 内容 |
| --- | --- |
| [全部通过检测的代理](https://raw.githubusercontent.com/matthewdailytools/freeproxy/main/data/all.txt) | 每行一个 协议://IPv4:端口，按检测耗时升序排列 |
| [未测试](data/untested/) | [合并下载](https://raw.githubusercontent.com/matthewdailytools/freeproxy/main/data/untested/all.txt)，包括未抽中、暂不支持检测的链接 |
| [检测失败](data/failed/) | [合并下载](https://raw.githubusercontent.com/matthewdailytools/freeproxy/main/data/failed/all.txt)，仅表示本轮未通过 |
| [HTTPS](https://raw.githubusercontent.com/matthewdailytools/freeproxy/main/data/https.txt) | TLS 代理 |
| [HTTP](https://raw.githubusercontent.com/matthewdailytools/freeproxy/main/data/http.txt) | 支持 HTTPS CONNECT 的 HTTP 代理 |
| [SOCKS4](https://raw.githubusercontent.com/matthewdailytools/freeproxy/main/data/socks4.txt) | SOCKS4 |
| [SOCKS5](https://raw.githubusercontent.com/matthewdailytools/freeproxy/main/data/socks5.txt) | SOCKS5 |
| [JSON 检测报告](https://raw.githubusercontent.com/matthewdailytools/freeproxy/main/data/results.json) | UTC 完成时间、各来源数量、去重总数、抽测数、通过数及逐条毫秒耗时 |

首次成功后生成文件。每日读取[公开来源](sources.txt)，每日并发拉取，单个来源失败不影响其余来源。每行依次填写裸地址默认协议、唯一名称、GitHub Raw 路径。mixed 表示混合订阅。报告中 sources 逐项列出解析后的数量，0 表示没有可识别条目。支持明文和 Base64 订阅，按完整链接去重。自动按 URI 协议名归档，包括 VLESS、VMess、SS、SSR、Trojan、Hysteria2、TUIC 等。具体以当日来源为准。未测试和失败目录均按 protocol-协议名.txt 分组。未测试链接未经配置校验，可能含不可信参数，请勿直接批量导入。不解析 YAML、JSON 配置文件或无协议名的非标准订阅。裸 IPv4:端口按来源协议处理，混合源默认 HTTP。仅对 HTTP、HTTPS、SOCKS4、SOCKS5 的公网 IPv4 简单地址进行检测，每种协议随机抽测最多 200 条，并发 12。来源获取失败时 JSON 对应值为 null。全部来源无数据时工作流报错并保留上次结果。若有数据但零通过，则通过列表为空，仍发布未测试和失败列表，请检查时间。

检测使用 curl 经代理访问 https://example.com/，启用证书校验，要求 8 秒内返回 HTTP 200 和预期页面标题。耗时包含连接和页面请求，仅代表当次运行环境。未验证匿名性、持续可用性或运营方授权。仅使用获准访问的代理，避免传输账号、密钥及私人数据。

本地运行需要 Python 3.11+ 和 curl。运行 `python -m unittest` 测试，运行 `python collect.py` 更新 data 目录。

## 每周发现新来源

[Weekly source discovery](https://github.com/matthewdailytools/freeproxy/actions/workflows/weekly.yml) 每周一北京时间 15:00 由 GitHub Actions 执行，也可手动运行。无需个人令牌或本地定时任务。

在 GitHub 的 proxy-list 主题中查找近 30 天更新、至少 10 星的公开项目，按星数查看前 50 个。只读取常见目录和指定文件名的文本列表。每轮最多检查 35 个新文件，每位发布者最多新增一个，合计最多新增 5 个。现有来源有效比例低于 80% 时停止扩源。

自动扩源只接收解析后全部为标准公网 IPv4 代理的列表，要求 20 至 50000 条且至少新增 10 条。检查针对格式和增量，未确认来源授权或节点安全性。合格来源写入 sources.txt，从下次每日采集开始参与抽测。其他协议继续通过现有混合订阅收集。没有合格新来源时不提交。
