# Repository Guidelines

## 项目结构

本项目是 DeepSeek Harness（DSH）的本地主题插件。运行时源码和打包资源位于 `src/`。`build.mjs` 按以下顺序拼接脚本，各文件应避免顶层变量重名。

- `src/scene.js` 管理教室场景和时钟。
- `src/water.js` 绘制水面动画。
- `src/theme.js` 负责挂载主题、保存偏好和处理快捷键。
- `src/boot.js` 负责 DSH 启动画面的主题化显示。

主题样式放在 `src/theme.css`，背景图和启动图放在 `src/assets/`，界面预览截图放在 `src/preview/`。插件图标和本地化概述文档也放在 `src/`。第三方光标需保留原作者署名、来源和许可文件。不要直接修改构建产物 `dist/`。

## 构建与本地开发

在项目根目录打开 PowerShell，按以下步骤操作。

1. 运行 `npm ci`，按锁文件安装 Node.js 依赖。
2. 如果 `build.mjs` 中的默认壁纸路径不可用，执行 `$env:SHITTIM_WALLPAPER = 'D:\壁纸目录'`，将路径替换为存放 Spine 素材的 `assets/` 目录的上一级目录。如需更换 `src/assets/` 中的 PNG 图片目录，单独设置 `SHITTIM_ASSETS`。
3. 运行 `node build.mjs`，将插件生成到 `dist/`。
4. 在 DSH 中试用时，先从系统托盘完全退出 DSH，运行 `.\安装.cmd`，再重新打开 DSH。安装脚本会单独构建插件到本地插件目录。按 Alt+Shift+M 打开主题设置。

## 编码风格与命名

JavaScript 每级缩进 1 个空格，使用小驼峰命名和单引号，行尾不加分号。Python 每级缩进 4 个空格。项目暂未配置格式化或静态检查工具。

主题元素的 ID 统一以 `sk-` 开头。

### 代码注释

尽量少写注释。仅当代码无法说明业务原因时，才补充业务需求、规则及其依据，或需要避免的业务后果。不要复述代码实现、调用顺序或操作步骤。

## 测试指南

本机需安装 Google Chrome。首次测试前运行 `python -m pip install playwright`。测试脚本直接加载 `dist/client.js`，因此每次修改源码后都要先重新构建。

```powershell
node build.mjs
python test-theme.py
```

测试通过时会输出 `PASS`。涉及界面变化时，检查系统临时目录中的 `sk-*.png` 截图。行为变更应在 `test-theme.py` 中补充断言。新增视觉元素时，检查系统开启“减少动态效果”后的表现，以及停用主题后元素是否清理干净。项目暂未设置测试覆盖率门槛。

## 提交与合并请求

用简短的动宾短语概括提交内容，例如“修复停用主题后时钟残留的问题”。

合并请求应说明改动内容和验证结果，附上相关议题链接。涉及视觉变化时，请同时提供白天和夜间模式的截图。
