# Repository Guidelines

## 项目结构

本项目是 DeepSeek Harness（DSH）的本地主题插件。`build.mjs` 负责生成 DSH 启动入口、客户端和插件包。

- `src/runtime/` 存放运行时代码。`boot.js` 供 DSH 启动和主题预览共用，`theme.js` 管理挂载、语言切换和偏好，`settings.js` 生成设置面板。场景、水面、表情、预览和语音各自独立。脚本按构建入口指定的顺序拼接，避免顶层变量重名。
- `src/styles/` 存放启动动画和主题样式。`src/data/` 存放场景参数与语音、表情编号的对应关系。
- `src/locale/zh.json` 和 `src/locale/en.json` 是中英文文案源文件。修改界面、场景、表情和字幕时，同步维护两种语言的键和占位符。加载过场统一使用 `src/data/loading.json` 中的英文原文，启动、预览和重播均保留 `Now Loading`。
- `src/assets/` 存放背景、角色、语音和光标素材，`src/preview/` 存放界面截图。图标和双语概述在 `src/`。保留第三方光标的原作者署名、来源和许可文件。
- `scripts/` 存放光标转换、媒体打包和语言资源校验脚本。`tests/` 按功能存放回归测试，根目录的 `test-theme.py` 是统一入口。

根目录的 `client.js`、`index.js`、`locale/`、图标和双语概述供 GitHub 直接安装。修改源文件后运行 `node build.mjs --sync-root` 重新生成并同步这些文件。不要直接修改构建产物或 `dist/`。

## 构建与本地开发

在项目根目录打开 PowerShell，按以下步骤操作。

1. 运行 `npm ci`，按锁文件安装 Node.js 依赖。
2. 构建素材全部位于项目的 `src/assets/`，其中 Spine 模型和纹理放在 `spine/`，角色语音包为 `voice.pak`。无需配置外部素材目录。
3. 运行 `node build.mjs`，将插件生成到 `dist/`。
4. 在 DSH 中试用时，先从系统托盘完全退出 DSH，运行 `.\安装.cmd`，再重新打开 DSH。安装脚本会单独构建插件到本地插件目录。在「插件 → 我的 → 已安装」中打开主题设置。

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

测试通过时会输出 `PASS`。涉及界面变化时，检查系统临时目录中的 `sk-*.png` 截图。行为变更应在 `tests/` 的对应模块中补充断言。新增视觉元素时，检查系统开启“减少动态效果”后的表现，以及停用主题后元素是否清理干净。项目暂未设置测试覆盖率门槛。

## 提交与合并请求

用简短的动宾短语概括提交内容，例如“修复停用主题后时钟残留的问题”。

合并请求应说明改动内容和验证结果，附上相关议题链接。涉及视觉变化时，请同时提供白天和夜间模式的截图。
