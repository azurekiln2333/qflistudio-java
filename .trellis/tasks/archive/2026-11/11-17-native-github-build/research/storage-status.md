# 本地磁盘与 GitHub 状态

检查日期：2026-11-17。
本次检查未修改产品代码。
本次检查未删除文件。

## 磁盘统计

统计依据为文件长度总和。
该数值不等于文件系统分配空间。
仓库目录的文件长度约为 88 GiB。

| 路径 | GiB | 说明 |
| --- | ---: | --- |
| `build/` | 85.302 | 包含 WSL 磁盘和构建文件 |
| `build/wsl/qfli-java-build/ext4.vhdx` | 78.992 | 已注册 WSL 发行版的虚拟磁盘 |
| `build/app/` | 2.615 | Android 中间产物和安装包 |
| `build/ohos/` | 1.035 | OHOS 中间产物和安装包 |
| `.dart_tool/` | 0.934 | Dart 与 Flutter 构建缓存 |
| `build/staged-images/` | 0.881 | 多份解包后的 JDK 镜像 |
| `ohos/entry/build/` | 0.836 | OHOS 模块构建文件 |
| `ohos/build/` | 0.162 | OHOS 项目构建文件 |
| `native/build/` | 0.283 | 四套可打包的 native 运行时 |
| `native/openjdk/` | 0.000068 | 构建脚本、补丁和说明 |

各行存在包含关系。
不要把表格各行相加。
WSL 磁盘文件长度为 84,817,215,488 字节。
`wsl --list --verbose` 显示该发行版已停止。

主要占用来自编译环境和构建文件。
源码与构建脚本占用很小。
云端构建可替代本地 OpenJDK 编译环境。
本地应用打包仍需保留下载的运行时。

不要直接删除整个 `build/`。
该目录保存已注册的 WSL 虚拟磁盘。
本报告未审计磁盘内的全部文件。
云端构建成功后，再评估备份与注销。

## 已有运行时

| 平台 | ABI | 库数量 | 库大小 MiB | 数据 ZIP MiB |
| --- | --- | ---: | ---: | ---: |
| Android | arm64-v8a | 44 | 31.33 | 48.50 |
| Android | x86_64 | 45 | 30.72 | 48.50 |
| OHOS | arm64-v8a | 40 | 18.58 | 47.11 |
| OHOS | x86_64 | 40 | 18.19 | 47.11 |

库位于 `native/build/PLATFORM/jniLibs/ABI/`。
数据位于 `native/build/PLATFORM/assets/`。
每个 ABI 还有一份 JSON 布局清单。
`stage.ps1` 会检查 ELF 架构。
Android 暂存还会检查 16 KiB 对齐。
OHOS 暂存会复制库和数据到应用目录。

## 仓库分叉

GitHub 仓库为 `azurekiln2333/qflistudio-java`。
远程名为 `github`。

| 引用 | 提交 |
| --- | --- |
| 本地 `main` | `9632d0fc365c3fc99fff0dcc5dbb34341fa5e5c2` |
| `github/main` | `5cc53be254fa925d5675766e534f530e77be7a85` |
| 实时远程 `main` | `5cc53be254fa925d5675766e534f530e77be7a85` |
| 共同祖先 | `e45b4f095201185ce5289c6038d9e8cb8eb15270` |

原始历史计数为本地多出 33、缺少 27。
排除等价补丁后，本地独有 6 个提交。
GitHub 没有独有的非等价补丁。
另外 27 对提交的补丁等价。
这些提交的哈希不同。
这说明历史分叉大于实际代码分叉。

本地独有提交如下。

| 提交 | 内容 |
| --- | --- |
| `fc7cddd` | OHOS 互操作 |
| `2ddfb69` | Java EE 离线依赖包 |
| `24f951c` | 工作室调试器 |
| `d636c78` | 诊断路径与错误处理 |
| `255e8b9` | JDK 探测管道修复 |
| `9632d0f` | 运行时验收和调试规范 |

两端 `native/openjdk/` 内容一致。
两端均无 `.github` 工作流。
可从远程主分支单独交付 native 工作流。
该方案无需整理应用代码的历史分叉。

检查命令如下。

```text
git ls-remote github refs/heads/main
git rev-parse main github/main
git merge-base main github/main
git rev-list --left-right --count main...github/main
git rev-list --left-right --cherry-pick --count main...github/main
git log --left-right --cherry-mark --oneline main...github/main
git diff --exit-code github/main main -- native/openjdk
git diff --exit-code github/main main -- .github
```

## 现有未提交改动

开始检查时，工作区有 10 处改动。
新任务目录不计入这 10 处。
这些改动不属于本次 native 构建任务。

```text
 M ohos/entry/src/main/ets/entryability/JavaBridge.ets
 M ohos/entry/src/main/ets/interop/InteropAbility.ets
 M ohos/entry/src/main/ets/interop/InteropReceiver.ets
 M ohos/entry/src/main/module.json5
 M ohos/entry/src/main/resources/base/profile/main_pages.json
?? ohos/entry/src/main/ets/interop/InteropBackgroundAbility.ets
?? ohos/entry/src/main/ets/interop/InteropBackgroundRunner.ets
?? ohos/entry/src/main/ets/pages/InteropIdle.ets
?? output/
?? tool/
```

## 安全试跑方案

优先使用独立 worktree。
以已核实的 `github/main` 为基线。
创建 `ci/native-github-build` 分支。
只复制本任务拥有的文件。
只暂存明确列出的路径。
只推送该试验分支。
让分支的 `push` 事件触发构建。
检查构建记录与产物后，再交付合并结果。

原工作区保留现有改动。
无需 stash、reset、rebase 或强推。
无需将六个应用提交加入 native 试跑。
不要使用 `git add .`。
不要把镜像加入 Git。

如果采用本地 HEAD 创建试验分支，
分支还会包含上述六个应用提交。
该方式也能保留工作区改动。
但它扩大了此次远程试跑的提交范围。
因此本报告推荐远程基线方案。

## GitHub 访问验证

凭据只保留在 Python 子进程内存中。
检查未输出凭据。
检查未保存凭据文件。
API 只读取 `/user` 与仓库信息。

| 项目 | 结果 |
| --- | --- |
| 登录名 | `azurekiln2333` |
| 仓库 | `azurekiln2333/qflistudio-java` |
| 私有仓库 | 否 |
| pull | true |
| push | true |
| maintain | true |
| admin | true |
| triage | true |

上述权限证明账号拥有仓库写权限。
此次检查未执行推送。
此次检查未验证凭据的 workflow 写入范围。
实际工作流推送仍需执行后确认。
