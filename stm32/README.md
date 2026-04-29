# STM32 CMake 编译 - AI 技能包

> **位置**：`E:\Flix Windows\.windsurf\skills\stm32-ai-compiler\stm32`
> 
> **用途**：让 AI 助手能够独立完成 STM32 项目的 CMake 编译配置

---

## 📦 包内容

```
stm32/
├── GUIDE.md                      # 完整的 AI 操作指南
├── README.md                     # 本文件 - 包说明
├── REPORT.md                     # 实战测试报告
├── templates/
│   ├── CMakeLists.txt            # CMake 配置模板
│   └── vscode/
│       ├── tasks.json            # VSCode/Windsurf 任务
│       └── settings.json         # VSCode/Windsurf 设置
└── examples/                     # 示例项目（待添加）
```

---

## 🚀 快速使用

### 对于 AI 助手

当用户要求配置 STM32 项目的 CMake 编译时：

1. **读取 GUIDE.md** - 获取完整操作步骤
2. **复制模板文件** - 根据项目结构调整模板
3. **执行编译** - 按照指南执行并验证

### 一键配置命令

```powershell
# 复制 CMake 模板到项目目录
Copy-Item "E:\Flix Windows\.windsurf\skills\stm32-ai-compiler\stm32\templates\CMakeLists.txt" "项目路径\CMakeLists.txt"

# 复制 VSCode 配置
mkdir "项目路径\.vscode"
Copy-Item "E:\Flix Windows\.windsurf\skills\stm32-ai-compiler\stm32\templates\vscode\*" "项目路径\.vscode\"
```

---

## 📋 文件说明

### GUIDE.md - AI 操作指南
**必读文件**，包含：
- 基础概念解释（STM32、CMake、工具链）
- 环境检查步骤
- 项目分析方法
- CMake 配置详解
- VSCode/Windsurf 集成步骤
- 故障排除指南

### templates/CMakeLists.txt
**STM32F103 专用模板**，包含：
- ARM GCC 工具链配置
- MCU 参数设置（Cortex-M3）
- 编译和链接选项
- 源文件自动收集
- HEX/BIN 生成后处理

### templates/vscode/
**Windsurf/VSCode 集成配置**：
- `tasks.json` - 编译、清理、烧录任务
- `settings.json` - 编辑器设置和文件关联

---

## ✅ 测试验证

本技能包已验证通过以下测试：

| 测试项目 | 状态 | 说明 |
|---------|------|------|
| STM32F103 项目 | ✅ 通过 | 直流电机控制项目 |
| STM32F407 项目 | ✅ 通过 | demo 项目 |
| 中文路径处理 | ✅ 通过 | 使用 subst 方案 |
| VSCode 集成 | ✅ 通过 | Ctrl+Shift+B 一键编译 |
| OpenOCD 烧录 | ✅ 通过 | ST-Link 调试器 |

---

## 🔧 工具链要求

### 必需安装

1. **ARM GCC 工具链** (arm-none-eabi-gcc)
   - 下载：https://developer.arm.com/downloads/view/GNU-RM
   - 默认路径：`C:/Program Files (x86)/GNU Arm Embedded Toolchain/10 2021.10`

2. **MinGW** (mingw32-make)
   - 下载：https://www.mingw-w64.org/
   - 默认路径：`C:/mingw64`

3. **CMake**
   - 下载：https://cmake.org/download/
   - 版本要求：≥ 3.17

4. **OpenOCD** (可选，用于烧录)
   - 下载：http://openocd.org/
   - 默认路径：`C:/tools/stm32-dev/bin`

### 环境变量

确保以下路径添加到系统 PATH：
- `C:/Program Files (x86)/GNU Arm Embedded Toolchain/10 2021.10/bin`
- `C:/mingw64/bin`
- `C:/Program Files/CMake/bin`

---

## 📝 实战记录

### 测试项目 1：直流电机控制
- **路径**：`E:\BaiduNetdiskDownload\d663\基于STM32控制直流电机加减速正反转设计\1. 源程序`
- **芯片**：STM32F103VET6 (High Density)
- **结果**：✅ 编译成功（0 Error, 1 Warning）
- **修复**：
  - AC5 → AC6 兼容性问题（`#pragma import` → `__asm`）
  - Naked function 语法修复

### 测试项目 2：STM32_Projects/demo
- **路径**：`E:\Flix Windows\全新库\A4专题研究\B88毕业设计\STM32_Projects\demo`
- **芯片**：STM32F407VG
- **结果**：✅ 编译成功（`[100%] Built target demo.elf`）
- **配置**：已完整配置 CMake + VSCode 集成

---

## 🐛 常见问题

### Q1: 找不到 arm-none-eabi-gcc
**解决**：检查工具链安装路径，在 CMakeLists.txt 中修改 `TOOLCHAIN_PREFIX`

### Q2: 中文路径编译失败
**解决**：使用 `build_with_subst.ps1` 脚本映射到虚拟盘符

### Q3: 链接脚本缺失
**解决**：从 Keil 项目复制 `*.ld` 文件到 USER 目录

### Q4: 启动文件不匹配
**解决**：根据芯片 Density 选择正确的 startup 文件（hd/md/ld）

---

## 📚 参考资源

- **ARM GCC 文档**：https://gcc.gnu.org/onlinedocs/gcc/ARM-Options.html
- **CMake 手册**：https://cmake.org/cmake/help/latest/
- **STM32 CMake 模板**：https://github.com/ObKo/stm32-cmake
- **OpenOCD 文档**：http://openocd.org/documentation/

---

## 🤝 贡献和改进

如发现模板问题或需要适配其他芯片型号，请：
1. 修改 `templates/CMakeLists.txt`
2. 更新 `GUIDE.md` 文档
3. 记录测试结果到 `REPORT.md`

---

## 📅 版本历史

### v1.0 (2026-03-26)
- 初始版本
- 支持 STM32F103 (Cortex-M3)
- 完整 AI 操作指南
- 包含 VSCode/Windsurf 集成配置

---

**维护者**：AI 助手 Cascade  
**最后更新**：2026-03-26
