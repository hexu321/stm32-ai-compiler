# STM32 CMake 编译流程详解

> 从 Keil 到 CMake：理解现代嵌入式编译流程

---

## 一、编译的本质是什么？

### 1.1 编译 = 翻译 + 链接

把**人类能看懂**的 C 代码，翻译成**芯片能执行**的机器码：

```
main.c (C代码)
    ↓ 编译 (arm-none-eabi-gcc -c)
main.o (目标文件/机器码)
    ↓ 链接 (arm-none-eabi-ld)
project.elf (可执行文件)
    ↓ 转换 (arm-none-eabi-objcopy)
project.hex (烧录文件)
```

### 1.2 为什么需要"描述文件"？

一个 STM32 项目通常有 **50+ 个源文件**：
- 你的代码：main.c, pid.c, lcd.c... (5-10个)
- HAL 库：stm32f1xx_hal_gpio.c, stm32f1xx_hal_tim.c... (30+个)
- RTOS：os_core.c, os_task.c... (10+个)
- 启动文件：startup_stm32f103x6.s

**手动逐个编译？** 不现实！

需要一个文件告诉电脑：**有哪些文件、用什么选项、按什么顺序编译**。这就是 `CMakeLists.txt` 的作用。

---

## 二、Keil vs CMake：两种工作方式

### 2.1 Keil 的"黑箱"模式

```
你的操作: 点击"Build"按钮
         ↓
Keil 内部: .uvprojx (XML配置) 
         ↓
         调用 ARMCC (Keil的编译器)
         ↓
         输出 .hex
```

**问题**：
- Keil 的配置是封闭的，你看不到具体命令
- 换台电脑要重新装 Keil、找 license
- 不能自动化、不能版本控制

### 2.2 CMake 的"透明"模式

```
你的操作: 运行命令
         ↓
CMake:   读取 CMakeLists.txt
         ↓
         生成 Makefile (文本，可查看)
         ↓
Make:    读取 Makefile
         ↓
         调用 arm-none-eabi-gcc (开源编译器)
         ↓
         输出 .hex
```

**优势**：
- 所有步骤透明可见
- 开源工具链，免费
- 可版本控制、可自动化
- 跨平台 (Windows/Mac/Linux)

---

## 三、CMake 编译全流程详解

### 3.1 阶段一：项目分析（你告诉 CMake 有什么）

**文件**：`CMakeLists.txt`

**作用**：像写菜单一样，列出所有材料和做法

```cmake
# === 1. 基本信息 ===
cmake_minimum_required(VERSION 3.17)
project(BLDC_Motor_Control C ASM)

# === 2. 工具链设置 ===
set(TOOLCHAIN_PREFIX "C:/tools/stm32-dev")
set(CMAKE_C_COMPILER "${TOOLCHAIN_PREFIX}/bin/arm-none-eabi-gcc.exe")

# === 3. MCU 配置（告诉编译器芯片型号）===
set(MCU_FLAGS
    -mcpu=cortex-m3      # CPU 是 Cortex-M3
    -mthumb              # 使用 Thumb 指令集
    -msoft-float         # 没有硬件浮点单元
)

# === 4. 头文件路径（#include 时去哪里找）===
include_directories(
    ${CMAKE_SOURCE_DIR}/Inc                    # 你的头文件
    ${CMAKE_SOURCE_DIR}/Drivers/CMSIS/Include  # CMSIS 头文件
    ${CMAKE_SOURCE_DIR}/UCOSII/CONFIG          # RTOS 配置
)

# === 5. 源文件列表（编译哪些 .c 文件）===
file(GLOB USER_SOURCES "${CMAKE_SOURCE_DIR}/Src/*.c")
file(GLOB HAL_SOURCES "${CMAKE_SOURCE_DIR}/Drivers/STM32F1xx_HAL_Driver/Src/*.c")

# === 6. 创建可执行文件（把所有源文件打包）===
add_executable(${PROJECT_NAME}.elf
    ${USER_SOURCES}
    ${HAL_SOURCES}
    ${CMAKE_SOURCE_DIR}/MDK-ARM/startup_stm32f103x6_gcc.s
)

# === 7. 链接脚本（告诉芯片内存怎么放）===
set(LINKER_SCRIPT "${CMAKE_SOURCE_DIR}/MDK-ARM/STM32F103X6_FLASH.ld")
set_target_properties(${PROJECT_NAME}.elf PROPERTIES
    LINK_FLAGS "-T${LINKER_SCRIPT} ${MCU_FLAGS}"
)

# === 8. 后处理（生成 hex/bin）===
add_custom_command(TARGET ${PROJECT_NAME}.elf POST_BUILD
    COMMAND ${TOOLCHAIN_PREFIX}/bin/arm-none-eabi-objcopy
        -O ihex ${PROJECT_NAME}.elf ${PROJECT_NAME}.hex
)
```

### 3.2 阶段二：配置（Configure）

**命令**：
```bash
cmake -G "MinGW Makefiles" -B build -S .
```

**分解**：
| 参数 | 含义 |
|-----|------|
| `-G "MinGW Makefiles"` | 生成 MinGW 格式的 Makefile |
| `-B build` | 在 build/ 目录生成构建文件 |
| `-S .` | 源代码在当前目录 |

**实际发生了什么**：

1. CMake 读取 `CMakeLists.txt`
2. 检查工具链是否存在（gcc、ld、objcopy）
3. 分析所有源文件依赖关系
4. 生成 `build/Makefile`

**生成的 Makefile 片段示例**：
```makefile
# 编译 main.c 的规则
main.c.o: main.c main.h stm32f1xx_hal.h
	arm-none-eabi-gcc -mcpu=cortex-m3 -mthumb -c main.c -o main.c.o

# 链接规则
BLDC_Motor_Control.elf: main.c.o pid.c.o lcd.c.o ... startup.o
	arm-none-eabi-ld -T STM32F103X6_FLASH.ld ... -o BLDC_Motor_Control.elf
```

### 3.3 阶段三：构建（Build）

**命令**：
```bash
cmake --build build -j4
```

**分解**：
| 参数 | 含义 |
|-----|------|
| `--build build` | 使用 build/ 目录的 Makefile |
| `-j4` | 4 线程并行编译（快 4 倍） |

**实际发生了什么**：

```
Step 1: 检查哪些文件需要编译
        - 文件修改时间对比
        - 第一次：全部编译
        - 修改 main.c 后：只编译 main.c.o，其他直接链接

Step 2: 逐个调用 gcc 编译
        arm-none-eabi-gcc -c main.c -o main.c.o
        arm-none-eabi-gcc -c pid.c -o pid.c.o
        arm-none-eabi-gcc -c lcd.c -o lcd.c.o
        ... (50+ 个文件)

Step 3: 调用汇编器编译 .s 文件
        arm-none-eabi-as startup_stm32f103x6_gcc.s -o startup.o

Step 4: 调用链接器
        arm-none-eabi-ld 
            main.c.o pid.c.o lcd.c.o ... startup.o 
            -T STM32F103X6_FLASH.ld 
            -o BLDC_Motor_Control.elf

Step 5: 生成 hex 文件
        arm-none-eabi-objcopy -O ihex BLDC_Motor_Control.elf BLDC_Motor_Control.hex
```

---

## 四、核心文件关系图

```
┌─────────────────────────────────────────────────────────────────┐
│                        源代码层                                  │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐         │
│  │ main.c   │  │ pid.c    │  │ lcd.c    │  │ os_core.c│  ...   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘         │
└─────────────────────────────────────────────────────────────────┘
                               ↓
                    ┌──────────────────┐
                    │ CMakeLists.txt   │  ← 你写的配置
                    │ (项目描述文件)    │
                    └──────────────────┘
                               ↓
                    ┌──────────────────┐
                    │   cmake 配置     │
                    │   (生成阶段)     │
                    └──────────────────┘
                               ↓
┌─────────────────────────────────────────────────────────────────┐
│                      构建系统层                                  │
│                    ┌──────────┐                                  │
│                    │ Makefile │  ← 自动生成的规则               │
│                    └──────────┘                                  │
└─────────────────────────────────────────────────────────────────┘
                               ↓
                    ┌──────────────────┐
                    │  make 构建       │
                    │  (编译阶段)      │
                    └──────────────────┘
                               ↓
┌─────────────────────────────────────────────────────────────────┐
│                      目标文件层                                  │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐         │
│  │main.c.o  │  │pid.c.o   │  │lcd.c.o   │  │startup.o │  ...   │
│  │(机器码)   │  │(机器码)   │  │(机器码)   │  │(机器码)   │        │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘         │
└─────────────────────────────────────────────────────────────────┘
                               ↓
                    ┌──────────────────┐
                    │   链接器 ld      │
                    └──────────────────┘
                               ↓
┌─────────────────────────────────────────────────────────────────┐
│                      输出文件层                                  │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐                      │
│  │ .elf     │  │ .hex     │  │ .bin     │                      │
│  │(调试用)   │  │(烧录用)   │  │(烧录用)   │                      │
│  └──────────┘  └──────────┘  └──────────┘                      │
└─────────────────────────────────────────────────────────────────┘
```

---

## 五、实际命令执行流程

### 5.1 完整执行日志解读

```bash
$ cmake -G "MinGW Makefiles" -B build -S .

-- The C compiler identification is GNU 14.2.1    ← 检测到 GCC 14.2
-- The ASM compiler identification is GNU         ← 检测到汇编器
-- Detecting C compiler ABI info - done
-- Configuring done                                ← 配置完成
-- Generating done                                 ← 生成 Makefile 完成

$ cmake --build build -j4

Scanning dependencies of target BLDC_Motor_Control.elf
[  1%] Building C object CMakeFiles/.../main.c.obj          ← 编译 main.c
[  2%] Building C object CMakeFiles/.../stm32f1xx_hal.c.obj ← 编译 HAL
...
[ 98%] Building ASM object CMakeFiles/.../os_cpu_a_gcc.s.obj ← 汇编文件
[100%] Linking C executable BLDC_Motor_Control.elf          ← 链接
[100%] Built target BLDC_Motor_Control.elf                  ← 完成

Generating HEX and BIN files...
   text    data     bss     dec     hex filename
  22694      29    3808   26531    67a3 BLDC_Motor_Control.elf  ← 内存占用
```

### 5.2 内存占用解读

```
   text    data     bss     dec     hex filename
  22694      29    3808   26531    67a3 BLDC_Motor_Control.elf
```

| 段 | 大小 | 存储位置 | 内容 |
|----|------|---------|------|
| text | 22694 | Flash (ROM) | 程序代码 + 常量 |
| data | 29 | Flash + RAM | 初始化的全局变量 |
| bss | 3808 | RAM | 未初始化的全局变量 |
| **Total Flash** | **22723** | 32KB 芯片用了 70% | |
| **Total RAM** | **3837** | 10KB 芯片用了 38% | |

---

## 六、从 Keil 迁移的常见问题

### 6.1 启动文件不兼容

**Keil 版本** (`startup_stm32f103x6.s`):
```asm
    AREA    RESET, DATA, READONLY
    EXPORT  __Vectors
__Vectors
    DCD     __initial_sp          ; Top of Stack
    DCD     Reset_Handler         ; Reset Handler
```

**GCC 版本** (`startup_stm32f103x6_gcc.s`):
```asm
    .section    .isr_vector,"a",%progbits
    .type       __Vectors, %object
__Vectors:
    .word       __initial_sp      /* Top of Stack */
    .word       Reset_Handler     /* Reset Handler */
```

**解决**：从 CMSIS 模板复制 GCC 版本，或手动转换语法。

### 6.2 汇编语法差异

| Keil (ARMasm) | GCC (GAS) | 说明 |
|--------------|-----------|------|
| `IMPORT` | `.extern` | 声明外部符号 |
| `EXPORT` | `.global` | 导出符号 |
| `PROC` | `.type name, %function` | 函数开始 |
| `ENDP` | (无) | 函数结束 |
| `EQU` | `.equ` | 常量定义 |
| `AREA` | `.section` | 段定义 |

### 6.3 链接脚本差异

**Keil** 使用 `.sct` (Scatter 文件):
```sct
LR_IROM1 0x08000000 0x00008000  {    ; 32KB Flash
  ER_IROM1 0x08000000 0x00008000  {
    *.o (RESET, +First)
    *(InRoot$$Sections)
    .ANY (+RO)
  }
}
```

**GCC** 使用 `.ld` (Linker Script):
```ld
MEMORY
{
    FLASH (rx) : ORIGIN = 0x8000000, LENGTH = 32K
    RAM (xrw)  : ORIGIN = 0x20000000, LENGTH = 10K
}

_estack = ORIGIN(RAM) + LENGTH(RAM);

SECTIONS
{
    .isr_vector : { KEEP(*(.isr_vector)) } > FLASH
    .text : { *(.text*) } > FLASH
    .data : { *(.data*) } > RAM AT > FLASH
}
```

---

## 七、可视化编译流程

```
┌──────────────────────────────────────────────────────────────────┐
│  第 1 步: 准备                                                     │
│  ├── 检查工具链 (gcc, make, cmake)                                │
│  └── 读取 CMakeLists.txt                                          │
└──────────────────────────────────────────────────────────────────┘
                               ↓
┌──────────────────────────────────────────────────────────────────┐
│  第 2 步: 配置 (Configure)                                        │
│  ├── 解析 CMakeLists.txt                                          │
│  ├── 检测所有源文件                                               │
│  ├── 检查头文件路径                                               │
│  └── 生成 build/Makefile                                          │
└──────────────────────────────────────────────────────────────────┘
                               ↓
┌──────────────────────────────────────────────────────────────────┐
│  第 3 步: 编译 (Compile)                                          │
│  ├── 对每个 .c 文件:                                               │
│  │   arm-none-eabi-gcc -c file.c -o file.c.o                     │
│  │   (预处理 → 编译 → 汇编 → 目标文件)                             │
│  ├── 对每个 .s 文件:                                               │
│  │   arm-none-eabi-as file.s -o file.o                           │
│  └── 生成 50+ 个 .o 文件                                           │
└──────────────────────────────────────────────────────────────────┘
                               ↓
┌──────────────────────────────────────────────────────────────────┐
│  第 4 步: 链接 (Link)                                             │
│  ├── 读取链接脚本 (.ld)                                           │
│  ├── 合并所有 .o 文件                                              │
│  ├── 分配内存地址 (Flash/RAM)                                      │
│  ├── 解析符号引用                                                  │
│  └── 生成 .elf 文件                                               │
│       arm-none-eabi-ld *.o -T script.ld -o project.elf           │
└──────────────────────────────────────────────────────────────────┘
                               ↓
┌──────────────────────────────────────────────────────────────────┐
│  第 5 步: 转换 (Convert)                                          │
│  ├── .elf → .hex (Intel HEX 格式)                                 │
│  │   arm-none-eabi-objcopy -O ihex project.elf project.hex       │
│  └── .elf → .bin (纯二进制)                                       │
│       arm-none-eabi-objcopy -O binary project.elf project.bin   │
└──────────────────────────────────────────────────────────────────┘
                               ↓
┌──────────────────────────────────────────────────────────────────┐
│  第 6 步: 完成                                                     │
│  ├── 输出文件大小统计                                              │
│  └── 验证文件完整性                                                │
└──────────────────────────────────────────────────────────────────┘
```

---

## 八、快速参考

### 8.1 常用命令

```bash
# 完整编译
rm -rf build && cmake -G "MinGW Makefiles" -B build -S . && cmake --build build -j4

# 增量编译（只改动的文件）
cmake --build build -j4

# 清理
rm -rf build

# 查看详细编译过程
make -C build VERBOSE=1
```

### 8.2 文件对应关系

| Keil | CMake/GCC | 作用 |
|------|-----------|------|
| `.uvprojx` | `CMakeLists.txt` | 项目配置 |
| `startup_*.s` | `startup_*_gcc.s` | 启动文件 |
| `.sct` | `.ld` | 链接脚本 |
| `Objects/` | `build/` | 编译中间文件 |
| `Listings/` | (无) | 无必要 |
| `project.hex` | `project.hex` | 烧录文件 |

### 8.3 调试对应

| Keil | CMake/GCC |
|------|-----------|
| Debug 按钮 | `F5` (OpenOCD + GDB) |
| 断点 | 同名 |
| 查看变量 | 同名 |
| 内存查看 | `x/32x 0x20000000` |
| 寄存器 | `info registers` |

---

## 九、总结

CMake 编译 STM32 的核心流程：

1. **你写** `CMakeLists.txt` → 描述项目结构
2. **CMake 生成** `Makefile` → 编译规则
3. **Make 调用** `gcc/as/ld` → 实际编译
4. **输出** `.hex/.bin` → 烧录到芯片

**本质**：用文本配置替代 Keil 的图形界面，用开源工具替代商业软件，实现可版本控制、可自动化的编译流程。

---

**文档版本**: v1.0  
**适用**: STM32F1/F4/H7 系列  
**工具链**: ARM GCC + CMake + MinGW + OpenOCD  
**更新日期**: 2026-03-26
