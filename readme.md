# 碧蓝档案·什亭之匣 0.5.0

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

![启动画面](src/preview/loading.png)

</details>

## 安装与卸载

适用于 Windows 版 DSH `0.4.0-rc.1`。

<details>
<summary>从 GitHub 安装</summary>

GitHub 安装会自动构建插件。先确认 Shittim Logon 素材位于默认的 `D:\AnimeLogon\Library\wallpapers\babef41b6293319d`，然后在 PowerShell 中运行：

```powershell
$workspace = Join-Path $HOME '.dsh\profiles\desktop\pnpm-workspace.yaml'
if (-not (Select-String -LiteralPath $workspace -Pattern 'dsh-shittim-local@git\+https://github.com/2980325744/dsh-BlueArchive-Shittim-Chest.git' -Quiet)) {
    Add-Content -LiteralPath $workspace "`nallowBuilds:`n  dsh-shittim-local@git+https://github.com/2980325744/dsh-BlueArchive-Shittim-Chest.git: true"
}
& 'D:\deepseek\resources\runtime\cli\bin\dsh.cmd' plugin --profile desktop add "github:2980325744/dsh-BlueArchive-Shittim-Chest"
```

`allowBuilds` 只需在首次从 GitHub 安装时添加一次。文件中已有这个区块时，不要重复添加。

以后拉取最新提交时使用：

```powershell
& 'D:\deepseek\resources\runtime\cli\bin\dsh.cmd' plugin --profile desktop update dsh-shittim-local
```

如果素材在其他目录，先设置包含 `assets` 文件夹的壁纸目录，再执行安装命令：

```powershell
$env:SHITTIM_WALLPAPER = 'D:\你的壁纸目录'
```

已经通过 `安装.cmd` 安装过本地版本时，先退出 DSH 并移除旧版本：

```powershell
& 'D:\deepseek\resources\runtime\cli\bin\dsh.cmd' plugin --profile desktop remove dsh-shittim-local
```

</details>

1. 从系统托盘完全退出 DSH，双击 `安装.cmd`，再打开 DSH。
2. 进入 **插件 → 我的 → 已安装 → 碧蓝档案·什亭之匣 → 设置**。更改会自动保存。

卸载时退出 DSH，双击 `卸载.cmd`，再打开 DSH。

## 使用

- 新会话和工作区可以分别选择动态教室、静态教室或 DSH 原生背景。白天有 8 个场景，夜晚有 7 个。选用随机场景时，预览、静态图和动画使用同一场景。
- 在动态教室中点击角色，她会从原位化作光点，在输入框旁登场。教室镜头保持不动，语音结束后角色仍会留在前景。
- 双人场景中，点击留在教室里的另一位角色即可换人。按 `Esc` 返回当前教室待机，切换场景或昼夜也会退出前景。
- 在设置中可更换配色和场景，开关角色语音、水面效果、时钟和日期。
- 点击启动画面或按 `Esc` 跳过动画。
- 主题启用时可在 DSH 页面应用 BlueArchive-Cursors 光标，不会更改 Windows 系统光标。设置中可启用或停用，选择普通版或 Millennium 千年版，并调整为 24、32、40 或 48 px。光标由原作者 Maki 创作，来源为[固定版本 b6ec4a1](https://github.com/makipom/BlueArchive-Cursors/tree/b6ec4a1)，按其 [MIT 许可](src/assets/cursors/LICENSE)随主题打包。

## 后续计划

- 后续准备补充更多语音，并增加更多场景互动。

| 快捷键 | 操作 |
| --- | --- |
| `Alt + Shift + B` | 显示或隐藏侧栏 |
| `Alt + Shift + D` | 切换昼夜 |
| `Alt + Shift + S` | 重播开场动画 |

[代码与文档许可 MITNC-1.0](LICENSE) · 素材来源于韩国 NEXON 旗下游戏《碧蓝档案》，版权归 NEXON 及相关权利人所有，如有侵权请[联系删除](https://github.com/2980325744/dsh-BlueArchive-Shittim-Chest/issues)。
