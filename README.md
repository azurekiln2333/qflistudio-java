# QFLIJVMX
English | [简体中文](docs/README.zh-CN.md) | [繁體中文](docs/README.zh-TW.md)

QFLIJVMX is an offline Java editor for learners and people who build local Java projects.

## Features

- Edit Java files with a file tree and syntax highlighting.
- Create Java projects and run programs with multiple source files.
- Add local Java archive (JAR) libraries and read program input from `input.txt`.
- Find compiler errors in unsaved code and jump to each location.
- Debug saved code with breakpoints, stepping, stack frames, and local variables when the runtime supports debugging.
- Run `javac` and `java` commands in the built-in terminal.
- Convert text and numbers, create Java classes from JSON, and inspect class files and JAR files.
- Read bundled Java lessons and examples offline.

## Platforms

Use the editor on Android, HarmonyOS, Windows, Linux, and macOS.
Run Java on Android and HarmonyOS with the bundled Java runtime.
Android builds support arm64-v8a and x86_64.
Run Java on Windows, Linux, and macOS with an installed Java Development Kit (JDK) 17 or later.
The [Releases page](https://github.com/azurekiln2333/qflistudio-java/releases) currently provides source and dependency archives.
It has no application installers.

## Getting started

1. Open QFLIJVMX.
2. Create a project from the Java template.
3. Open `src/Main.java` and write your program.
4. Save your changes.
5. Select Run to see errors or program output in the terminal.

## Privacy

Editing, lessons, and tools work offline, and Android requests no internet permission.
HarmonyOS requests internet access and clipboard access for pasting, while Java programs use networking on HarmonyOS and desktops.

## Not supported

- Running Java programs on iOS or the web.
- Downloading project dependencies automatically.

## Related projects

- [QFLIStudio](https://github.com/azurekiln2333/qflistudio-next): the multi-language application.
- [QFLIStudio C++](https://github.com/azurekiln2333/qflistudio-cpp) and [QFLIStudio Dart](https://github.com/azurekiln2333/qflistudio-dart): other language applications.
- [QFLIStudio Core](https://github.com/azurekiln2333/qflistudio-core): shared application components.

## License

QFLIJVMX uses the [GNU General Public License v3.0](LICENSE).
Third-party components retain their licenses.
The [Android process compatibility library](native/openjdk/android/spawn/LICENSE) uses the BSD license.

Developer documentation: [docs/development.md](docs/development.md)
