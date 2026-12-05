# Backend Development Guidelines

> Best practices for backend development in this project.

## Execution policy

Read [Cloud-only Delivery](../guides/cloud-only-delivery.md) before following
any verification recipe below. All builds, tests, analysis, syntax/content
checks and artifact validation run on GitHub-hosted runners only. Local/device
commands in dated evidence are historical; they do not authorize local runs.

---

## Overview

This directory contains guidelines for backend development. Fill in each file with your project's specific conventions.

---

## Guidelines Index

| Guide | Description | Status |
|-------|-------------|--------|
| [Mobile JDK](./mobile-jdk.md) | Native toolchain, installation, process transport, and device gates | Implemented |
| [OHOS Toolchain Runtime](./ohos-toolchain-runtime.md) | Compile-only runtime, artifact ownership, publication rollback, and stop fences | Hosted 35-case suite and isolated ArkTS accepted; product/device gates open |
| [OHOS Toolchain ZIP](./ohos-toolchain-zip.md) | Producer-backed ZIP32 profile, bounded memory decoding and authenticated stage boundary | Hosted parser and isolated ArkTS accepted; native inflater/stage gates open |
| [Native GitHub Builds](./native-ci.md) | Pinned CI inputs, four-target builds, artifact restore and diagnostics | Implemented; cloud trial recorded in task |
| [Application Cloud Delivery](./app-package-ci.md) | Six platform package contracts, pinned core/SDK inputs, lock evidence and hosted checks | Source implemented; migration cloud acceptance pending |
| [Java Analysis and Debugging](./java-analysis-debug.md) | Unsaved-buffer compiler diagnostics, real local JDI sessions, tools UI and lifecycle | Implemented |
| [Java Editor Debugger](./java-editor-debugger.md) | Shared provider adaptation, source breakpoints, full snapshots and cleanup | Implemented; final integration gates tracked in active task |
| [Java Catalog Audit](./java-catalog-audit.md) | 280 topics, mirror inventory, bounded host/OHOS verification and emulator builds | Implemented |
| [Java EE Environment](./javaee-environment.md) | Offline Servlet/JSP and Boot profiles, dependency integrity, deployment and HTTP lifecycle | Source integration; runtime gates tracked in active task |
| [Directory Structure](./directory-structure.md) | Module organization and file layout | To fill |
| [Database Guidelines](./database-guidelines.md) | ORM patterns, queries, migrations | To fill |
| [Error Handling](./error-handling.md) | Error types, handling strategies | To fill |
| [Quality Guidelines](./quality-guidelines.md) | Code standards, forbidden patterns | To fill |
| [Logging Guidelines](./logging-guidelines.md) | Structured logging, log levels | To fill |

---

## How to Fill These Guidelines

For each guideline file:

1. Document your project's **actual conventions** (not ideals)
2. Include **code examples** from your codebase
3. List **forbidden patterns** and why
4. Add **common mistakes** your team has made

The goal is to help AI assistants and new team members understand how YOUR project works.

---

**Language**: All documentation should be written in **English**.
