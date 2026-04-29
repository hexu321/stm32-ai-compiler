# STM32 CMake 模板 - STM32F103 High Density
# 芯片型号: STM32F103VET6 / STM32F103ZET6

cmake_minimum_required(VERSION 3.17)

# ==========================================
# 工具链配置（根据实际安装位置修改）
# ==========================================
set(TOOLCHAIN_PREFIX "C:/Program Files (x86)/GNU Arm Embedded Toolchain/10 2021.10"
    CACHE PATH "ARM GCC 工具链路径")
set(MINGW_PATH "C:/mingw64"
    CACHE PATH "MinGW 路径")

# 设置编译工具
set(CMAKE_C_COMPILER "${TOOLCHAIN_PREFIX}/bin/arm-none-eabi-gcc.exe")
set(CMAKE_CXX_COMPILER "${TOOLCHAIN_PREFIX}/bin/arm-none-eabi-g++.exe")
set(CMAKE_ASM_COMPILER "${TOOLCHAIN_PREFIX}/bin/arm-none-eabi-gcc.exe")
set(CMAKE_AR "${TOOLCHAIN_PREFIX}/bin/arm-none-eabi-ar.exe")
set(CMAKE_OBJCOPY "${TOOLCHAIN_PREFIX}/bin/arm-none-eabi-objcopy.exe")
set(CMAKE_OBJDUMP "${TOOLCHAIN_PREFIX}/bin/arm-none-eabi-objdump.exe")
set(CMAKE_SIZE "${TOOLCHAIN_PREFIX}/bin/arm-none-eabi-size.exe")

# MinGW Makefiles 生成器配置
set(CMAKE_MAKE_PROGRAM "${MINGW_PATH}/bin/mingw32-make.exe"
    CACHE FILEPATH "Make 程序" FORCE)

# ==========================================
# 系统配置
# ==========================================
set(CMAKE_SYSTEM_NAME Generic)
set(CMAKE_SYSTEM_PROCESSOR arm)
set(CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY)

# ==========================================
# 项目定义
# ==========================================
project(STM32_Template C ASM)

# ==========================================
# MCU 配置
# ==========================================
# STM32F103 (Cortex-M3)
set(MCU_FLAGS
    -mcpu=cortex-m3
    -mthumb
    -msoft-float
)
string(JOIN " " MCU_FLAGS_STR ${MCU_FLAGS})

# ==========================================
# 编译选项
# ==========================================
set(CMAKE_C_FLAGS_INIT "${MCU_FLAGS_STR} -Wall -fdata-sections -ffunction-sections")
set(CMAKE_C_FLAGS_DEBUG "-g -ggdb -O0")
set(CMAKE_C_FLAGS_RELEASE "-O3")
set(CMAKE_ASM_FLAGS_INIT "${MCU_FLAGS_STR} -Wall -x assembler-with-cpp")

# ==========================================
# 链接选项
# ==========================================
set(CMAKE_EXE_LINKER_FLAGS_INIT
    "${MCU_FLAGS_STR} -specs=nano.specs -specs=nosys.specs -Wl,--gc-sections"
)

# ==========================================
# 构建类型
# ==========================================
if(NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE Debug)
endif()
message(STATUS "Build type: ${CMAKE_BUILD_TYPE}")

# ==========================================
# 宏定义
# ==========================================
add_compile_definitions(
    STM32F10X_HD              # High Density 芯片
    USE_STDPERIPH_DRIVER      # 使用标准外设库
    HSE_VALUE=8000000         # 外部晶振 8MHz
)

# ==========================================
# 包含目录（根据实际项目结构调整）
# ==========================================
include_directories(
    ${CMAKE_SOURCE_DIR}/USER
    ${CMAKE_SOURCE_DIR}/CORE
    ${CMAKE_SOURCE_DIR}/STM32F10x_FWLib/inc
    ${CMAKE_SOURCE_DIR}/SYSTEM/sys
    ${CMAKE_SOURCE_DIR}/SYSTEM/delay
    ${CMAKE_SOURCE_DIR}/SYSTEM/usart
    ${CMAKE_SOURCE_DIR}/HARDWARE/LED
    ${CMAKE_SOURCE_DIR}/HARDWARE/KEY
    ${CMAKE_SOURCE_DIR}/HARDWARE/LCD
    ${CMAKE_SOURCE_DIR}/HARDWARE/TIMER
)

# ==========================================
# 源文件收集
# ==========================================
# 用户代码
file(GLOB_RECURSE USER_SOURCES
    "${CMAKE_SOURCE_DIR}/USER/*.c"
)

# HAL/标准外设库
file(GLOB_RECURSE HAL_SOURCES
    "${CMAKE_SOURCE_DIR}/STM32F10x_FWLib/src/*.c"
)

# 系统文件 (delay, sys, usart)
file(GLOB_RECURSE SYSTEM_SOURCES
    "${CMAKE_SOURCE_DIR}/SYSTEM/**/*.c"
)

# 硬件驱动 (LED, KEY, LCD 等)
file(GLOB_RECURSE HARDWARE_SOURCES
    "${CMAKE_SOURCE_DIR}/HARDWARE/**/*.c"
)

# CMSIS 核心文件
set(CORE_SOURCE "${CMAKE_SOURCE_DIR}/CORE/core_cm3.c")

# 启动文件（必须与芯片型号匹配）
# hd = High Density, md = Medium Density, ld = Low Density
set(STARTUP_SOURCE "${CMAKE_SOURCE_DIR}/CORE/startup_stm32f10x_hd.s")

# ==========================================
# 创建可执行文件
# ==========================================
add_executable(${PROJECT_NAME}.elf
    ${USER_SOURCES}
    ${HAL_SOURCES}
    ${SYSTEM_SOURCES}
    ${HARDWARE_SOURCES}
    ${CORE_SOURCE}
    ${STARTUP_SOURCE}
)

# ==========================================
# 链接脚本
# ==========================================
# 链接脚本定义了内存布局（Flash 和 RAM 地址）
set(LINKER_SCRIPT "${CMAKE_SOURCE_DIR}/USER/STM32F10x.ld")

# 检查链接脚本是否存在
if(NOT EXISTS ${LINKER_SCRIPT})
    message(WARNING "Linker script not found: ${LINKER_SCRIPT}")
    message(STATUS "Please copy the linker script from Keil project")
endif()

target_link_options(${PROJECT_NAME}.elf PRIVATE
    -T${LINKER_SCRIPT}
    -Wl,-Map=${PROJECT_NAME}.map,--cref
)

# ==========================================
# 后处理命令
# ==========================================
# 编译后生成 HEX 和 BIN 文件（用于烧录）
add_custom_command(TARGET ${PROJECT_NAME}.elf POST_BUILD
    COMMAND ${CMAKE_OBJCOPY} -O ihex $<TARGET_FILE:${PROJECT_NAME}.elf> ${PROJECT_NAME}.hex
    COMMAND ${CMAKE_OBJCOPY} -O binary $<TARGET_FILE:${PROJECT_NAME}.elf> ${PROJECT_NAME}.bin
    COMMAND ${CMAKE_SIZE} $<TARGET_FILE:${PROJECT_NAME}.elf>
    COMMENT "生成 HEX 和 BIN 文件..."
)

# ==========================================
# 输出目录
# ==========================================
set_target_properties(${PROJECT_NAME}.elf PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR}
)

# ==========================================
# 消息输出
# ==========================================
message(STATUS "Project: ${PROJECT_NAME}")
message(STATUS "MCU: STM32F103 (Cortex-M3)")
message(STATUS "Compiler: ${CMAKE_C_COMPILER}")
message(STATUS "Build Type: ${CMAKE_BUILD_TYPE}")
