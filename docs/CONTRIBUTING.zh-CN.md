# 贡献指南

[English](../CONTRIBUTING.md) · 简体中文

本仓库维护设备与扩展数据。[Hub](https://github.com/viys/sonoff-device-hub)维护 Home Assistant 集成和共享目录契约。新增或修改扩展时，将扩展定义、设备引用和相关测试放在同一次变更中。

## 新增设备或匹配规则

1. 在 [`devices/catalog.yaml`](../devices/catalog.yaml) 新增稳定的设备 ID，填写 `model` 和 `integrations`。
2. 核对 Home Assistant 中的真实设备标识。默认匹配为厂商 `SONOFF`；ZHA 使用 `model`，Zigbee2MQTT 对应目录中的 `mqtt` 并使用 `model_id`。需要例外时，按共享 Schema 定义 `match_rules`。
3. 在设备的 `blueprints`、`quirks` 或 `dashboard` 中引用已登记的扩展 ID。仅添加型号时可省略扩展引用。
4. 若影响用户可见的支持范围，在 Pull Request 中注明受影响的型号、接入方式和已验证的前置条件。

## 新增或更新 Blueprint

1. 将自动化 YAML 放在 [`blueprints/automation/sonoff/`](../blueprints/automation/sonoff)，文件名去掉 `.yaml` 后即为蓝图 ID。首行使用 `# sonoff_version: X.Y.Z`，更新蓝图时同步更新版本。
2. 在 YAML 中写清使用角色、需要的设备或实体，以及 Home Assistant 最低版本。
3. 在适用设备的 `blueprints` 列表中引用 ID，并在 [`blueprints/tests/`](../blueprints/tests) 添加或更新对应的 `test_<文件名>.py`。覆盖受支持接入方式、输入校验和这次修改涉及的状态或时序。

## 登记或更新 ZHA Quirk

1. 在 [`quirks/catalog.yaml`](../quirks/catalog.yaml) 登记 `repository`、`file`、完整 40 位 `commit` 和 SemVer `version`。用 `pr` 或 `branch` 标记提交来源，两者选择其一。
2. 在设备的 `quirks` 列表中引用该 ID，确认上游脚本明确登记了所有被该条目引用的 ZHA 厂商和型号。多个型号复用一个 Quirk 时，也逐个核对。
3. 更新来源时记录上游改动和版本。本地生成只写入固定下载地址，提交归属、上游脚本和型号身份由发布构建在线检查。

## 新增或更新 Dashboard 卡片

| 来源 | 登记方式 |
| --- | --- |
| 自有卡片 | 将 JS 放在 [`dashboard/sonoff/`](../dashboard/sonoff)，首行写 `// sonoff_version: X.Y.Z`。在 [`dashboard/catalog.yaml`](../dashboard/catalog.yaml) 的 `sonoff` 下填写卡片元数据和支持的 `integrations`。 |
| 第三方卡片 | 在 `dashboard/catalog.yaml` 的 `upstream` 下登记 `repository`、标题、作者、许可证和 `integrations`。上游需要提供带 JavaScript 资产的稳定 GitHub Release。默认资产名为 `<id>.js`，其他名称通过 `asset` 指定。 |

将卡片 ID 加入对应设备的 `dashboard` 列表。接入限制写在卡片的 `integrations` 中。提交第三方来源时，核对许可证、Release 资产和实体要求。离线目录可用于检查关联，发布构建负责解析当前可用的上游资产。

## 提交前验证

从仓库根目录运行以下命令，将 `OWNER/REPO` 替换为目录要引用的 Extensions 仓库。只改目录时运行目录生成和目录测试，涉及蓝图时也运行蓝图测试。

```sh
python -m pip install PyYAML jsonschema
python tools/catalog/generate_catalog.py --repository OWNER/REPO --ref master --output build/catalog.json
python -B -m unittest discover -s tools/catalog/tests
python -B -m unittest discover -s blueprints/tests -t blueprints
```

可以在 Hub 的 **Catalog source → Paste JSON** 预览匹配。若要验证分支中的自有资产，生成时将 `--repository` 和 `--ref` 指向已推送且 Home Assistant 能访问的分支。记录已通过的离线检查、HA 验证和真机验证。

涉及共享目录契约时，先以 Hub 的 `catalog.schema.json` 和 `catalog_contract.py` 为准，再同步本仓库 `tools/catalog/` 下的对应文件。[Check catalog contract](../.github/workflows/catalog-check.yml) 会逐文件比较，并运行目录测试。

## 合并后的发布流程

已有 [GitHub Pages 发布 workflow](../.github/workflows/publish-catalog.yml)。首次发布、生产目录核验和回滚步骤在正式 workflow 定稿后补充。贡献阶段使用本地预览和检查结果即可。
