# 什亭之匣 0.5.0

适配本机 DeepSeek Harness 0.4.0-rc.1。完全退出托盘中的 DSH，双击「安装.cmd」，再重新打开 DSH。插件设置位于「插件 → 我的 → 已安装 → 什亭之匣 → 设置」。设置自动保存。双击「卸载.cmd」会从 DSH 移除主题。重启 DSH 后生效。

## 插件概况

新会话与常规工作区可分别选择动态教室、静态教室或 DSH 原生背景。白天与夜晚各有 3 种配色和 6 组场景，并在选择项中显示对应预览。设置还可隐藏左侧栏、时钟和日期，调整水面效果与每次打开 DSH 的载入动画。

壁纸、Spine 角色动画和启动图标取自网络安装的 Shittim Logon 主题。本项目不再内置或复制第三方光标文件。需要光标时，请从 [Maki 的 BlueArchive-Cursors 项目](https://github.com/makipom/BlueArchive-Cursors/tree/b6ec4a1) 查看原始说明，并下载 [固定版本压缩包](https://github.com/makipom/BlueArchive-Cursors/archive/b6ec4a1.zip)，按原项目许可单独安装。Spine 运行库许可见 `dist/SPINE-LICENSE.txt`。

## 预览截图

`preview/` 目录保存本插件的界面预览。`day.png` 展示白天动态教室，`night.png` 展示夜晚场景，`mint.png` 展示薄荷配色，`settings.png` 展示设置页，`loading.png` 展示载入动画。截图只用于说明本插件的视觉效果，不包含第三方光标文件。

![白天动态教室预览](preview/day.png)

![夜间场景预览](preview/night.png)

![薄荷配色预览](preview/mint.png)

![主题设置页预览](preview/settings.png)

![载入动画预览](preview/loading.png)

## 下载与安装

本插件从当前仓库源码构建。下载源码后运行 `npm ci` 和 `node build.mjs`，再运行 `安装.cmd` 安装到本机 DSH。第三方光标请使用上方 BlueArchive-Cursors 的项目页和固定版本下载地址，不要将光标文件复制回本项目。

## 使用

每次 DSH 窗口初始化主题时，播放约 3 秒的载入动画。窗口从隐藏恢复时也会播放。点击动画或按 Esc 可跳过。设置页内可预览白天和夜晚版本，并选择较快的淡入淡出。

昼夜自动模式在本机时间 06:00 切换白天，18:00 起进入黄昏，21:00 切换夜晚。动态背景播放所选角色动画和水面效果，并显示阿罗娜与普拉纳。点击角色可触发动作、前景放大和日语语音。设置可关闭语音或角色提示字幕。当前素材没有逐句字幕文本，字幕开关显示对应角色名称。静态背景显示同一场景的预览图，节省动画开销。原生背景保留 DSH 的背景画面。日期与时间可以分开控制。

隐藏左侧栏后，按 Alt + Shift + B 可恢复显示。其他快捷键如下。

| 快捷键 | 操作 |
| --- | --- |
| Alt + Shift + B | 显示或隐藏左侧栏 |
| Alt + Shift + D | 手动切换昼夜 |
| Alt + Shift + S | 重播载入动画 |

系统偏好减少动态效果时，默认关闭动态教室、水面和载入动画。

## 本机构建与验证

在项目根目录执行 `npm ci` 和 `node build.mjs`。静态场景图位于 `assets/stills`。骨骼、图集和开场图标由本机 Shittim Logon 壁纸目录打包。默认目录是 `D:/AnimeLogon/Library/wallpapers/babef41b6293319d`。可通过 `SHITTIM_WALLPAPER` 指定其他同结构目录，使用 `SHITTIM_ASSETS` 指定静态图片目录。构建会压缩纹理并嵌入客户端。运行时不需要网络。

安装 Python Playwright 后运行 `python -X utf8 test-theme.py`，使用本机 Chrome 验证昼夜切换、各场景、显隐、背景模式、载入动画与停用清理。

## 许可

本项目自有代码与文档采用 [MITNC-1.0](LICENSE) 授权。该许可包含对特定实体及用途的限制，属于源代码可见许可，不是 OSI 认可的开源许可证。第三方素材和依赖按其各自许可或权利声明处理，不因本许可改变。



