# Frontend Development Guidelines

> Best practices for frontend development in this project.

## Execution policy

Read [Cloud-only Delivery](../guides/cloud-only-delivery.md) before following
any verification recipe below. All builds, tests, analysis, rendering harnesses
and content checks run on GitHub-hosted runners only. Local/device commands in
dated evidence are historical; missing device acceptance remains open.

---

## Overview

This directory contains guidelines for frontend development. Fill in each file with your project's specific conventions.

---

## Guidelines Index

| Guide | Description | Status |
|-------|-------------|--------|
| [Native Startup](./native-startup.md) | Native progress, initialization, first-frame handoff, and launch colors | Implemented |
| [Editor Terminal](./editor-terminal.md) | Continuous scrollback, Run gestures, entry validation, transcript status, the unified in-app sandbox terminal (roots, delegate, JDK dispatch, compound refusal), and OHOS soft-keyboard focus/Return handling | Implemented |
| [Tools Tab](./tools-tab.md) | Shared tab body, inline product tools, terminal card and legacy construction compatibility | Implemented |
| [Retained Editor](./retained-editor.md) | Live editor sessions, minimize/resume, Back delegation and focus isolation | Implemented |
| [Content Loading](./content-performance.md) | Shared catalog cache, background model parsing and lazy catalog rows | Implemented |
| [Project Scopes](./project-scopes.md) | All/history/favorite access independent of language filters | Implemented |
| [Project Transfer](./project-transfer.md) | Shared .qsz ZIP transfer, native document providers, Home search and main-page headers | Implemented |
| [Application Data Backup](./app-data-backup.md) | Full private-root .qfliz archive, staged restore and startup gate | Implemented |
| [Directory Structure](./directory-structure.md) | Module organization and file layout | To fill |
| [Component Guidelines](./component-guidelines.md) | Component patterns, props, composition | To fill |
| [Hook Guidelines](./hook-guidelines.md) | Custom hooks, data fetching patterns | To fill |
| [State Management](./state-management.md) | Local state, global state, server state | To fill |
| [Quality Guidelines](./quality-guidelines.md) | Code standards, forbidden patterns | To fill |
| [Type Safety](./type-safety.md) | Type patterns, validation | To fill |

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

