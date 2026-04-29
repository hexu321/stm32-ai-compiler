---
name: stm32-windsurf-compiler
description: STM32 项目 Windsurf 集成编译工具。支持 CMake 配置、自动编译、错误修复、烧录调试一体化流程。
---

# STM32 Windsurf 集成编译工具

在 Windsurf IDE 中完成 STM32 项目的 CMake 配置、编译、烧录、调试全流程自动化。

## 功能概览

| 功能 | 说明 | 触发方式 |
|------|------|---------|
| 项目分析 | 自动识别 STM32 项目结构 | 打开文件夹时自动 |
| CMake 配置 | 生成/更新 CMakeLists.txt | `Ctrl+Shift+P` → "CMake: Configure" |
| 一键编译 | 构建项目并生成 HEX/BIN | `Ctrl+Shift+B` → "CMake: Build" |
| 自动修复 | 检测并修复 AC5→AC6 兼容性问题 | 编译失败后自动提示 |
| 程序烧录 | 通过 OpenOCD 烧录到 STM32 | `Ctrl+Shift+B` → "OpenOCD: Flash" |
| 调试启动 | 启动 GDB + OpenOCD 调试 | F5 或调试面板 |
| 串口监控 | 实时查看 STM32 串口输出 | 内置终端或任务 |

## 使用方法

### 1. 项目初始化

打开 STM32 项目文件夹后，Windsurf 自动检测项目类型：

```
项目/
├── USER/               # 用户代码（main.c）
├── CORE/               # CMSIS 核心文件
├── STM32F10x_FWLib/    # 标准外设库
├── HARDWARE/           # 硬件驱动
└── *.uvprojx          # Keil 项目文件（可选）
```

**自动检测标志**：
- 存在 `startup_stm32f10x_*.s` 启动文件
- 存在 `system_stm32f10x.c` 系统文件
- 存在 `main.c` 或其他用户源文件

### 2. CMake 配置

#### 方式一：自动生成（推荐）

```bash
# Windsurf 命令面板 (Ctrl+Shift+P)
> STM32: Generate CMake Configuration

# 选择芯片型号
[ ] STM32F103 (Cortex-M3)
[ ] STM32F407 (Cortex-M4)
[ ] STM32H7xx (Cortex-M7)
```

自动生成：
- `CMakeLists.txt` - 主配置文件
- `.vscode/tasks.json` - 编译任务
- `.vscode/launch.json` - 调试配置
- `.vscode/settings.json` - 编辑器设置

#### 方式二：手动配置

```bash
# 复制模板到项目目录
copy "E:\Flix Windows\.windsurf\skills\stm32-ai-compiler\stm32\templates\CMakeLists.txt" .
copy "E:\Flix Windows\.windsurf\skills\stm32-ai-compiler\stm32\templates\vscode\" .vscode\

# 修改 CMakeLists.txt 中的路径
set(TOOLCHAIN_PREFIX "你的ARM GCC路径")
set(MINGW_PATH "你的MinGW路径")
```

### 3. 编译项目

#### 一键编译（默认）

```bash
Ctrl+Shift+B
# 选择: "CMake: Build"
```

**输出示例**：
```
[ 50%] Building C object CMakeFiles/platform.dir/startup_stm32f10x_hd.s.obj
[ 50%] Built target platform
[100%] Linking C executable STM32_Project.elf
[100%] Built target STM32_Project.elf

Generating HEX and BIN files...
   text    data     bss     dec     hex filename
  10768     412    1660   12840    3228 STM32_Project.elf
```

#### 带修复的编译（自动模式）

```bash
# 如果编译失败，自动尝试修复
> STM32: Auto Fix and Rebuild

# 或运行 PowerShell 脚本
. "E:\Flix Windows\.windsurf\skills\stm32-ai-compiler\stm32\auto_compile_fix.ps1" -MaxRounds 5
```

**自动修复范围**：
- AC5 → AC6 语法转换 (`#pragma import` → `__asm`)
- `__FILE` 重定义删除
- Naked function 语法修复
- 中文路径处理（subst 映射）

### 4. 程序烧录

#### 通过 ST-Link 烧录

```bash
Ctrl+Shift+B
# 选择: "OpenOCD: Flash HEX"
```

**烧录输出**：
```
Open On-Chip Debugger 0.11.0
adapter speed: 1000 kHz
target halted due to debug-request
** Programming Started **
** Programming Finished **
** Verify Started **
** Verify OK **
** Resetting Target **
shutdown command invoked
```

#### 自定义烧录配置

编辑 `.vscode/tasks.json`：
```json
{
  "label": "OpenOCD: Flash (Custom)",
  "type": "shell",
  "command": "openocd",
  "args": [
    "-f", "interface/stlink.cfg",
    "-f", "target/stm32f1x.cfg",
    "-c", "program ${workspaceFolder}/build/STM32_Project.hex verify reset exit"
  ]
}
```

### 5. 启动调试

#### GDB + OpenOCD 调试

```bash
F5
# 或点击左侧调试面板 → "STM32 Debug (OpenOCD)"
```

**调试配置**（`.vscode/launch.json`）：
```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "STM32 Debug (OpenOCD)",
      "type": "cppdbg",
      "request": "launch",
      "program": "${workspaceFolder}/build/STM32_Project.elf",
      "cwd": "${workspaceFolder}",
      "MIMode": "gdb",
      "miDebuggerPath": "arm-none-eabi-gdb.exe",
      "serverType": "openocd",
      "serverPath": "openocd.exe",
      "serverArgs": [
        "-f", "interface/stlink.cfg",
        "-f", "target/stm32f1x.cfg"
      ],
      "preLaunchTask": "CMake: Build"
    }
  ]
}
```

### 6. 串口监控

#### 实时查看串口输出

```bash
# 方式一：内置终端
> STM32: Open Serial Monitor
波特率: [115200] [9600] [其他]
端口: [COM3] [COM4] [自动检测]

# 方式二：Python 脚本
python -c "
import serial
ser = serial.Serial('COM3', 115200)
while True:
    print(ser.readline().decode().strip())
"
```

---

## 编译任务列表

### 标准任务

| 任务名称 | 命令 | 快捷键 | 说明 |
|---------|------|--------|------|
| CMake: Configure | `cmake -G "MinGW Makefiles" -B build -S .` | - | 初始化构建系统 |
| CMake: Build | `cmake --build build --target all -j4` | `Ctrl+Shift+B` | 编译项目 |
| CMake: Clean | `cmake --build build --target clean` | - | 清理构建文件 |
| CMake: Rebuild | Clean + Build | - | 完全重新编译 |
| OpenOCD: Flash | `openocd -f ... -c "program ..."` | - | 烧录程序 |
| OpenOCD: Debug | `openocd -f interface/stlink.cfg ...` | `F5` | 启动调试服务器 |
| Build with Subst | 使用虚拟盘符编译 | - | 解决中文路径问题 |

### 自定义任务示例

`.vscode/tasks.json`：
```json
{
  "version": "2.0.0",
  "tasks": [
    {
      "label": "一键编译烧录",
      "type": "shell",
      "command": "powershell",
      "args": [
        "-Command",
        "cmake --build build; openocd -f interface/stlink.cfg -f target/stm32f1x.cfg -c 'program build/project.hex verify reset exit'"
      ],
      "group": "build",
      "problemMatcher": []
    }
  ]
}
```

---

## 芯片型号配置规则

### 启动文件选择

| 芯片型号 | Density | 启动文件 | CPU |
|---------|---------|---------|-----|
| STM32F103C8 | Low/Medium | `startup_stm32f10x_md.s` | Cortex-M3 |
| STM32F103VE | High | `startup_stm32f10x_hd.s` | Cortex-M3 |
| STM32F103ZE | High/XL | `startup_stm32f10x_hd.s` | Cortex-M3 |
| STM32F407VG | - | `startup_stm32f40xx.s` | Cortex-M4 |
| STM32F429ZI | - | `startup_stm32f429xx.s` | Cortex-M4 |

### MCU 编译参数

**STM32F103 (Cortex-M3)**：
```cmake
set(MCU_FLAGS
    -mcpu=cortex-m3
    -mthumb
    -msoft-float
)
add_compile_definitions(STM32F10X_HD)
```

**STM32F407 (Cortex-M4)**：
```cmake
set(MCU_FLAGS
    -mcpu=cortex-m4
    -mthumb
    -mfloat-abi=hard
    -mfpu=fpv4-sp-d16
)
add_compile_definitions(STM32F407xx)
```

---

## 常见错误与自动修复

### 编译错误类型

| 错误信息 | 原因 | 自动修复 | 修复脚本 |
|---------|------|---------|---------|
| `#pragma import not supported` | AC5 语法 | ✅ 替换为 `__asm` | `fix_ac5_pragma.py` |
| `redefinition of '__FILE'` | 重复定义 | ✅ 删除自定义结构 | `fix_file_redefine.py` |
| `naked function not supported` | AC6 语法 | ✅ 改为 `__attribute__((naked))` | `fix_naked_function.py` |
| `cannot open linker script` | 缺失 LD 文件 | ⚠️ 从模板复制 | `copy_linker_script.py` |
| `Invalid byte sequence` | 中文路径 | ✅ 使用 subst 映射 | `build_with_subst.ps1` |

### 手动修复命令

```bash
# 修复 AC5 → AC6 兼容性问题
python "E:\Flix Windows\.windsurf\skills\stm32-ai-compiler\stm32\scripts\fix_ac5_compatibility.py" .

# 修复中文路径
powershell "E:\Flix Windows\.windsurf\skills\stm32-ai-compiler\stm32\scripts\build_with_subst.ps1"

# 复制默认链接脚本
copy "E:\Flix Windows\.windsurf\skills\stm32-ai-compiler\stm32\templates\STM32F10x.ld" USER\
```

---

## 文件结构

```
stm32-windsurf-compiler/
├── SKILL.md                        # 本文件 - 使用指南
├── README.md                       # 项目说明
├── templates/
│   ├── CMakeLists.txt              # CMake 模板（STM32F103）
│   ├── CMakeLists_F407.txt         # CMake 模板（STM32F407）
│   └── vscode/
│       ├── tasks.json              # 编译/烧录任务
│       ├── launch.json             # 调试配置
│       └── settings.json           # 编辑器设置
├── scripts/
│   ├── auto_compile_fix.ps1        # 自动编译修复脚本
│   ├── build_with_subst.ps1        # 中文路径处理
│   ├── fix_ac5_compatibility.py    # AC5→AC6 修复
│   └── pid_auto_tune.py            # PID 自动调参（可选）
└── examples/
    ├── STM32F103_template/         # F103 示例项目
    └── STM32F407_template/         # F407 示例项目
```

---

## 依赖

### 必需工具

| 工具 | 版本 | 用途 | 下载地址 |
|-----|------|------|---------|
| ARM GCC | 10.3.1+ | 交叉编译器 | https://developer.arm.com/downloads/view/GNU-RM |
| MinGW | 8.1.0+ | Windows 下的 make | https://www.mingw-w64.org/ |
| CMake | 3.17+ | 构建系统生成器 | https://cmake.org/download/ |
| OpenOCD | 0.11.0+ | 调试/烧录 | http://openocd.org/ |

### 推荐路径

```powershell
# ARM GCC
C:/Program Files (x86)/GNU Arm Embedded Toolchain/10 2021.10

# MinGW
C:/mingw64

# OpenOCD
C:/tools/stm32-dev/bin
```

### Windsurf 扩展

推荐安装：
- **CMake Tools** - CMake 集成
- **C/C++** - IntelliSense 和调试
- **Serial Monitor** - 串口监控（可选）

---

### uC/OS-II RTOS 项目 (复杂案例)

**项目**: BLDC 电机控制 (STM32F103 + uC/OS-II + HAL)

**特殊处理**:
1. uC/OS-II 汇编文件转换 (Keil ARMasm → GCC GAS)
2. 排除重复定义文件 (`ucos_ii.c`, `os_dbg_r.c`)
3. 链接器脚本符号定义 (`_estack`, `_sidata`)

**关键修复**:
```bash
# 转换汇编语法
# Keil: IMPORT/EXPORT/PROC/ENDP
# GCC:  .extern/.global/.type/.end

# 排除冲突文件
list(FILTER UCOSII_SOURCES EXCLUDE REGEX "ucos_ii\\.c$")

# 链接器脚本
_estack = ORIGIN(RAM) + LENGTH(RAM);
_sidata = LOADADDR(.data);
```

**编译结果**:
```
text: 22694 | data: 29 | bss: 3808 | Total: 26531 bytes
Files: .hex (62.5KB), .bin (22.2KB), .elf (181.7KB)
```

**完整文档**: [GCC编译成功案例.md](../../../../../BaiduNetdiskDownload/2014-%E6%97%A0%E5%88%B7%E7%94%B5%E6%9C%BA%E9%A9%B1%E5%8A%A8-%E4%BB%BF%E7%9C%9F%E8%AE%BE%E8%AE%A1(32+1602+BLDC+L293D)/02%20-%20%E6%BA%90%E7%A8%8B%E5%BA%8F%E5%B7%A5%E7%A8%8B%E6%96%87%E4%BB%B6/%E5%B7%A5%E7%A8%8B%E6%96%87%E4%BB%B6-Keil5/GCC%E7%BC%96%E8%AF%91%E6%88%90%E5%8A%9F%E6%A1%88%E4%BE%8B.md)

---

## 注意事项

1. **中文路径问题**：Windows 下 MinGW 对中文路径支持不佳，使用 `build_with_subst.ps1` 脚本映射到虚拟盘符

2. **链接脚本**：CMake 需要 `.ld` 文件定义内存布局，如缺失可从 Keil 项目复制或从模板获取

3. **启动文件**：确保 `startup_stm32f10x_*.s` 与芯片 Density 匹配（hd/md/ld）

4. **调试器连接**：使用 OpenOCD 前确保 ST-Link/J-Link 驱动已安装，设备管理器中识别正常

5. **波特率设置**：串口监控默认 115200，如 STM32 使用其他波特率需同步修改

6. **自动修复限制**：复杂逻辑错误（如算法问题）无法自动修复，需人工介入

---

## 快速开始

### 5 分钟上手

```bash
# 1. 打开 STM32 项目
文件 → 打开文件夹 → 选择项目目录

# 2. 生成 CMake 配置
Ctrl+Shift+P → STM32: Generate CMake Configuration

# 3. 编译
Ctrl+Shift+B → CMake: Build

# 4. 烧录（连接 ST-Link）
Ctrl+Shift+B → OpenOCD: Flash HEX

# 5. 调试
F5 或点击调试按钮
```

---

**版本**：v1.0  
**适用芯片**：STM32F103/F407/H7 系列  
**更新日期**：2026-03-26
