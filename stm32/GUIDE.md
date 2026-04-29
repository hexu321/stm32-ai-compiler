# STM32 CMake 编译 - AI 完全操作指南

> **目标读者**：完全不了解 STM32 开发的 AI 助手  
> **目标**：让 AI 能够独立完成 STM32 项目的 CMake 编译配置

## 目录
1. [基础概念](#基础概念)
2. [环境检查](#环境检查)
3. [项目分析](#项目分析)
4. [CMake 配置步骤](#cmake-配置步骤)
5. [VSCode/Windsurf 集成](#vscodewindsurf-集成)
6. [编译执行](#编译执行)
7. [故障排除](#故障排除)

---

## 基础概念

### 什么是 STM32？
STM32 是意法半导体（STMicroelectronics）生产的 ARM Cortex-M 系列微控制器。常见型号：
- **STM32F103**（Cortex-M3，中等性能）
- **STM32F407**（Cortex-M4，带 FPU）
- **STM32H7**（Cortex-M7，高性能）

### 什么是 CMake？
CMake 是跨平台的构建系统生成器。对于 STM32：
- 不直接编译代码
- 生成 Makefile，然后由 `make` 调用 ARM GCC 编译器

### 必需工具链
| 工具 | 用途 | 典型路径 |
|-----|------|---------|
| `arm-none-eabi-gcc` | ARM GCC 编译器 | `C:/Program Files (x86)/GNU Arm Embedded Toolchain/10 2021.10/bin` |
| `mingw32-make` | Windows 下的 make | `C:/mingw64/bin` |
| `cmake` | 构建系统生成器 | 系统 PATH |
| `openocd` | 调试/烧录工具 | `C:/tools/stm32-dev/bin` |

---

## 环境检查

### 步骤 1：验证工具链存在
```powershell
# AI 执行前必须检查这些命令
Test-Path "C:/Program Files (x86)/GNU Arm Embedded Toolchain/10 2021.10/bin/arm-none-eabi-gcc.exe"
Test-Path "C:/mingw64/bin/mingw32-make.exe"
Test-Path "C:/Program Files/CMake/bin/cmake.exe"
```

**如果不存在**：
- 询问用户工具链安装位置
- 或使用默认路径尝试

---

## 项目分析

### 步骤 2：识别项目类型

进入项目目录，检查文件结构：

```powershell
# 典型 STM32 项目结构
project/
├── USER/               # 用户代码（main.c 等）
├── CORE/               # CMSIS 核心文件
├── STM32F10x_FWLib/    # 标准外设库
├── SYSTEM/             # 系统文件（delay, usart 等）
├── HARDWARE/           # 硬件驱动
└── *.uvprojx          # Keil 项目文件（如果存在）
```

### 关键信息收集
| 信息 | 获取方式 | 用途 |
|-----|---------|------|
| 芯片型号 | 查看 `system_stm32f10x.c` 或询问用户 | 设置 `-mcpu` 参数 |
| 启动文件 | 查找 `startup_stm32f10x_*.s` | 链接器需要 |
| 链接脚本 | 查找 `*.ld` 文件 | 内存布局 |
| 包含路径 | 查看 Keil 项目或源代码 | 头文件搜索路径 |

---

## CMake 配置步骤

### 步骤 3：创建根目录 CMakeLists.txt

**文件位置**：`项目根目录/CMakeLists.txt`

**完整模板**（STM32F103）：
```cmake
# 设置最低版本
cmake_minimum_required(VERSION 3.17)

# 工具链路径（根据实际安装位置调整）
set(TOOLCHAIN_PREFIX "C:/Program Files (x86)/GNU Arm Embedded Toolchain/10 2021.10")
set(MINGW_PATH "C:/mingw64")

# 设置编译工具
set(CMAKE_C_COMPILER "${TOOLCHAIN_PREFIX}/bin/arm-none-eabi-gcc.exe")
set(CMAKE_CXX_COMPILER "${TOOLCHAIN_PREFIX}/bin/arm-none-eabi-g++.exe")
set(CMAKE_ASM_COMPILER "${TOOLCHAIN_PREFIX}/bin/arm-none-eabi-gcc.exe")
set(CMAKE_AR "${TOOLCHAIN_PREFIX}/bin/arm-none-eabi-ar.exe")
set(CMAKE_OBJCOPY "${TOOLCHAIN_PREFIX}/bin/arm-none-eabi-objcopy.exe")
set(CMAKE_SIZE "${TOOLCHAIN_PREFIX}/bin/arm-none-eabi-size.exe")
set(CMAKE_MAKE_PROGRAM "${MINGW_PATH}/bin/mingw32-make.exe")

# 设置系统
set(CMAKE_SYSTEM_NAME Generic)
set(CMAKE_SYSTEM_PROCESSOR arm)
set(CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY)

# 定义项目
project(STM32_Project C ASM)

# MCU 配置（STM32F103 High Density）
set(MCU_FLAGS
    -mcpu=cortex-m3
    -mthumb
    -msoft-float
)
string(JOIN " " MCU_FLAGS_STR ${MCU_FLAGS})

# 编译选项
set(CMAKE_C_FLAGS "${MCU_FLAGS_STR} -Wall -fdata-sections -ffunction-sections")
set(CMAKE_ASM_FLAGS "${MCU_FLAGS_STR} -Wall -x assembler-with-cpp")

# 链接选项
set(CMAKE_EXE_LINKER_FLAGS "${MCU_FLAGS_STR} -specs=nano.specs -specs=nosys.specs -Wl,--gc-sections")

# 宏定义
add_compile_definitions(
    STM32F10X_HD          # High Density
    USE_STDPERIPH_DRIVER  # 使用标准外设库
)

# 包含目录（根据实际项目结构调整）
include_directories(
    ${CMAKE_SOURCE_DIR}/USER
    ${CMAKE_SOURCE_DIR}/CORE
    ${CMAKE_SOURCE_DIR}/STM32F10x_FWLib/inc
    ${CMAKE_SOURCE_DIR}/SYSTEM/sys
    ${CMAKE_SOURCE_DIR}/SYSTEM/delay
    ${CMAKE_SOURCE_DIR}/HARDWARE/LED
    ${CMAKE_SOURCE_DIR}/HARDWARE/KEY
)

# 收集源文件
file(GLOB_RECURSE USER_SOURCES "${CMAKE_SOURCE_DIR}/USER/*.c")
file(GLOB_RECURSE HAL_SOURCES "${CMAKE_SOURCE_DIR}/STM32F10x_FWLib/src/*.c")
file(GLOB_RECURSE SYSTEM_SOURCES "${CMAKE_SOURCE_DIR}/SYSTEM/**/*.c")
file(GLOB_RECURSE HARDWARE_SOURCES "${CMAKE_SOURCE_DIR}/HARDWARE/**/*.c")

# 启动文件（必须与芯片型号匹配）
set(STARTUP_FILE "${CMAKE_SOURCE_DIR}/CORE/startup_stm32f10x_hd.s")

# 创建可执行文件
add_executable(${PROJECT_NAME}.elf
    ${USER_SOURCES}
    ${HAL_SOURCES}
    ${SYSTEM_SOURCES}
    ${HARDWARE_SOURCES}
    ${STARTUP_FILE}
)

# 链接脚本（必须存在）
set(LINKER_SCRIPT "${CMAKE_SOURCE_DIR}/USER/STM32F10x.ld")
target_link_options(${PROJECT_NAME}.elf PRIVATE
    -T${LINKER_SCRIPT}
    -Wl,-Map=${PROJECT_NAME}.map,--cref
)

# 后处理：生成 HEX 和 BIN
add_custom_command(TARGET ${PROJECT_NAME}.elf POST_BUILD
    COMMAND ${CMAKE_OBJCOPY} -O ihex $<TARGET_FILE:${PROJECT_NAME}.elf> ${PROJECT_NAME}.hex
    COMMAND ${CMAKE_OBJCOPY} -O binary $<TARGET_FILE:${PROJECT_NAME}.elf> ${PROJECT_NAME}.bin
    COMMAND ${CMAKE_SIZE} $<TARGET_FILE:${PROJECT_NAME}.elf>
    COMMENT "生成 HEX 和 BIN 文件..."
)
```

### 步骤 4：处理中文路径问题（Windows）

如果项目路径包含中文，MinGW 可能报错。创建 `build.ps1`：

```powershell
# build.ps1 - 解决中文路径问题
$ProjectPath = $PSScriptRoot

# 映射到虚拟盘符 S:
subst S: "$ProjectPath"

# 在 S: 盘执行编译
try {
    Set-Location S:
    
    # 清理旧构建
    if (Test-Path "build") {
        Remove-Item -Recurse -Force "build"
    }
    
    # 配置和构建
    cmake -G "MinGW Makefiles" -B build -S .
    cmake --build build --target STM32_Project.elf -j4
    
    Write-Host "编译完成！"
    Write-Host "输出文件：build/STM32_Project.hex"
} finally {
    # 清理映射
    Set-Location $ProjectPath
    subst S: /D
}
```

---

## VSCode/Windsurf 集成

### 步骤 5：创建 .vscode/tasks.json

**文件位置**：`项目根目录/.vscode/tasks.json`

```json
{
  "version": "2.0.0",
  "tasks": [
    {
      "label": "CMake: Configure",
      "type": "shell",
      "command": "cmake",
      "args": [
        "-G", "MinGW Makefiles",
        "-B", "build",
        "-S", "."
      ],
      "problemMatcher": [],
      "detail": "配置 CMake 构建系统"
    },
    {
      "label": "CMake: Build",
      "type": "shell",
      "command": "cmake",
      "args": [
        "--build", "build",
        "--target", "STM32_Project.elf",
        "-j4"
      ],
      "group": {
        "kind": "build",
        "isDefault": true
      },
      "problemMatcher": [],
      "detail": "编译 STM32 项目",
      "dependsOn": ["CMake: Configure"]
    },
    {
      "label": "CMake: Clean",
      "type": "shell",
      "command": "cmake",
      "args": [
        "--build", "build",
        "--target", "clean"
      ],
      "problemMatcher": [],
      "detail": "清理构建文件"
    },
    {
      "label": "OpenOCD: Flash",
      "type": "shell",
      "command": "openocd",
      "args": [
        "-f", "interface/stlink.cfg",
        "-f", "target/stm32f1x.cfg",
        "-c", "program build/STM32_Project.hex verify reset exit"
      ],
      "problemMatcher": [],
      "detail": "烧录到 STM32",
      "dependsOn": ["CMake: Build"]
    }
  ]
}
```

### 步骤 6：创建 .vscode/settings.json

```json
{
  "terminal.integrated.defaultProfile.windows": "PowerShell",
  "cmake.configureOnOpen": false,
  "cmake.generator": "MinGW Makefiles",
  "files.associations": {
    "*.h": "c",
    "*.c": "c",
    "*.s": "armasm",
    "*.S": "armasm"
  }
}
```

---

## 编译执行

### 步骤 7：执行编译（AI 操作命令）

**方法 1：命令行**
```powershell
# 进入项目目录
cd "E:\项目路径"

# 执行构建脚本（如果有中文路径）
.\build.ps1

# 或直接 CMake
cmake -G "MinGW Makefiles" -B build -S .
cmake --build build --target STM32_Project.elf -j4
```

**方法 2：Windsurf/VSCode**
```
1. 打开项目文件夹
2. 按 Ctrl+Shift+B
3. 选择 "CMake: Build"
4. 查看终端输出
```

### 成功标志
```
[100%] Built target STM32_Project.elf
Generating HEX and BIN files...
   text    data     bss     dec     hex filename
  10768     412    1660   12840    3228 STM32_Project.elf
```

---

## 故障排除

### 问题 1：找不到编译器
```
CMake Error: CMAKE_C_COMPILER not set
```
**解决**：检查工具链路径，确认 `arm-none-eabi-gcc.exe` 存在

### 问题 2：make 命令失败
```
mingw32-make: not found
```
**解决**：安装 MinGW 并添加到 PATH，或在 CMakeLists.txt 中设置 `CMAKE_MAKE_PROGRAM`

### 问题 3：中文路径报错
```
Invalid byte sequence
```
**解决**：使用 `build.ps1` 脚本，通过 `subst` 映射到虚拟盘符

### 问题 4：链接脚本缺失
```
cannot open linker script file
```
**解决**：从 Keil 项目复制 `*.ld` 文件，或创建链接脚本

### 问题 5：启动文件不匹配
```
undefined reference to Reset_Handler
```
**解决**：确保 `startup_stm32f10x_*.s` 与芯片型号匹配（hd=High Density, md=Medium Density）

---

## AI 执行检查清单

在报告完成前，AI 必须验证：
- [ ] 工具链路径正确设置
- [ ] CMakeLists.txt 已创建并包含所有必要配置
- [ ] 源文件路径正确收集
- [ ] 启动文件和链接脚本已指定
- [ ] .vscode/tasks.json 已创建（如需要 Windsurf 集成）
- [ ] 编译成功（0 errors）
- [ ] 生成 HEX 文件

---

## 相关文件

本指南配套文件：
- `templates/CMakeLists.txt` - 完整 CMake 模板
- `templates/vscode/tasks.json` - VSCode 任务配置
- `templates/vscode/settings.json` - VSCode 设置
- `examples/` - 示例项目结构

---

**版本**：v1.0  
**更新日期**：2026-03-26  
**适用芯片**：STM32F103（可适配其他型号）
