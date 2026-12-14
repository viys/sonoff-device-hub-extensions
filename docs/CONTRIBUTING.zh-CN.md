# 为 SONOFF Device Hub Extensions 做贡献

[English](../CONTRIBUTING.md) · 简体中文

本仓库维护设备与扩展数据。[SONOFF Device Hub](https://github.com/viys/sonoff-device-hub) 维护 Home Assistant 集成与共享目录契约。请在同一次变更中包含扩展定义、设备引用和相关测试。

日常开发合入 `dev`。生产 GitHub Pages 的 `/catalog.json` 只来自 `master`。预览 `/preview/catalog.json` 来自 `dev`，供 Hub **目录源 → 粘贴网址** 在晋升前验证。

## 添加设备或匹配规则

1. 在 [`devices/catalog.yaml`](../devices/catalog.yaml) 增加稳定设备 ID，并设置 `model` 与 `integrations`。
2. 核对 Home Assistant 中记录的设备标识。默认规则匹配制造商 `SONOFF`。ZHA 使用 `model`，Zigbee2MQTT 在 `mqtt` 集成下使用 `model_id`。例外情况按共享 schema 定义 `match_rules`。
3. 在设备的 `blueprints`、`quirks` 或 `dashboard` 列表中引用已有扩展 ID。仅新增型号时可省略扩展引用。
4. 若影响用户兼容性，请在 PR 中说明受影响型号、集成与已验证前提。

## 添加或更新 Blueprint

1. 将自动化 YAML 放在 [`blueprints/automation/sonoff/`](../blueprints/automation/sonoff)。以不含 `.yaml` 的文件名作为 Blueprint ID。第一行写 `# sonoff_version: X.Y.Z`，变更时更新版本。
2. 在 YAML 中描述角色与所需设备或实体，并声明最低 Home Assistant 版本。
3. 将 ID 加入适用设备的 `blueprints` 列表。在 [`blueprints/tests/`](../blueprints/tests) 添加或更新匹配的 `test_<filename>.py`，覆盖支持的集成、输入校验，以及变更涉及的状态流转或时序。

## 注册或更新 ZHA Quirk

1. 在 [`quirks/catalog.yaml`](../quirks/catalog.yaml) 设置 `repository`、`file`、完整 40 位 `commit` 与 SemVer `version`。用 `pr` 或 `branch` 标明提交来源。
2. 将 ID 加入适用设备的 `quirks` 列表。确认上游脚本为所有引用设备明确注册了 ZHA 制造商与型号。
3. 更新来源时记录上游变更与版本。本地生成写入固定下载 URL。发布构建会在线核验提交出处、上游脚本与设备身份。

## 添加或更新 Dashboard 卡片

| 来源 | 注册方式 |
| --- | --- |
| 第一方卡片 | 将 JS 放在 [`dashboard/sonoff/`](../dashboard/sonoff)，第一行写 `// sonoff_version: X.Y.Z`。在 [`dashboard/catalog.yaml`](../dashboard/catalog.yaml) 的 `sonoff` 下添加元数据与 `integrations`。 |
| 第三方卡片 | 在 `dashboard/catalog.yaml` 的 `upstream` 下添加 `repository`、标题、作者、许可与 `integrations`。上游须发布带 JS 资源的稳定 GitHub Release。默认资源名为 `<id>.js`，不同则设置 `asset`。 |

将卡片 ID 加入设备的 `dashboard` 列表，并用卡片的 `integrations` 声明支持的集成。第一方协议辅助函数请在 [`dashboard/tests/`](../dashboard/tests) 补充 Node 测试。

## 提交前校验

在仓库根目录运行：

```sh
python -m pip install -r config/testing/requirements.txt
python tools/catalog/generate_catalog.py --repository OWNER/REPO --ref master --output build/catalog.json
python -B -m unittest discover -s tools/catalog/tests
python -B -m unittest discover -s blueprints/tests -t blueprints
python -m tools.blueprints.run_coverage
npm ci --prefix dashboard
node tools/dashboard/run_coverage.mjs
```

覆盖率门禁见 [`config/testing/`](../config/testing)。同仓 PR 会跑同一套 checks，并由机器人更新覆盖率评论。

Hub 预览可用 **粘贴 JSON**，或在 `dev` Pages 发布后用 **粘贴网址**：

`https://viys.github.io/sonoff-device-hub-extensions/preview/catalog.json`

官方源仍为：

`https://viys.github.io/sonoff-device-hub-extensions/catalog.json`

## 合入后发布

1. 合入 `dev`，双路径 Pages 组装会刷新 `/preview/catalog.json`。
2. 在 Hub 换源到预览网址并验证。
3. 获得发布批准后，在验证过的 `dev` 最新提交上推送新的 `vX.Y.Z` 标签。[标签发布工作流](../.github/workflows/release.yml) 在五项检查通过后复核标签和分支，将 `master` 快进到同一提交，再启动 Pages。无需再将 `dev` 通过 Squash 合入 `master`。
4. 单独检查 Pages 运行结果，确认正式目录与预览目录正常。若已快进但 Pages 发布失败，在 `master` 上重新运行 Pages 工作流，保留原标签。
