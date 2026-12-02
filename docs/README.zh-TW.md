# QFLIJVMX
[English](../README.md) | [简体中文](README.zh-CN.md) | 繁體中文

QFLIJVMX 是一款離線 Java 編輯器，適合學習 Java 和執行本機專案。

## 功能

- 使用檔案樹和語法醒目提示編輯 Java 檔案。
- 建立 Java 專案並執行多個原始碼檔案。
- 加入本機 Java 封存（JAR）函式庫，並從 `input.txt` 讀取程式輸入。
- 檢查未儲存程式碼的編譯錯誤，並跳到錯誤位置。
- 執行環境支援時，可偵錯已儲存的程式碼。偵錯支援中斷點、逐步執行、呼叫堆疊和區域變數。
- 在內建終端機執行 `javac` 和 `java` 指令。
- 轉換文字和數字、從 JSON 產生 Java 類別，並檢視 class 檔案和 JAR 檔案。
- 離線閱讀內建的 Java 課程和範例。

## 支援平台

應用程式支援 Android、HarmonyOS、Windows、Linux 和 macOS。
Android 和 HarmonyOS 使用內建 Java 執行環境。
Android 版本支援 arm64-v8a 和 x86_64 架構。
Windows、Linux 和 macOS 使用 Java 開發工具組（JDK）。
請安裝 JDK 17 或更新版本。
目前 [Releases 頁面](https://github.com/azurekiln2333/qflistudio-java/releases) 提供原始碼和相依套件壓縮檔。
該頁面沒有應用程式安裝檔。

## 快速上手

1. 開啟 QFLIJVMX。
2. 使用 Java 範本建立專案。
3. 開啟 `src/Main.java` 並撰寫程式。
4. 儲存檔案。
5. 選擇「執行」，在終端機查看錯誤或程式輸出。

## 隱私

編輯專案、閱讀課程和使用工具時，應用程式可離線執行。
HarmonyOS 要求網際網路權限，並要求剪貼簿權限以貼上文字。
Java 程式可在 HarmonyOS 和桌面平台連網。
Android 不要求網際網路權限。

## 不支援

- 在 iOS 或 Web 上執行 Java 程式。
- 自動下載專案相依套件。

## 相關專案

- [QFLIStudio](https://github.com/azurekiln2333/qflistudio-next)：多語言應用程式。
- [QFLIStudio C++](https://github.com/azurekiln2333/qflistudio-cpp) 和 [QFLIStudio Dart](https://github.com/azurekiln2333/qflistudio-dart)：其他語言應用程式。
- [QFLIStudio Core](https://github.com/azurekiln2333/qflistudio-core)：共用應用程式元件。

## 授權

QFLIJVMX 採用 [GNU 通用公眾授權第 3 版](../LICENSE)。
第三方元件保留各自的授權條款。
Android 啟動器採用 BSD 授權，見[授權文件](../native/openjdk/android/spawn/LICENSE)。

開發文件：[development.md](development.md)
