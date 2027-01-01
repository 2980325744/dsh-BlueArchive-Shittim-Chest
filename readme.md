# 碧蓝档案·什亭之匣 0.6.3

Blue Archive · Shittim Chest 为 DeepSeek Harness（DSH）带来随昼夜变化的教室背景。点击阿罗娜（Arona）或普拉纳（Plana），她会来到输入框旁，播放登场动作和日语语音。

| 白天 | 夜晚 |
| --- | --- |
| ![白天的教室](src/preview/day.png) | ![夜晚的教室](src/preview/night.png) |

## 角色互动

| 默认前景角色 | 点击后侧边角色 |
| --- | --- |
| ![默认前景角色](src/preview/interaction-foreground.png) | ![点击后位于输入框右侧的角色](src/preview/interaction-side.png) |

<details>
<summary>查看更多预览</summary>

![薄荷配色](src/preview/mint.png)

| 设置面板·浅色 | 设置面板·深色 |
| --- | --- |
| ![浅色设置面板，包含光标开关、样式和尺寸](src/preview/settings-day.png) | ![深色设置面板，包含光标开关、样式和尺寸](src/preview/settings.png) |

![阿罗娜和普拉纳的表情搜索与动态预览](src/preview/expressions.png)

![启动画面](src/preview/loading.png)

</details>

## 安装与卸载

适用于 Windows 版 DSH `0.4.0-rc.1`。

npm 包名现为 [dsh-bluearchive-shittim-chest](https://www.npmjs.com/package/dsh-bluearchive-shittim-chest)。如果安装过旧包 `dsh-shittim-local`，请先在 DSH 的 **插件 → 我的 → 已安装** 中卸载旧版，再安装新版，以免两个副本同时加载。

### 从「发现」安装和更新

1. 在 **插件** 中启用 **自定义插件索引**，进入 **发现**，添加以下索引地址。

   ```text
   https://raw.githubusercontent.com/2980325744/dsh-BlueArchive-Shittim-Chest/main/index.json
   ```

2. 搜索「什亭之匣」并安装。以后有新版本时，在 **发现** 中点击 **更新**。

已用下面的 GitHub 简写地址安装的用户，首次改用索引时需要先卸载旧版。

<details>
<summary>直接从 GitHub 安装</summary>

在 DSH 的 **插件 → 添加插件** 中输入 `github:2980325744/dsh-BlueArchive-Shittim-Chest`，点击安装即可。仓库已包含可直接加载的插件文件，安装时不需要 Node.js、壁纸路径或额外的构建权限。安装完成后重启 DSH，让新 bundle 生效。

通过上面的 GitHub 地址直接安装时，DSH 不会显示版本升级按钮。更新时请卸载后重新添加同一地址。

将 DSH CLI 加入 PATH 后，也可以使用命令行安装：

```powershell
dsh.cmd plugin --profile desktop add "github:2980325744/dsh-BlueArchive-Shittim-Chest"
```

</details>

通过 DSH 安装后，可在 **插件 → 我的 → 已安装 → 碧蓝档案·什亭之匣** 中打开设置，或点击 **… → 卸载**。

<details>
<summary>使用本地安装脚本</summary>

本地构建后，从系统托盘完全退出 DSH，双击 `安装.cmd`，再打开 DSH。卸载时同样先退出 DSH，双击 `卸载.cmd`，再打开 DSH。

构建素材全部包含在项目的 `src/assets/` 中，无需配置外部壁纸目录。安装脚本从 PATH 或 Windows 安装信息中查找 DSH，也可通过 `-DshPath` 指定 DSH CLI。

</details>

## 使用

- 新会话和工作区可以分别选择动态教室、静态教室或 DSH 原生背景。白天有 8 个场景，夜晚有 7 个。选用随机场景时，预览、静态图和动画使用同一场景。
- 「工作区值日生」可选阿罗娜（默认）、普拉纳、每日随机或关闭。「每日随机」按本地日期抽取，当天重启仍是同一位。右下角的值日生会轻轻转头看向鼠标。新会话中点击角色进入前景后，角色也会看向鼠标。设置中的「角色视线跟随鼠标」可以同时关闭这两种跟随。点击她可听应答，按住头部左右拖动可以摸头。
- 长按工作区值日生或前景角色的身体约 350 毫秒，光标变为拖动样式后即可移动角色。两处位置分别保存，设置中可以重置。值日生大小可在 50% 至 200% 之间调整。
- 「角色表情」可选自然互动、固定表情或关闭。预览可浏览阿罗娜 33 套、普拉纳 22 套表情，分别固定角色偏好。自然互动涵盖轻点、摸头、停留和偶尔待机表情。快速来回移动鼠标会触发短暂眩晕表情，不会添加语音。开启系统「减少动态效果」后暂停自动表情。
- 新会话和工作区的水波纹可分别开关，工作区默认关闭。原生背景不显示水波纹。系统开启「减少动态效果」时暂停视线跟随、摸头和水波纹。
- 在动态教室中点击角色，她会从原位化作光点，在输入框旁登场。教室镜头保持不动，语音结束后角色仍会留在前景。
- 角色站定后，轻点她可以听到应答。按住头部左右拖动可以摸头，松开后恢复待机。
- 主题包含 84 段日语语音及对应的中文字幕。前景角色和值日生说话时，嘴唇会随声音上下开合。在「语音与字幕」中可开关口型同步、开启中文字幕、开关场景语音或调整待机间隔。待机间隔默认 30 秒，选择「关闭」可保留入场语音。
- 双人场景中，点击留在教室里的另一位角色即可换人。按 `Esc` 返回当前教室待机，切换场景或昼夜也会退出前景。
- 在设置中可更换配色和场景，开关角色语音、水面效果、时钟和日期。
- 点击启动画面或按 `Esc` 跳过动画。
- 主题启用时可在 DSH 页面应用 BlueArchive-Cursors 光标，不会更改 Windows 系统光标。设置中可启用或停用，选择普通版或 Millennium 千年版，并调整为 24、32、40 或 48 px。光标由原作者 Maki 创作，来源为[固定版本 b6ec4a1](https://github.com/makipom/BlueArchive-Cursors/tree/b6ec4a1)，按其 [MIT 许可](src/assets/cursors/LICENSE)随主题打包。

## 快捷键

| 快捷键 | 操作 |
| --- | --- |
| `Alt + Shift + B` | 显示或隐藏侧栏 |
| `Alt + Shift + D` | 切换昼夜 |
| `Alt + Shift + S` | 重播开场动画 |

[代码与文档许可 MITNC-1.0](LICENSE) · 素材来源于韩国 NEXON 旗下游戏《碧蓝档案》，版权归 NEXON 及相关权利人所有，如有侵权请[联系删除](https://github.com/2980325744/dsh-BlueArchive-Shittim-Chest/issues)。
