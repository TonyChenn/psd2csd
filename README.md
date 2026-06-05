# psd2csd

规则驱动的 PSD 到 Cocos Studio CSD 转换器。

# 支持cocos studio版本
- v2.3.3.0

## 命名规则

- 只有命名符合 `_@type_name` 的图层或组会参与导出。
- 支持的 `type`：
  - `sprite`
  - `button`
  - `image`
  - `scrollview`
  - `toggle`
  - `text`

例如：

```text
_@button_btnConfirm
_@text_title
_@scrollview_list
```

## 用法

```bash
py -3.14 -m psd2csd.cli input.psd --sample sample.csd --out ui.csd --res-dir res/ui
```

可选参数：

- `--debug-json`：输出调试 JSON，默认与 `.csd` 同名。
- `--sample`：参考的样例 `.csd` 文件，用于对齐根节点和 PropertyGroup 风格。

## 当前限制

- 不含 `_@` 的图层或组会被忽略。
- 只要名称以 `_@` 开头，隐藏图层或组也会参与导出。
- v1 只处理静态 UI 节点，不处理动画时间轴、粒子、骨骼。
- 对于同时包含命名子节点的图片/按钮分组，默认不会再导出整组贴图，避免内容重复叠加。
