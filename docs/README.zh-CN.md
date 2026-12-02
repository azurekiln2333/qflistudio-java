# QFLIJVMX
[English](../README.md) | 简体中文 | [繁體中文](README.zh-TW.md)

QFLIJVMX 是一款离线 Java 编辑器，适合学习 Java 和运行本地项目。

## 功能

- 使用文件树和语法高亮编辑 Java 文件。
- 创建 Java 项目并运行多个源文件。
- 添加本地 Java 归档（JAR）库，并从 `input.txt` 读取程序输入。
- 检查未保存代码的编译错误，并跳转到错误位置。
- 运行环境支持时，可调试已保存的代码。调试支持断点、单步、调用栈和局部变量。
- 在内置终端运行 `javac` 和 `java` 命令。
- 转换文本和数字，从 JSON 生成 Java 类，并查看 class 文件和 JAR 文件。
- 离线阅读内置的 Java 教程和示例。

## 支持平台

应用支持 Android、HarmonyOS、Windows、Linux 和 macOS。
Android 和 HarmonyOS 使用内置 Java 运行环境。
Android 版本支持 arm64-v8a 和 x86_64 架构。
Windows、Linux 和 macOS 使用 Java 开发工具包（JDK）。
请安装 JDK 17 或更高版本。
当前 [Releases 页面](https://github.com/azurekiln2333/qflistudio-java/releases) 提供源码和依赖压缩包。
该页面没有应用安装包。

## 快速上手

1. 打开 QFLIJVMX。
2. 使用 Java 模板创建项目。
3. 打开 `src/Main.java` 并编写程序。
4. 保存文件。
5. 选择「运行」，在终端查看错误或程序输出。

## 隐私

编辑项目、阅读课程和使用工具时，应用可离线运行。
HarmonyOS 申请联网权限，并申请剪贴板权限用于粘贴。
Java 程序可在 HarmonyOS 和桌面平台联网。
Android 不申请联网权限。

## 不支持

- 在 iOS 或 Web 上运行 Java 程序。
- 自动下载项目依赖。

## 相关项目

- [QFLIStudio](https://github.com/azurekiln2333/qflistudio-next)：多语言应用。
- [QFLIStudio C++](https://github.com/azurekiln2333/qflistudio-cpp) 和 [QFLIStudio Dart](https://github.com/azurekiln2333/qflistudio-dart)：其他语言应用。
- [QFLIStudio Core](https://github.com/azurekiln2333/qflistudio-core)：共享应用组件。

## 许可证

QFLIJVMX 使用 [GNU 通用公共许可证 v3.0](../LICENSE)。
第三方组件保留各自的许可证。
Android 启动器使用 BSD 许可证，见[许可证文件](../native/openjdk/android/spawn/LICENSE)。

开发文档：[development.md](development.md)
