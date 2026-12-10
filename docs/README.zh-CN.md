# SONOFF Device Hub Extensions

[English](../README.md) · 简体中文

本仓库维护 [SONOFF Device Hub](https://github.com/viys/sonoff-device-hub) 使用的设备匹配规则、自动化蓝图、ZHA Quirk 来源和 Dashboard 卡片。Hub 读取生成的目录，在 Home Assistant 中显示扩展和可用更新。

- [贡献指南](CONTRIBUTING.zh-CN.md)说明如何新增或修改设备和扩展，以及怎样在本地验证。

## 仓库结构

| 路径 | 内容 |
| --- | --- |
| `devices/catalog.yaml` | 型号匹配规则和扩展 ID |
| `blueprints/automation/sonoff/` | 带版本的 Home Assistant 自动化蓝图 |
| `quirks/catalog.yaml` | 固定到上游提交的 Quirk 来源 |
| `dashboard/catalog.yaml` | 自有卡片和选入目录的上游来源 |
| `dashboard/sonoff/` | 自有 Dashboard 卡片模块 |
| `tools/catalog/` | 目录生成器、来自 Hub 的共享契约文件及测试 |
| `tools/blueprints/` | 离线蓝图运行器和覆盖率工具 |

## 预览目录

在仓库根目录执行以下命令，将 `OWNER/REPO` 替换为目录要引用的 Extensions 仓库。

```sh
python -m pip install PyYAML jsonschema
python tools/catalog/generate_catalog.py --repository OWNER/REPO --ref master --output build/catalog.json
```

命令从当前工作树离线生成 schema 1 目录。在 Hub 中选择 **More actions → Catalog source → Paste JSON**，粘贴生成的内容。扩展文件发布前可用它预览设备匹配。自有文件的 URL 按命令中的仓库和 ref 生成，离线生成时第三方卡片的下载 URL 尚未解析。

## 目录发布流程

仓库已有[目录契约检查](../.github/workflows/catalog-check.yml)和 [GitHub Pages 发布 workflow](../.github/workflows/publish-catalog.yml)，后者用于发布 `/catalog.json` 及其引用的 Quirk 脚本。首次发布、生产核验和回滚的维护步骤将在 workflow 定稿后补充。

## 许可证

[Apache License 2.0](../LICENSE)。第三方代码保留原许可证。
