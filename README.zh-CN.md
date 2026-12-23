# detection-templates

带 `{{placeholder}}` 变量的检测规则模板 — Sigma、Splunk SPL、Defender XDR KQL、Elastic EQL、Suricata 与 YARA。规则写一次，按任意指标集或威胁报告渲染。

语言：[English](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

## 内容

| 路径 | 用途 |
| --- | --- |
| `dtpl/templates.json` | 清单：模板 id、类型、路径、标题、声明的变量（是否必填/默认值） |
| `dtpl/templates/sigma/*.yml` | Sigma 模板（服务镜像路径、Run 键、Defender 排除项） |
| `dtpl/templates/splunk/*.spl` | Splunk 搜索模板 |
| `dtpl/templates/defender_xdr/*.kql` | Defender XDR 高级搜寻模板 |
| `dtpl/templates/elastic_eql/*.eql` | Elastic EQL 模板 |
| `dtpl/templates/suricata/*.rules` | Suricata 规则模板 |
| `dtpl/templates/yara/*.yar` | YARA 规则模板 |
| `dtpl/examples/silverfox.json` | 由银狐战役数据生成的示例变量 |
| `dtpl/render.py`、`dtpl/cli.py` | 渲染器、校验器与命令行（`dtpl`） |
| `tests/test_render.py` | 22 项测试：渲染、清单校验、YAML/Suricata/YARA 输出、CLI |

## 快速开始

```bash
python -m dtpl list
python -m dtpl show sigma.win_service_nonbin
python -m dtpl validate
python -m dtpl render sigma.win_service_nonbin --vars dtpl/examples/silverfox.json
python -m dtpl render suricata.dns_query_domain --var rule_msg=test --var domain=evil.test --var sid=7
python -m dtpl render-all --vars dtpl/examples/silverfox.json --out out
```

## 变量

- 占位符写法是 `{{name}}`（花括号内可带空格）。
- 模板未声明的变量会被忽略，因此一份共享变量文件可用于所有模板；`strict=True` 时未知键会报错。
- 必填变量缺失时渲染失败并报出变量名；其余变量用默认值补齐。
- `validate` 检查：占位符都已声明、必填变量被使用、必填变量无默认值、模板 id 唯一、模板文件存在。

## 模板

| id | 类型 | 渲染结果 |
| --- | --- | --- |
| `sigma.win_service_nonbin` | sigma | 某服务键下以 `.jpg`/`.tmp`/… 结尾的注册表 `ImagePath` |
| `sigma.win_run_key_value` | sigma | 指定名称的 Run/RunOnce 值 |
| `sigma.win_defender_exclusion` | sigma | 事件 4657，ObjectName 含 Defender 排除项路径 |
| `splunk.win_run_key` | splunk | 带镜像路径片段的 Run 键注册表变更 |
| `defender_xdr.driver_hash` | defender-xdr | 按驱动 SHA-256 查 `DeviceImageLoadEvents` |
| `elastic_eql.service_imagepath` | elastic-eql | 服务键下的注册表修改 |
| `suricata.dns_query_domain` | suricata | 以某域名结尾的 DNS 查询，带 `sid`/`rev` |
| `yara.sha256_match` | yara | 通过 `hash` 模块匹配 SHA-256 的 PE 文件 |

## 范围

- 模板本身只含通用逻辑与占位符；示例值取自银狐战役已公开指标（不含受害 IP、不含样本二进制）。
- 对随包模板渲染出的 YARA/Sigma 仅做语法级校验；正式部署前请在自己的环境中调优与测试规则。

## 测试

```bash
pip install pyyaml yara-python
python -m unittest discover -s tests -v
```

## 许可

Apache-2.0 — 见 [LICENSE](LICENSE)。
