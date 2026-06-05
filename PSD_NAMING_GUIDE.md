# PSD 到 Cocos Studio 导出命名规范

这份文档给 UI 使用。

目标是让 UI 按统一规则整理 PSD 后，可以直接导出为：

- `.csd`
- 贴图资源 `.png`
- 调试映射 `.json`

当前导出器只处理静态 UI，不处理动画、时间轴、粒子、骨骼。

## 1. 总规则

- 只有名字里包含 `_@` 的图层或组，才会参与导出。
- 不含 `_@` 的图层或组，全部忽略。
- 只要名称以 `_@` 开头，隐藏图层或组也会参与导出。
- 推荐一个可导出节点单独占一个图层或一个组。
- 如果一个命名组下面还有命名子节点，通常会以子节点为主导出，避免父组整组再额外出一张重复大图。

## 2. 命名格式

统一格式：

```text
_@type_name
```

- `type`：节点类型
- `name`：节点名，会写进 CSD

例如：

```text
_@button_btnConfirm
_@text_title
_@image_bg
_@scrollview_list
```

## 3. 支持的 type

当前支持：

```text
sprite
button
image
scrollview
toggle
text
```

说明：

- `sprite`：普通图片节点
- `image`：图片节点
- `button`：按钮节点
- `scrollview`：滚动容器
- `toggle`：勾选框/开关
- `text`：文本节点

如果写了未支持的类型，导出会报错，不会静默跳过。

## 4. 推荐命名示例

```text
_@image_bg
_@image_panel
_@sprite_iconReward
_@button_btnClose
_@button_btnConfirm
_@button_btnAdd
_@scrollview_list
_@toggle_chkAutoBuy
_@text_title
_@text_desc
_@text_count
_@text_timeLimit
```

推荐：

- 背景用 `bg` / `panel` / `mask`
- 按钮统一 `btnXXX`
- 开关统一 `chkXXX` 或 `toggleXXX`
- 文本统一 `title` / `desc` / `count` / `name` / `timeLimit`

## 5. 图层和分组怎么放

### 5.1 普通图片

一个纯图片图层直接命名：

```text
_@image_bg
```

或：

```text
_@sprite_iconReward
```

导出结果：

- 生成一个图片节点
- 导出一张对应 PNG

### 5.2 按钮

按钮图层直接命名：

```text
_@button_btnConfirm
```

导出结果：

- 生成 `ButtonObjectData`
- 当前会把该图层导出的 PNG 作为正常、按下、禁用三态资源

注意：

- v1 不区分按钮三态图
- 如果 PSD 里有三态需求，先按单张图处理，后续在 Cocos Studio 内再微调

### 5.3 文本

文本图层命名：

```text
_@text_title
```

导出结果：

- 生成 `TextObjectData`
- 文本内容会保留
- 字体文件固定写为 `ui/fonts/f0.ttf`
- 字号会从 PSD 文本样式读取
- 字体颜色会从 PSD 文本样式读取
- 多行文本会保留换行
- 文本框宽高会写入 CSD 的 `Size`
- `IsCustomSize` 会写为 `True`

注意：

- 请尽量使用 Photoshop 的真实文本图层，不要先栅格化
- 如果文字已经栅格化，导出器只能把它当图片处理，不能保留文本内容

### 5.4 ScrollView

滚动容器建议用组命名：

```text
_@scrollview_list
```

容器内部需要导出的子节点，继续按规则命名。

例如：

```text
_@scrollview_list
  |_@image_itemBg
  |_@text_name
  |_@button_btnGet
```

导出结果：

- 生成一个 `ScrollView`
- 子节点按组内层级导出
- 子节点坐标按组内相对位置计算

## 6. 可以不命名的内容

以下内容如果不需要导出，可以不写 `_@`：

- 参考线图层
- 标注图层
- 切图辅助图层
- 临时注释组
- 被废弃方案

它们会被自动忽略。

## 7. UI 出图注意事项

### 7.1 文本

- 尽量用真实文本图层
- 尽量确认字号、颜色、行数已经定稿
- 多行文本请直接在 PSD 文本框里换行
- 文本框大小请按最终显示区域来拉

### 7.2 图片

- 一个需要导出的图片，尽量单独一个图层
- 不要把多个独立元素合并到同一个导出节点里，除非就是想导成一张图

### 7.3 分组

- 仅用于组织结构的普通组，可以不命名
- 真正要成为容器节点的组，再命名为 `_@scrollview_xxx` 等

### 7.4 隐藏图层

- 只要名称以 `_@` 开头，隐藏图层也会参与导出
- 如果某个隐藏节点只是设计参考、不需要导出，请不要使用 `_@` 命名

## 8. 当前已实现的文本规则

当前文本节点会自动处理：

- 文本内容
- 字体文件：`ui/fonts/f0.ttf`
- 字体大小
- 字体颜色
- 多行换行
- 文本框宽高
- `IsCustomSize=True`

## 9. 当前不建议 UI 依赖的能力

以下能力当前不要按“导出器会自动处理”来理解：

- 按钮三态分别出图
- 富文本
- 描边、阴影完全还原 Photoshop 效果
- 特殊混合模式
- 动画
- 复杂蒙版逻辑
- 九宫格边距自动识别

这些如果后面需要，可以再补规则。

## 10. 一份完整示例

```text
活动弹窗.psd
  bg参考
  标注
  _@image_bg
  _@button_btnClose
  _@text_title
  _@text_timeLimit
  _@image_costIcon
  _@text_costCount
  _@button_btnConfirm
```

这份 PSD 导出后，非 `_@` 图层会被忽略，只保留这些节点：

- `bg`
- `btnClose`
- `title`
- `timeLimit`
- `costIcon`
- `costCount`
- `btnConfirm`

## 11. 命名自检清单

UI 交付前，建议自检一遍：

- 需要导出的图层/组是否都包含 `_@`
- `type` 是否写对
- `name` 是否重复
- 文本是否仍然是文本图层
- 需要导出的图层是否可见
- ScrollView 内部子节点是否已经正确分组

## 12. 常见错误

错误：

```text
button_btnConfirm
```

问题：

- 没有 `_@`
- 会被忽略

错误：

```text
_@label_title
```

问题：

- `label` 当前不支持

错误：

```text
_@button_
```

问题：

- 没有节点名

错误：

```text
_@text_title_副本
```

问题：

- 虽然技术上能导，但名字容易混乱
- 不建议带“副本”“拷贝”“最终版”这类临时标识

## 13. 推荐交付方式

UI 交 PSD 时，建议一并说明：

- 这份 PSD 对应的界面名
- 是否允许导出器直接覆盖旧的 `.csd`
- 哪些文字是占位，哪些是最终文案
- 哪些按钮后续还需要在 Studio 里补三态或九宫格

---

如果后面要继续扩规则，建议优先加这几类：

- 按钮三态命名规则
- 九宫格图片命名规则
- 容器节点如 `panel`
- 文本对齐方式命名规则
