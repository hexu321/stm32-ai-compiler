# STM32 自动编译修复脚本
# 功能：自动循环编译 → 分析错误 → 修复 → 再编译，直到成功或达到限制
# 适用：Keil uVision 项目 (.uvprojx)

param(
    [string]$ProjectPath = ".",
    [string]$ProjectName = "*.uvprojx",
    [int]$MaxRounds = 10,
    [int]$SameErrorThreshold = 2,
    [string]$UV4Path = "D:\Keil_v5\UV4\UV4.exe"
)

$ErrorActionPreference = "Continue"
$round = 0
$previousErrors = @()
$sameErrorCount = 0
$success = $false
$fixHistory = @()

function Write-Separator {
    Write-Host "=" * 60 -ForegroundColor Cyan
}

function Invoke-Compile {
    param([string]$ProjFile, [string]$LogFile)
    
    Write-Host "[编译] 开始第 $round 轮编译..." -ForegroundColor Yellow
    & $UV4Path -r $ProjFile -o $LogFile 2>&1 | Out-Null
    
    if (Test-Path $LogFile) {
        return Get-Content $LogFile -Raw
    }
    return $null
}

function Parse-Errors {
    param([string]$LogContent)
    
    $errors = @()
    $warnings = @()
    
    # 匹配错误：filepath(line): error: message
    $errorPattern = '(.+)?
?(\d+)\): error: (.+)'
    $warningPattern = '(.+)?
?(\d+)\): warning: (.+)'
    
    $matches = [regex]::Matches($LogContent, $errorPattern)
    foreach ($match in $matches) {
        $errors += @{
            File = $match.Groups[1].Value.Trim()
            Line = [int]$match.Groups[2].Value
            Message = $match.Groups[3].Value.Trim()
            Full = $match.Value
        }
    }
    
    $warnMatches = [regex]::Matches($LogContent, $warningPattern)
    foreach ($match in $warnMatches) {
        $warnings += @{
            File = $match.Groups[1].Value.Trim()
            Line = [int]$match.Groups[2].Value
            Message = $match.Groups[3].Value.Trim()
        }
    }
    
    return @{ Errors = $errors; Warnings = $warnings }
}

function Test-SameErrors {
    param([array]$Current, [array]$Previous)
    
    if ($Current.Count -eq 0 -or $Previous.Count -eq 0) { return $false }
    if ($Current.Count -ne $Previous.Count) { return $false }
    
    for ($i = 0; $i -lt $Current.Count; $i++) {
        if ($Current[$i].Message -ne $Previous[$i].Message) {
            return $false
        }
    }
    return $true
}

function Show-Status {
    param([int]$Round, [int]$Max, [int]$Errors, [int]$Warnings)
    
    Write-Separator
    Write-Host "轮次: $Round / $Max" -NoNewline
    Write-Host "  错误: " -NoNewline
    if ($Errors -eq 0) {
        Write-Host $Errors -ForegroundColor Green -NoNewline
    } else {
        Write-Host $Errors -ForegroundColor Red -NoNewline
    }
    Write-Host "  警告: $Warnings" -NoNewline
    Write-Host "  时间: $(Get-Date -Format 'HH:mm:ss')"
    Write-Separator
}

function Invoke-AIFix {
    param([array]$Errors, [string]$ProjectDir)
    
    # 这里调用 AI 分析错误并生成修复
    # 简化版：直接返回预设的修复规则
    $fixes = @()
    
    foreach ($err in $Errors) {
        $fix = $null
        
        # AC5 → AC6 修复
        if ($err.Message -match "#pragma import") {
            $fix = @{
                Type = "AC5_Pragma"
                File = $err.File
                Old = "#pragma import(__use_no_semihosting)"
                New = '__asm(".global __use_no_semihosting\n\t");'
            }
        }
        # __FILE 重定义
        elseif ($err.Message -match "redefinition of '__FILE'") {
            $fix = @{
                Type = "Remove_FILE_Define"
                File = $err.File
                Pattern = "struct __FILE\s*\{\s*int handle;\s*\};"
                Action = "Remove"
            }
        }
        # Naked function 修复
        elseif ($err.Message -match "naked function") {
            $fix = @{
                Type = "Naked_Function"
                File = $err.File
                Note = "需要手动修复: 改为 __attribute__((naked)) + __asm volatile"
            }
        }
        
        if ($fix) {
            $fixes += $fix
        }
    }
    
    return $fixes
}

function Apply-Fix {
    param([hashtable]$Fix, [string]$ProjectDir)
    
    $filePath = Join-Path $ProjectDir $Fix.File
    if (-not (Test-Path $filePath)) {
        Write-Host "  ⚠️ 文件不存在: $($Fix.File)" -ForegroundColor Yellow
        return $false
    }
    
    $content = Get-Content $filePath -Raw
    $original = $content
    
    switch ($Fix.Type) {
        "AC5_Pragma" {
            $content = $content -replace [regex]::Escape($Fix.Old), $Fix.New
        }
        "Remove_FILE_Define" {
            $content = $content -replace $Fix.Pattern, ""
        }
        "Naked_Function" {
            Write-Host "  ⚠️ $($Fix.Note)" -ForegroundColor Yellow
            return $false
        }
    }
    
    if ($content -ne $original) {
        $content | Set-Content $filePath -NoNewline
        Write-Host "  ✅ 已修复: $($Fix.Type) in $($Fix.File)" -ForegroundColor Green
        return $true
    }
    
    return $false
}

# ==================== 主程序 ====================

Write-Host @"
╔══════════════════════════════════════════════════════════════╗
║     STM32 自动编译修复系统                                   ║
║     Auto Compile & Fix with Round Limit                      ║
╚══════════════════════════════════════════════════════════════╝
"@ -ForegroundColor Cyan

Write-Host "项目路径: $ProjectPath"
Write-Host "最大轮数: $MaxRounds"
Write-Host "相同错误阈值: $SameErrorThreshold"
Write-Host ""

# 查找项目文件
$projFile = Get-ChildItem -Path $ProjectPath -Filter $ProjectName -Recurse | Select-Object -First 1
if (-not $projFile) {
    Write-Host "❌ 未找到项目文件: $ProjectName" -ForegroundColor Red
    exit 1
}

Write-Host "找到项目: $($projFile.FullName)"

# 主循环
while ($round -lt $MaxRounds -and -not $success) {
    $round++
    $logFile = Join-Path $ProjectPath "auto_build_round_$round.log"
    
    # 编译
    $logContent = Invoke-Compile -ProjFile $projFile.FullName -LogFile $logFile
    
    if (-not $logContent) {
        Write-Host "❌ 无法读取编译日志" -ForegroundColor Red
        break
    }
    
    # 解析错误
    $result = Parse-Errors -LogContent $logContent
    $errorCount = $result.Errors.Count
    $warningCount = $result.Warnings.Count
    
    Show-Status -Round $round -Max $MaxRounds -Errors $errorCount -Warnings $warningCount
    
    # 检查是否成功
    if ($errorCount -eq 0) {
        $success = $true
        Write-Host "✅ 编译成功！共耗时 $round 轮" -ForegroundColor Green
        break
    }
    
    # 显示错误详情
    Write-Host "发现 $errorCount 个错误:" -ForegroundColor Red
    foreach ($err in $result.Errors | Select-Object -First 5) {
        Write-Host "  - $($err.File):$($err.Line) : $($err.Message)" -ForegroundColor Gray
    }
    if ($result.Errors.Count -gt 5) {
        Write-Host "  ... 还有 $($result.Errors.Count - 5) 个错误" -ForegroundColor Gray
    }
    
    # 检查相同错误循环
    if (Test-SameErrors -Current $result.Errors -Previous $previousErrors) {
        $sameErrorCount++
        Write-Host "⚠️ 检测到相同错误 (第 $sameErrorCount 次)" -ForegroundColor Yellow
        
        if ($sameErrorCount -ge $SameErrorThreshold) {
            Write-Host "❌ 连续 $SameErrorThreshold 轮出现相同错误，停止自动修复" -ForegroundColor Red
            Write-Host "建议：需要人工介入处理这些错误" -ForegroundColor Yellow
            break
        }
    } else {
        $sameErrorCount = 0
    }
    
    # 尝试自动修复
    Write-Host "尝试自动修复..." -ForegroundColor Cyan
    $fixes = Invoke-AIFix -Errors $result.Errors -ProjectDir $ProjectPath
    
    if ($fixes.Count -eq 0) {
        Write-Host "⚠️ 没有找到可自动修复的方案" -ForegroundColor Yellow
        Write-Host "建议：查看详细错误日志并手动修复" -ForegroundColor Yellow
        break
    }
    
    $appliedCount = 0
    foreach ($fix in $fixes) {
        if (Apply-Fix -Fix $fix -ProjectDir $ProjectPath) {
            $appliedCount++
            $fixHistory += $fix
        }
    }
    
    Write-Host "应用了 $appliedCount 个修复" -ForegroundColor Green
    
    # 保存当前错误用于下一轮比较
    $previousErrors = $result.Errors
    
    Start-Sleep -Milliseconds 500
}

# ==================== 最终报告 ====================

Write-Separator
Write-Host "最终报告" -ForegroundColor Cyan
Write-Separator

if ($success) {
    Write-Host "✅ 编译成功！" -ForegroundColor Green
    Write-Host "总轮数: $round / $MaxRounds"
    Write-Host "修复次数: $($fixHistory.Count)"
    Write-Host "生成文件:"
    
    $outputDir = Join-Path $ProjectPath "OBJ"
    if (Test-Path $outputDir) {
        $hexFile = Get-ChildItem -Path $outputDir -Filter "*.hex" | Select-Object -First 1
        if ($hexFile) {
            Write-Host "  - $($hexFile.FullName)" -ForegroundColor Green
        }
    }
} else {
    Write-Host "❌ 编译失败或达到限制" -ForegroundColor Red
    Write-Host "总轮数: $round / $MaxRounds"
    
    if ($sameErrorCount -ge $SameErrorThreshold) {
        Write-Host "停止原因: 连续 $SameErrorThreshold 轮出现相同错误（无法自动修复）" -ForegroundColor Yellow
    } elseif ($round -ge $MaxRounds) {
        Write-Host "停止原因: 达到最大轮数限制 ($MaxRounds)" -ForegroundColor Yellow
    }
}

Write-Host ""
Write-Host "修复历史:" -ForegroundColor Cyan
if ($fixHistory.Count -eq 0) {
    Write-Host "  无"
} else {
    foreach ($fix in $fixHistory) {
        Write-Host "  - $($fix.Type) in $($fix.File)"
    }
}

Write-Separator
Write-Host "日志文件位置: $ProjectPath\auto_build_round_*.log"

# 返回结果
exit ($success ? 0 : 1)
