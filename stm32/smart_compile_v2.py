#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
STM32 智能编译修复系统 v2.0
功能：CMake + GCC 项目的自动预处理、编译、错误修复循环
支持：Keil 项目迁移、中文路径处理、汇编转换
"""

import os
import sys
import re
import json
import shutil
import subprocess
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Tuple, Optional

class STM32SmartCompiler:
    """STM32 智能编译器主类"""
    
    def __init__(self, project_path: str, max_rounds: int = 10):
        self.project_path = Path(project_path).resolve()
        self.max_rounds = max_rounds
        self.build_path = self.project_path / "build"
        self.temp_drive = "Z:"
        self.use_subst = False
        self.fix_history = []
        self.error_patterns = self._load_error_patterns()
        
        # 工具链路径
        self.toolchain_prefix = Path("C:/tools/stm32-dev")
        self.cmake_exe = shutil.which("cmake") or self.toolchain_prefix / "bin/cmake.exe"
        self.gcc_exe = self.toolchain_prefix / "bin/arm-none-eabi-gcc.exe"
        
    def _load_error_patterns(self) -> Dict:
        """加载错误模式和修复规则"""
        return {
            "assembler_syntax": {
                "patterns": [
                    r"Error: bad instruction",
                    r"Error: selected processor does not support",
                    r"unknown directive"
                ],
                "fix_type": "asm_convert",
                "description": "Keil ARMasm 语法不兼容 GCC"
            },
            "missing_include": {
                "patterns": [
                    r"fatal error: (.+): No such file or directory"
                ],
                "fix_type": "add_include_path",
                "description": "头文件路径缺失"
            },
            "linker_undefined": {
                "patterns": [
                    r"undefined reference to `(.+)'",
                    r"cannot find entry symbol"
                ],
                "fix_type": "fix_linker_script",
                "description": "链接器符号未定义"
            },
            "multiple_definition": {
                "patterns": [
                    r"multiple definition of `(.+)'"
                ],
                "fix_type": "exclude_file",
                "description": "重复定义"
            },
            "thumb_mode": {
                "patterns": [
                    r"uses VFP register arguments",
                    r"does not use VFP register arguments"
                ],
                "fix_type": "add_mthumb",
                "description": "缺少 -mthumb 编译选项"
            }
        }
    
    def analyze_project(self) -> Dict:
        """步骤1: 项目分析 - 检测项目结构和潜在问题"""
        print("=" * 60)
        print("[阶段1] 项目分析")
        print("=" * 60)
        
        analysis = {
            "project_type": None,
            "chip_family": None,
            "has_keil_asm": False,
            "has_cmake": False,
            "chinese_path": False,
            "startup_file": None,
            "linker_script": None,
            "sources": [],
            "issues": []
        }
        
        # 检测中文路径
        try:
            str(self.project_path).encode('ascii')
        except UnicodeEncodeError:
            analysis["chinese_path"] = True
            analysis["issues"].append({
                "type": "chinese_path",
                "severity": "warning",
                "message": "项目路径包含中文，需要使用虚拟盘符编译"
            })
            print("⚠️  检测到中文路径")
        
        # 检测项目类型
        uvprojx_files = list(self.project_path.rglob("*.uvprojx"))
        cmake_files = list(self.project_path.rglob("CMakeLists.txt"))
        
        if uvprojx_files:
            analysis["project_type"] = "keil"
            print(f"📁 检测到 Keil 项目: {uvprojx_files[0].name}")
        
        if cmake_files:
            analysis["has_cmake"] = True
            print(f"📁 检测到 CMake 配置: {cmake_files[0].relative_to(self.project_path)}")
        
        # 检测芯片型号
        for file in self.project_path.rglob("*.h"):
            content = file.read_text(encoding='utf-8', errors='ignore')
            if "STM32F103" in content:
                analysis["chip_family"] = "STM32F1"
                print(f"🔍 检测到芯片系列: STM32F103")
                break
            elif "STM32F407" in content:
                analysis["chip_family"] = "STM32F4"
                print(f"🔍 检测到芯片系列: STM32F407")
                break
        
        # 检测 Keil 汇编文件
        for file in self.project_path.rglob("*.s"):
            content = file.read_text(encoding='utf-8', errors='ignore')
            if "AREA" in content or "PROC" in content or "EXPORT" in content:
                if "gcc" not in file.name.lower():
                    analysis["has_keil_asm"] = True
                    analysis["issues"].append({
                        "type": "keil_asm",
                        "severity": "error",
                        "message": f"发现 Keil 汇编文件: {file.name}",
                        "file": str(file.relative_to(self.project_path))
                    })
                    print(f"⚠️  发现 Keil 汇编文件: {file.name}")
        
        # 检测启动文件
        startup_files = list(self.project_path.rglob("startup_*.s"))
        if startup_files:
            analysis["startup_file"] = str(startup_files[0].relative_to(self.project_path))
            print(f"📄 启动文件: {startup_files[0].name}")
        
        # 检测链接脚本
        ld_files = list(self.project_path.rglob("*.ld"))
        if ld_files:
            analysis["linker_script"] = str(ld_files[0].relative_to(self.project_path))
            print(f"📄 链接脚本: {ld_files[0].name}")
        else:
            analysis["issues"].append({
                "type": "missing_ld",
                "severity": "warning",
                "message": "未找到链接脚本(.ld)，需要创建"
            })
        
        # 统计源文件
        c_files = list(self.project_path.rglob("*.c"))
        analysis["sources"] = [str(f.relative_to(self.project_path)) for f in c_files]
        print(f"📊 源文件数量: {len(c_files)} 个 .c 文件")
        
        print(f"📊 发现 {len(analysis['issues'])} 个潜在问题")
        
        return analysis
    
    def preprocess(self, analysis: Dict) -> bool:
        """步骤2: 预处理 - 在编译前修复已知问题"""
        print("\n" + "=" * 60)
        print("[阶段2] 预处理修复")
        print("=" * 60)
        
        fixed_count = 0
        
        # 修复1: 中文路径处理
        if analysis["chinese_path"]:
            print("🔧 处理中文路径...")
            if self._setup_subst():
                fixed_count += 1
                print("✅ 已设置虚拟盘符 Z:")
        
        # 修复2: Keil 汇编文件转换
        if analysis["has_keil_asm"]:
            print("🔧 转换 Keil 汇编文件...")
            for issue in analysis["issues"]:
                if issue["type"] == "keil_asm":
                    asm_file = self.project_path / issue["file"]
                    if self._convert_asm_file(asm_file):
                        fixed_count += 1
                        print(f"✅ 已转换: {asm_file.name}")
        
        # 修复3: 创建缺失的链接脚本
        if any(i["type"] == "missing_ld" for i in analysis["issues"]):
            if analysis["chip_family"]:
                print(f"🔧 创建链接脚本 ({analysis['chip_family']})...")
                if self._create_linker_script(analysis["chip_family"]):
                    fixed_count += 1
                    print("✅ 已创建链接脚本")
        
        # 修复4: 确保 CMakeLists.txt 存在
        if not analysis["has_cmake"]:
            print("🔧 生成 CMakeLists.txt...")
            if self._generate_cmake(analysis):
                fixed_count += 1
                print("✅ 已生成 CMakeLists.txt")
        
        print(f"\n📊 预处理完成: 修复 {fixed_count} 个问题")
        return fixed_count > 0
    
    def _setup_subst(self) -> bool:
        """设置临时构建目录（复制到无中文路径）"""
        try:
            import tempfile
            self.temp_dir = Path(tempfile.gettempdir()) / "stm32_build_temp"
            
            # 清理并重新创建
            if self.temp_dir.exists():
                shutil.rmtree(self.temp_dir)
            self.temp_dir.mkdir(parents=True, exist_ok=True)
            
            # 复制项目文件（排除大目录）
            print(f"📁 复制项目到临时目录: {self.temp_dir}")
            
            def ignore_patterns(src, names):
                # 忽略不需要复制的文件
                return ['build', '.git', '__pycache__', '*.pyc', '.vs', 
                       'Objects', 'Listings', '.uvprojx.bak']
            
            shutil.copytree(
                self.project_path, 
                self.temp_dir, 
                ignore=ignore_patterns,
                dirs_exist_ok=True
            )
            
            self.use_subst = True
            self.temp_drive = str(self.temp_dir)
            print(f"✅ 项目已复制到临时目录")
            return True
        except Exception as e:
            print(f"⚠️  设置临时目录失败: {e}")
            return False
    
    def _convert_asm_file(self, asm_file: Path) -> bool:
        """转换 Keil 汇编到 GCC 汇编"""
        try:
            content = asm_file.read_text(encoding='utf-8', errors='ignore')
            
            # 简单的语法转换规则
            replacements = [
                (r'^\s*AREA\s+', '.section '),  # AREA → .section
                (r'\bIMPORT\b', '.extern'),    # IMPORT → .extern
                (r'\bEXPORT\b', '.global'),     # EXPORT → .global
                (r'\bPROC\b', ':'),              # PROC → :
                (r'\bENDP\b', ''),              # ENDP → 删除
                (r'\bEQU\b', '.equ'),           # EQU → .equ
                (r'^\s+THUMB\b', '.thumb'),     # THUMB → .thumb
                (r'^\s+PRESERVE8\b', '.p2align 3'), # PRESERVE8 → 对齐
            ]
            
            for pattern, replacement in replacements:
                content = re.sub(pattern, replacement, content, flags=re.MULTILINE | re.IGNORECASE)
            
            # 添加 GCC 头部
            if '.syntax unified' not in content:
                header = """    .syntax unified
    .cpu cortex-m3
    .thumb
"""
                content = header + content
            
            # 保存为 _gcc.s
            gcc_file = asm_file.parent / (asm_file.stem + "_gcc.s")
            gcc_file.write_text(content, encoding='utf-8')
            
            return True
        except Exception as e:
            print(f"⚠️  汇编转换失败: {e}")
            return False
    
    def _create_linker_script(self, chip_family: str) -> bool:
        """创建链接脚本"""
        templates = {
            "STM32F1": """/* STM32F103 Linker Script - Auto Generated */
ENTRY(Reset_Handler)

MEMORY
{
    RAM (xrw)  : ORIGIN = 0x20000000, LENGTH = 20K
    FLASH (rx) : ORIGIN = 0x8000000,  LENGTH = 64K
}

_estack = ORIGIN(RAM) + LENGTH(RAM);

SECTIONS
{
    .isr_vector : { KEEP(*(.isr_vector)) } > FLASH
    .text : { *(.text*) *(.rodata*) } > FLASH
    _sidata = LOADADDR(.data);
    .data : { _sdata = .; *(.data*); _edata = .; } > RAM AT > FLASH
    .bss : { _sbss = .; *(.bss*); *(COMMON); _ebss = .; } > RAM
}""",
            "STM32F4": """/* STM32F407 Linker Script - Auto Generated */
ENTRY(Reset_Handler)

MEMORY
{
    RAM (xrw)  : ORIGIN = 0x20000000, LENGTH = 128K
    CCM (xrw)  : ORIGIN = 0x10000000, LENGTH = 64K
    FLASH (rx) : ORIGIN = 0x8000000,  LENGTH = 512K
}

_estack = ORIGIN(RAM) + LENGTH(RAM);

SECTIONS
{
    .isr_vector : { KEEP(*(.isr_vector)) } > FLASH
    .text : { *(.text*) *(.rodata*) } > FLASH
    _sidata = LOADADDR(.data);
    .data : { _sdata = .; *(.data*); _edata = .; } > RAM AT > FLASH
    .bss : { _sbss = .; *(.bss*); *(COMMON); _ebss = .; } > RAM
}"""
        }
        
        if chip_family not in templates:
            return False
        
        ld_file = self.project_path / f"{chip_family}_FLASH.ld"
        ld_file.write_text(templates[chip_family], encoding='utf-8')
        return True
    
    def _generate_cmake(self, analysis: Dict) -> bool:
        """生成 CMakeLists.txt"""
        chip_define = "STM32F103xB" if analysis["chip_family"] == "STM32F1" else "STM32F407xx"
        ld_script = analysis.get("linker_script") or f"{analysis['chip_family']}_FLASH.ld"
        ld_script = ld_script.replace("\\", "/")  # 确保使用正斜杠
        
        cmake_content = f"""cmake_minimum_required(VERSION 3.17)
project(STM32_Project C ASM)

# 工具链
set(TOOLCHAIN_PREFIX "C:/tools/stm32-dev")
set(CMAKE_C_COMPILER "${{TOOLCHAIN_PREFIX}}/bin/arm-none-eabi-gcc.exe")
set(CMAKE_ASM_COMPILER "${{TOOLCHAIN_PREFIX}}/bin/arm-none-eabi-gcc.exe")

# MCU 配置
set(MCU_FLAGS -mcpu=cortex-m3 -mthumb -msoft-float)
add_compile_definitions({chip_define} USE_HAL_DRIVER)

# 包含目录
include_directories(
    ${{CMAKE_SOURCE_DIR}}/Inc
    ${{CMAKE_SOURCE_DIR}}/Drivers/CMSIS/Include
    ${{CMAKE_SOURCE_DIR}}/Drivers/STM32F1xx_HAL_Driver/Inc
)

# 源文件
file(GLOB_RECURSE SOURCES 
    "${{CMAKE_SOURCE_DIR}}/Src/*.c"
    "${{CMAKE_SOURCE_DIR}}/Drivers/STM32F1xx_HAL_Driver/Src/*.c"
)

# 启动文件
set(STARTUP_FILE "${{CMAKE_SOURCE_DIR}}/startup_stm32f103xb.s")

add_executable(${{PROJECT_NAME}}.elf ${{SOURCES}} ${{STARTUP_FILE}})

# 链接选项
set(LINKER_SCRIPT "${{CMAKE_SOURCE_DIR}}/{ld_script}")
target_link_options(${{PROJECT_NAME}}.elf PRIVATE 
    -T${{LINKER_SCRIPT}} ${{MCU_FLAGS}} -Wl,--gc-sections
)

# 生成 HEX/BIN
add_custom_command(TARGET ${{PROJECT_NAME}}.elf POST_BUILD
    COMMAND ${{TOOLCHAIN_PREFIX}}/bin/arm-none-eabi-objcopy -O ihex $<TARGET_FILE:${{PROJECT_NAME}}.elf> ${{PROJECT_NAME}}.hex
    COMMAND ${{TOOLCHAIN_PREFIX}}/bin/arm-none-eabi-objcopy -O binary $<TARGET_FILE:${{PROJECT_NAME}}.elf> ${{PROJECT_NAME}}.bin
)
"""
        
        cmake_file = self.project_path / "CMakeLists.txt"
        cmake_file.write_text(cmake_content, encoding='utf-8')
        return True
    
    def compile(self) -> Tuple[bool, List[Dict]]:
        """步骤3: 编译并解析错误"""
        print("\n" + "=" * 60)
        print("[阶段3] 编译")
        print("=" * 60)
        
        # 确定编译路径
        if self.use_subst:
            work_path = Path(self.temp_drive)
            # 切换到虚拟盘符
            os.chdir(str(work_path))
        else:
            work_path = self.project_path
        
        build_dir = work_path / "build"
        
        # 清理旧构建
        if build_dir.exists():
            shutil.rmtree(build_dir)
        
        # 配置
        print("🔧 CMake 配置...")
        config_cmd = [
            str(self.cmake_exe),
            "-G", "MinGW Makefiles",
            "-B", str(build_dir),
            "-S", str(work_path)
        ]
        
        config_result = subprocess.run(
            config_cmd, capture_output=True, text=True, encoding='utf-8', errors='ignore',
            cwd=str(work_path) if self.use_subst else None
        )
        
        if config_result.returncode != 0:
            print("❌ CMake 配置失败")
            print("错误输出:")
            print(config_result.stderr if config_result.stderr else "(无错误输出)")
            print(config_result.stdout if config_result.stdout else "(无标准输出)")
            return False, self._parse_cmake_errors(config_result.stderr + config_result.stdout)
        
        # 编译
        print("🔨 开始编译...")
        build_cmd = [
            str(self.cmake_exe),
            "--build", str(build_dir),
            "-j4"
        ]
        
        build_result = subprocess.run(
            build_cmd, capture_output=True, text=True, encoding='utf-8', errors='ignore',
            cwd=str(work_path) if self.use_subst else None
        )
        
        # 解析错误
        errors = self._parse_compile_errors(build_result.stderr + build_result.stdout)
        
        if build_result.returncode == 0 and not errors:
            print("✅ 编译成功！")
            return True, []
        
        print(f"❌ 编译失败: 发现 {len(errors)} 个错误")
        return False, errors
    
    def _parse_cmake_errors(self, output: str) -> List[Dict]:
        """解析 CMake 配置错误"""
        errors = []
        
        # 检测工具链错误
        if "The C compiler" in output and "is not able to compile" in output:
            errors.append({
                "type": "toolchain_error",
                "message": "工具链配置错误，请检查 arm-none-eabi-gcc 路径",
                "file": None,
                "line": None
            })
        
        return errors
    
    def _parse_compile_errors(self, output: str) -> List[Dict]:
        """解析编译错误"""
        errors = []
        
        # GCC 错误格式: file:line:column: error: message
        pattern = r'(.+):(\d+):(\d+):\s*(error|warning):\s*(.+)'
        
        for match in re.finditer(pattern, output):
            errors.append({
                "file": match.group(1),
                "line": int(match.group(2)),
                "column": int(match.group(3)),
                "severity": match.group(4),
                "message": match.group(5).strip()
            })
        
        # 链接器错误
        ld_pattern = r'undefined reference to `(.+)'
        for match in re.finditer(ld_pattern, output):
            errors.append({
                "type": "linker_error",
                "message": f"undefined reference to {match.group(1)}",
                "symbol": match.group(1)
            })
        
        return errors
    
    def analyze_and_fix(self, errors: List[Dict]) -> Tuple[int, List[Dict]]:
        """步骤4: 分析错误并生成修复"""
        print("\n" + "=" * 60)
        print("[阶段4] 错误分析与修复")
        print("=" * 60)
        
        if not errors:
            return 0, []
        
        fixes = []
        
        for error in errors:
            message = error.get("message", "")
            error_type = error.get("type", "compile")
            
            # 匹配错误类型
            for pattern_name, pattern_info in self.error_patterns.items():
                for pattern in pattern_info["patterns"]:
                    if re.search(pattern, message, re.IGNORECASE):
                        fix = self._generate_fix(pattern_name, error, pattern_info)
                        if fix:
                            fixes.append(fix)
                        break
        
        # 去重
        unique_fixes = []
        seen = set()
        for fix in fixes:
            key = (fix.get("type"), fix.get("file"))
            if key not in seen:
                seen.add(key)
                unique_fixes.append(fix)
        
        print(f"🔍 分析 {len(errors)} 个错误，生成 {len(unique_fixes)} 个修复方案")
        
        return len(unique_fixes), unique_fixes
    
    def _generate_fix(self, pattern_name: str, error: Dict, pattern_info: Dict) -> Optional[Dict]:
        """根据错误类型生成修复"""
        fix_type = pattern_info["fix_type"]
        
        if fix_type == "asm_convert":
            return {
                "type": "asm_convert",
                "file": error.get("file"),
                "description": pattern_info["description"],
                "action": "convert_keil_to_gcc"
            }
        
        elif fix_type == "add_include_path":
            # 提取缺失的头文件名
            match = re.search(r"No such file or directory: (.+)", error.get("message", ""))
            if match:
                header = match.group(1).strip().strip('"<>')
                return {
                    "type": "add_include_path",
                    "header": header,
                    "description": f"添加 {header} 的搜索路径",
                    "action": "update_cmake_includes"
                }
        
        elif fix_type == "fix_linker_script":
            return {
                "type": "fix_linker_script",
                "description": pattern_info["description"],
                "action": "add_missing_symbols"
            }
        
        elif fix_type == "exclude_file":
            match = re.search(r"multiple definition of `(.+)'", error.get("message", ""))
            if match:
                symbol = match.group(1)
                return {
                    "type": "exclude_file",
                    "symbol": symbol,
                    "description": f"排除重复定义 {symbol} 的文件",
                    "action": "find_and_exclude_file"
                }
        
        elif fix_type == "add_mthumb":
            return {
                "type": "add_mthumb",
                "description": pattern_info["description"],
                "action": "update_cmake_flags"
            }
        
        return None
    
    def apply_fixes(self, fixes: List[Dict]) -> int:
        """应用修复"""
        applied = 0
        
        for fix in fixes:
            print(f"🔧 应用修复: {fix.get('description', fix['type'])}")
            
            if fix["type"] == "asm_convert":
                if fix.get("file"):
                    asm_file = self.project_path / fix["file"]
                    if self._convert_asm_file(asm_file):
                        applied += 1
            
            elif fix["type"] == "add_include_path":
                if self._add_include_path(fix.get("header", "")):
                    applied += 1
            
            elif fix["type"] == "fix_linker_script":
                if self._fix_linker_script():
                    applied += 1
            
            elif fix["type"] == "exclude_file":
                if self._exclude_file_by_symbol(fix.get("symbol", "")):
                    applied += 1
            
            elif fix["type"] == "add_mthumb":
                if self._add_mthumb_flag():
                    applied += 1
        
        self.fix_history.extend(fixes)
        return applied
    
    def _add_include_path(self, header: str) -> bool:
        """添加包含路径到 CMakeLists.txt"""
        cmake_file = self.project_path / "CMakeLists.txt"
        if not cmake_file.exists():
            return False
        
        content = cmake_file.read_text(encoding='utf-8')
        
        # 查找可能的头文件路径
        for root, dirs, files in os.walk(self.project_path):
            if header in files:
                rel_path = Path(root).relative_to(self.project_path)
                if "include_directories" in content:
                    # 添加路径
                    new_include = f'    ${{CMAKE_SOURCE_DIR}}/{rel_path.as_posix()}'
                    if new_include not in content:
                        content = content.replace(
                            "include_directories(",
                            f"include_directories(\n{new_include}"
                        )
                        cmake_file.write_text(content, encoding='utf-8')
                        return True
        
        return False
    
    def _fix_linker_script(self) -> bool:
        """修复链接脚本符号"""
        ld_files = list(self.project_path.rglob("*.ld"))
        if not ld_files:
            return False
        
        ld_file = ld_files[0]
        content = ld_file.read_text(encoding='utf-8')
        
        # 添加缺失的符号定义
        additions = []
        if "_estack" not in content:
            additions.append("_estack = ORIGIN(RAM) + LENGTH(RAM);")
        if "_sidata" not in content:
            additions.append("_sidata = LOADADDR(.data);")
        
        if additions:
            content = "/* Auto-fixed linker script */\n" + "\n".join(additions) + "\n" + content
            ld_file.write_text(content, encoding='utf-8')
            return True
        
        return False
    
    def _exclude_file_by_symbol(self, symbol: str) -> bool:
        """根据符号排除文件"""
        # 查找定义该符号的文件
        for c_file in self.project_path.rglob("*.c"):
            content = c_file.read_text(encoding='utf-8', errors='ignore')
            if symbol in content:
                # 从 CMakeLists.txt 中排除
                cmake_file = self.project_path / "CMakeLists.txt"
                if cmake_file.exists():
                    cmake_content = cmake_file.read_text(encoding='utf-8')
                    # 添加排除规则（简化版）
                    exclude_pattern = f'# Exclude: {c_file.name}\nlist(FILTER SOURCES EXCLUDE REGEX "{c_file.name}")'
                    if exclude_pattern not in cmake_content:
                        cmake_content = cmake_content.replace("file(GLOB_RECURSE SOURCES", 
                            f"{exclude_pattern}\n\nfile(GLOB_RECURSE SOURCES")
                        cmake_file.write_text(cmake_content, encoding='utf-8')
                        return True
        
        return False
    
    def _add_mthumb_flag(self) -> bool:
        """添加 -mthumb 编译选项"""
        cmake_file = self.project_path / "CMakeLists.txt"
        if not cmake_file.exists():
            return False
        
        content = cmake_file.read_text(encoding='utf-8')
        
        if "-mthumb" not in content:
            # 在 MCU_FLAGS 中添加 -mthumb
            content = content.replace(
                'set(MCU_FLAGS -mcpu=cortex-m3 -msoft-float)',
                'set(MCU_FLAGS -mcpu=cortex-m3 -mthumb -msoft-float)'
            )
            cmake_file.write_text(content, encoding='utf-8')
            return True
        
        return False
    
    def run(self) -> bool:
        """主运行流程"""
        print("╔══════════════════════════════════════════════════════════════╗")
        print("║     STM32 智能编译修复系统 v2.0                              ║")
        print("║     Smart Auto-Compile & Fix for CMake/GCC                 ║")
        print("╚══════════════════════════════════════════════════════════════╝")
        print(f"项目路径: {self.project_path}")
        print(f"最大轮数: {self.max_rounds}")
        print("")
        
        # 阶段1: 项目分析
        analysis = self.analyze_project()
        
        # 阶段2: 预处理
        self.preprocess(analysis)
        
        # 阶段3-5: 编译循环
        round_num = 0
        success = False
        previous_errors = []
        same_error_count = 0
        
        while round_num < self.max_rounds and not success:
            round_num += 1
            print(f"\n{'=' * 60}")
            print(f"[编译轮次 {round_num}/{self.max_rounds}]")
            print('=' * 60)
            
            # 编译
            success, errors = self.compile()
            
            if success:
                break
            
            # 检测循环错误
            if errors == previous_errors:
                same_error_count += 1
                if same_error_count >= 2:
                    print(f"⚠️  连续 {same_error_count} 轮出现相同错误，停止自动修复")
                    break
            else:
                same_error_count = 0
            
            previous_errors = errors
            
            # 分析并修复
            fix_count, fixes = self.analyze_and_fix(errors)
            
            if fix_count == 0:
                print("⚠️  没有找到可自动修复的方案，需要人工介入")
                break
            
            applied = self.apply_fixes(fixes)
            print(f"✅ 应用了 {applied} 个修复")
        
        # 最终报告
        print("\n" + "=" * 60)
        print("[最终报告]")
        print("=" * 60)
        
        if success:
            print("✅ 编译成功！")
            print(f"总轮数: {round_num}/{self.max_rounds}")
            print(f"修复次数: {len(self.fix_history)}")
            
            # 显示输出文件
            build_dir = self.project_path / "build"
            for ext in ["hex", "bin", "elf"]:
                files = list(build_dir.glob(f"*.{ext}"))
                if files:
                    size = files[0].stat().st_size
                    print(f"  📄 {files[0].name} ({size:,} bytes)")
        else:
            print("❌ 编译失败")
            print(f"总轮数: {round_num}/{self.max_rounds}")
        
        # 清理 subst
        if self.use_subst:
            subprocess.run(["subst", self.temp_drive, "/D"], capture_output=True)
        
        return success


def main():
    """命令行入口"""
    import argparse
    
    parser = argparse.ArgumentParser(description="STM32 智能编译修复系统 v2.0")
    parser.add_argument("project_path", help="STM32 项目路径")
    parser.add_argument("--max-rounds", type=int, default=10, help="最大编译轮数")
    
    args = parser.parse_args()
    
    compiler = STM32SmartCompiler(args.project_path, args.max_rounds)
    success = compiler.run()
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
