<#
.SYNOPSIS
  Pure read-only (+ self-cleaning UTF-8 temp file check) environment verification
  script for dev-starter-kit on Windows. Safe to paste raw output back for review:
  never prints API keys, tokens, full internal URLs, or personal email values.
#>
param(
  [string]$KitRoot = "D:\workspace\dev-starter-kit",
  [string]$VaultRoot = "D:\workspace\work-vault",
  [string]$MemPalaceEnv = "D:\workspace\tools\mempalace-env",
  [string]$McpConfigPath = ""
)

$ErrorActionPreference = "SilentlyContinue"
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}

function Write-Section($title) {
  Write-Host ""
  Write-Host "=== $title ==="
}

Write-Section "0. REPORT META"
Write-Host ("Time: " + (Get-Date -Format "yyyy-MM-dd HH:mm:ss"))
Write-Host ("OS: " + [System.Environment]::OSVersion.VersionString)
Write-Host ("Arch: " + $env:PROCESSOR_ARCHITECTURE)
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
Write-Host ("IsAdmin: " + $isAdmin)
Write-Host ("UserProfileHasNonAsciiOrSpace: " + [bool]($env:USERPROFILE -match '[^\x00-\x7F]|\s'))
Write-Host ("ConsoleOutputEncoding: " + [Console]::OutputEncoding.WebName)
Write-Host ("PSVersion: " + $PSVersionTable.PSVersion.ToString())
Write-Host ("ExecutionPolicy(CurrentUser/Process): " + (Get-ExecutionPolicy -Scope CurrentUser) + " / " + (Get-ExecutionPolicy -Scope Process))

Write-Section "1. DISK SPACE (GB)"
Get-PSDrive -PSProvider FileSystem | Where-Object { $_.Used -ne $null -or $_.Free -ne $null } | ForEach-Object {
  $freeGB = [math]::Round($_.Free / 1GB, 2)
  Write-Host ("Drive " + $_.Name + ": Free=" + $freeGB + " GB")
}

Write-Section "2. TOOLCHAIN & PATH CONFLICTS"
foreach ($cmd in @("git","node","npm","pnpm","python","py","uv","java","mvn","go","code","winget")) {
  $all = @(Get-Command $cmd -All -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -Unique)
  if ($all.Count -eq 0) {
    Write-Host ("[" + $cmd + "] => NOT FOUND")
  } else {
    $first = $all[0]
    $ver = ""
    try {
      switch ($cmd) {
        "git"    { $ver = (& git --version 2>&1 | Select-Object -First 1) }
        "node"   { $ver = (& node -v 2>&1 | Select-Object -First 1) }
        "npm"    { $ver = (& npm -v 2>&1 | Select-Object -First 1) }
        "pnpm"   { $ver = (& pnpm -v 2>&1 | Select-Object -First 1) }
        "python" { $ver = (& python --version 2>&1 | Select-Object -First 1) }
        "py"     { $ver = (& py -0 2>&1 | Out-String).Trim().Replace("`r`n", " | ").Replace("`n", " | ") }
        "uv"     { $ver = (& uv --version 2>&1 | Select-Object -First 1) }
        "java"   { $ver = (& java -version 2>&1 | Select-Object -First 1) }
        "mvn"    { $ver = (& mvn -v 2>&1 | Select-Object -First 1) }
        "go"     { $ver = (& go version 2>&1 | Select-Object -First 1) }
        "code"   { $ver = (& code --version 2>&1 | Select-Object -First 1) }
        "winget" { $ver = (& winget --version 2>&1 | Select-Object -First 1) }
      }
    } catch { $ver = "ERR" }
    $aliasWarn = ""
    if ($cmd -eq "python" -and ($first -match "WindowsApps")) { $aliasWarn = " [WARN: WindowsApps STUB]" }
    Write-Host ("[" + $cmd + "] => " + $ver + " | path=" + $first + " | matches=" + $all.Count + $aliasWarn)
  }
}

Write-Section "3. GIT CONFIG (REDACTED)"
foreach ($key in @("core.longpaths","core.quotepath","core.autocrlf","init.defaultbranch","commit.template","http.proxy","https.proxy")) {
  $val = (& git config --get $key 2>$null)
  if ([string]::IsNullOrWhiteSpace($val)) {
    Write-Host ("git " + $key + " = (unset)")
  } elseif ($key -match "proxy") {
    $isLocalPort = ($val -match "127\.0\.0\.1|localhost")
    Write-Host ("git " + $key + " = (set, localhost=" + $isLocalPort + ")")
  } else {
    Write-Host ("git " + $key + " = " + $val)
  }
}
$gitName = (& git config --get user.name 2>$null)
$gitEmail = (& git config --get user.email 2>$null)
$emailDomain = if ($gitEmail -match "@(.+)$") { $Matches[1] } else { "(unset)" }
Write-Host ("git user.name set: " + (-not [string]::IsNullOrWhiteSpace($gitName)))
Write-Host ("git user.email domain: " + $emailDomain)
$tmpl = (& git config --get commit.template 2>$null)
if ($tmpl -and (Test-Path $tmpl)) {
  $hasCoAuthor = [bool](Select-String -Path $tmpl -Pattern "Co-Authored-By" -Quiet)
  Write-Host ("git commit.template contains Co-Authored-By: " + $hasCoAuthor)
}

Write-Section "4. PROXY ENV PRESENCE (NO VALUES)"
foreach ($e in @("HTTP_PROXY","HTTPS_PROXY","ALL_PROXY","NO_PROXY")) {
  $v = [Environment]::GetEnvironmentVariable($e)
  if ([string]::IsNullOrWhiteSpace($v)) {
    Write-Host ($e + ": (unset)")
  } else {
    $isLocal = ($v -match "127\.0\.0\.1|localhost")
    Write-Host ($e + ": set (localhost=" + $isLocal + ")")
  }
}

Write-Section "5. VS CODE EXTENSIONS (COUNT & KEY ONES)"
if (Get-Command code -ErrorAction SilentlyContinue) {
  $exts = @(& code --list-extensions 2>$null)
  Write-Host ("Total extensions: " + $exts.Count)
  $keyExts = $exts | Where-Object { $_ -match "chinese|eslint|prettier|python|pylance|gitlens|yaml|markdown|java|golang" }
  Write-Host ("Matched key extensions: " + ($keyExts -join ", "))
} else {
  Write-Host "code CLI not found"
}

Write-Section "6. OBSIDIAN & WORK VAULT"
$obsCandidates = @(
  "$env:LOCALAPPDATA\Programs\obsidian\Obsidian.exe",
  "$env:LOCALAPPDATA\Obsidian\Obsidian.exe",
  "C:\Program Files\Obsidian\Obsidian.exe",
  "D:\workspace\tools\obsidian\Obsidian.exe"
)
$obsFound = @($obsCandidates | Where-Object { Test-Path $_ })
Write-Host ("Obsidian.exe found: " + ($(if ($obsFound.Count -gt 0) { $obsFound -join "; " } else { "NOT FOUND IN COMMON PATHS" })))
Write-Host ("Vault root exists: " + (Test-Path $VaultRoot) + " (" + $VaultRoot + ")")
if (Test-Path $VaultRoot) {
  $items = @(Get-ChildItem $VaultRoot -Name)
  Write-Host ("Vault entries: " + ($items -join ", "))
  # Self-cleaning UTF-8 Chinese read/write test
  $probeFile = Join-Path $VaultRoot "00-inbox\.verify_utf8_probe.md"
  $probeText = "中文读写自检-OK-2026"
  try {
    $probeParent = Split-Path $probeFile -Parent
    if (-not (Test-Path $probeParent)) { New-Item -ItemType Directory -Path $probeParent -Force | Out-Null }
    [System.IO.File]::WriteAllText($probeFile, $probeText, [System.Text.UTF8Encoding]::new($false))
    $readBack = [System.IO.File]::ReadAllText($probeFile, [System.Text.UTF8Encoding]::new($false))
    Write-Host ("Vault UTF-8 write/read match: " + ($readBack -eq $probeText))
    Remove-Item $probeFile -Force -ErrorAction SilentlyContinue
    Write-Host ("Vault probe cleaned: " + (-not (Test-Path $probeFile)))
  } catch {
    Write-Host ("Vault UTF-8 test FAILED: " + $_.Exception.Message)
  }
}

Write-Section "7. MEMPALACE ENV & MCP CONFIG"
$mpPy = Join-Path $MemPalaceEnv "Scripts\python.exe"
if (Test-Path $mpPy) {
  Write-Host ("MemPalace python: " + $mpPy)
  $mpVer = (& $mpPy --version 2>&1 | Select-Object -First 1)
  Write-Host ("MemPalace python version: " + $mpVer)
  $pipShow = (& $mpPy -m pip show mempalace 2>&1 | Select-String "^Name:|^Version:|^Location:")
  Write-Host ($pipShow -join " | ")
  $impCheck = (& $mpPy -c "import chromadb, yaml, mempalace.mcp_server; print('IMPORT_OK')" 2>&1 | Select-Object -Last 1)
  Write-Host ("MemPalace import check: " + $impCheck)
} else {
  Write-Host ("MISSING: " + $mpPy)
}

$mcpCandidates = @()
if ($McpConfigPath) { $mcpCandidates += $McpConfigPath }
$mcpCandidates += @(
  "$env:USERPROFILE\.claude.json",
  "$env:USERPROFILE\.gemini\antigravity\mcp_config.json",
  "$env:USERPROFILE\.gemini\config\mcp_config.json",
  "$env:APPDATA\Claude\claude_desktop_config.json"
)
$mcpCandidates = $mcpCandidates | Select-Object -Unique
foreach ($cfg in $mcpCandidates) {
  if (Test-Path $cfg) {
    $bakExists = (@(Get-ChildItem ($cfg + ".bak*") -ErrorAction SilentlyContinue).Count -gt 0)
    try {
      $raw = Get-Content $cfg -Raw -Encoding UTF8 -ErrorAction Stop
      if ([string]::IsNullOrWhiteSpace($raw)) { throw "Empty JSON file" }
      $json = $raw | ConvertFrom-Json -ErrorAction Stop
      $hasMp = $false
      if ($json.mcpServers -and $json.mcpServers.PSObject.Properties.Name -contains "mempalace") { $hasMp = $true }
      Write-Host ("MCP cfg: " + $cfg + " | JSON=VALID | has_mempalace=" + $hasMp + " | backup_exists=" + $bakExists)
    } catch {
      Write-Host ("MCP cfg: " + $cfg + " | JSON=INVALID | backup_exists=" + $bakExists)
    }
  }
}

Write-Section "8. RULES, SKILLS, HOOKS & SCRIPTS DEPLOYMENT"
$codexCfg = Join-Path $env:USERPROFILE ".codex\config.toml"
$codexExists = Test-Path -LiteralPath $codexCfg -PathType Leaf
$codexUtf8NoBom = $false
$codexSandbox = "missing or unsupported"
if ($codexExists) {
  try {
    $codexBytes = [IO.File]::ReadAllBytes($codexCfg)
    $codexText = [Text.UTF8Encoding]::new($false, $true).GetString($codexBytes)
    $codexUtf8NoBom = $codexText.Length -eq 0 -or $codexText[0] -ne [char]0xFEFF
    $inWindows = $false
    foreach ($line in ($codexText.TrimStart([char]0xFEFF) -split "\r?\n")) {
      if ($line -match '^\s*\[') {
        $inWindows = $line -cmatch '^\s*\[\s*windows\s*\]\s*(?:#.*)?$'
      } elseif ($inWindows -and $line -cmatch '^\s*sandbox\s*=\s*(["''])(mxc|unelevated|elevated)\1\s*(?:#.*)?$') {
        $codexSandbox = $Matches[2]
        break
      }
    }
  } catch {
    Write-Host "WARN: Cannot read Codex config.toml as UTF-8."
  }
}
Write-Host ("Codex config.toml exists=" + $codexExists + " | utf8_no_bom=" + $codexUtf8NoBom + " | [windows] sandbox=" + $codexSandbox)
if (-not $codexUtf8NoBom -or $codexSandbox -eq "missing or unsupported") {
  Write-Host 'WARN: Check %USERPROFILE%\.codex\config.toml (UTF-8 without BOM). Set sandbox = "mxc" under [windows] to avoid "powershell.exe blocked by policy".'
}

Write-Host ("KitRoot exists: " + (Test-Path $KitRoot))
if (Test-Path $KitRoot) {
  $kitSkillCount = @(Get-ChildItem (Join-Path $KitRoot "skills") -Recurse -Filter "SKILL.md" -ErrorAction SilentlyContinue).Count
  Write-Host ("Kit skills SKILL.md count: " + $kitSkillCount)
  $lifecycleRule = Join-Path $KitRoot "rules\dev-lifecycle.md"
  Write-Host ("Kit dev-lifecycle.md exists: " + (Test-Path $lifecycleRule))
  $pyExec = ""
  if (Test-Path $mpPy) {
    $pyExec = $mpPy
  } else {
    $realPy = @(Get-Command python -All -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source | Where-Object { $_ -notmatch "WindowsApps" })
    if ($realPy.Count -gt 0) { $pyExec = $realPy[0] }
  }
  $uiScript = Join-Path $KitRoot "knowledge\ui-design-kb\scripts\convert-tokens.py"
  if ((Test-Path $uiScript) -and $pyExec) {
    $pyOk = $(& $pyExec -B -m py_compile $uiScript 2>&1 | Out-Null; if ($LASTEXITCODE -eq 0) { "OK" } else { "FAIL" })
    Write-Host ("ui-design convert-tokens.py compile: " + $pyOk)
  }
  $hookScript = Join-Path $KitRoot "hooks\inject-pitfalls.py"
  Write-Host ("Kit inject-pitfalls.py exists: " + (Test-Path $hookScript))
  if ((Test-Path $hookScript) -and $pyExec) {
    $hookCompile = $(& $pyExec -B -m py_compile $hookScript 2>&1 | Out-Null; if ($LASTEXITCODE -eq 0) { "OK" } else { "FAIL" })
    Write-Host ("inject-pitfalls.py compile: " + $hookCompile)
    try {
      $dryOut = (& $pyExec -B $hookScript --dry-run --projects-dir (Join-Path $VaultRoot "01-projects") 2>$null | Out-String).Trim()
      if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($dryOut)) { throw "Exit=$LASTEXITCODE or empty stdout" }
      $null = $dryOut | ConvertFrom-Json -ErrorAction Stop
      Write-Host ("inject-pitfalls.py dry-run (explicit dir): VALID (exit=0, len=" + $dryOut.Length + ")")
    } catch {
      Write-Host ("inject-pitfalls.py dry-run (explicit dir): INVALID (" + $_.Exception.Message + ")")
    }
    try {
      $dryDefaultOut = (& $pyExec -B $hookScript --dry-run 2>$null | Out-String).Trim()
      if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($dryDefaultOut)) { throw "Exit=$LASTEXITCODE or empty stdout" }
      $null = $dryDefaultOut | ConvertFrom-Json -ErrorAction Stop
      Write-Host ("inject-pitfalls.py dry-run (local-config/default): VALID (exit=0, len=" + $dryDefaultOut.Length + ")")
    } catch {
      Write-Host ("inject-pitfalls.py dry-run (local-config/default): INVALID (" + $_.Exception.Message + ")")
    }
  } elseif (Test-Path $hookScript) {
    Write-Host "inject-pitfalls.py check: SKIPPED (no real python found; WindowsApps stub excluded)"
  }

  $guardScript = Join-Path $KitRoot "hooks\guard-delegate.py"
  $guardExists = Test-Path -LiteralPath $guardScript -PathType Leaf
  Write-Host ("Kit guard-delegate.py exists: " + $guardExists)
  if ($guardExists -and $pyExec) {
    # Compile in memory so verification never writes a .pyc in the kit.
    & $pyExec -W error -B -c "import pathlib, sys; p = pathlib.Path(sys.argv[1]); compile(p.read_bytes(), str(p), 'exec')" $guardScript 2>$null
    $guardCompile = if ($LASTEXITCODE -eq 0) { "OK" } else { "FAIL" }
    Write-Host ("guard-delegate.py compile: " + $guardCompile)
    try {
      $guardOut = (& $pyExec -W error -B $guardScript --self-test --force-enforce 2>$null | Out-String).Trim()
      $guardResult = $guardOut | ConvertFrom-Json -ErrorAction Stop
      if ($LASTEXITCODE -ne 0 -or $guardResult.ok -ne $true -or $guardResult.cases.Count -ne 4) {
        throw "Unexpected self-test result"
      }
      Write-Host "guard-delegate.py --self-test: OK (4/4)"
    } catch {
      Write-Host "guard-delegate.py --self-test: FAIL"
    }
  } elseif ($guardExists) {
    Write-Host "guard-delegate.py check: SKIPPED (no real python found)"
  }

  $dispatchScript = Join-Path $KitRoot "scripts\dispatch.py"
  Write-Host ("Kit scripts\dispatch.py exists: " + (Test-Path $dispatchScript))
  if ((Test-Path $dispatchScript) -and $pyExec) {
    $dispCompile = $(& $pyExec -B -m py_compile $dispatchScript 2>&1 | Out-Null; if ($LASTEXITCODE -eq 0) { "OK" } else { "FAIL" })
    Write-Host ("dispatch.py compile: " + $dispCompile)
    try {
      $docOut = (& $pyExec -B $dispatchScript doctor 2>$null | Out-String).Trim()
      if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($docOut)) { throw "Exit=$LASTEXITCODE or empty stdout" }
      $docJson = $docOut | ConvertFrom-Json -ErrorAction Stop
      Write-Host ("dispatch.py doctor: VALID | codex=" + $docJson.codex.resolved + " | deepseek_key=" + $docJson.deepseek.api_key_present + " | agy=" + $docJson.antigravity.resolved)
    } catch {
      Write-Host ("dispatch.py doctor: INVALID (" + $_.Exception.Message + ")")
    }
  }
}

Write-Host "Global rule file checks (path | bytes | backup_exists):"
foreach ($rf in @(
  "$env:USERPROFILE\.claude\CLAUDE.md",
  "$env:USERPROFILE\.gemini\GEMINI.md",
  "$env:USERPROFILE\.gemini\config\GEMINI.md",
  "$env:USERPROFILE\.gemini\config\rules\dev-lifecycle.md",
  "D:\workspace\AGENTS.md",
  "D:\workspace\CLAUDE.md",
  "D:\workspace\GEMINI.md"
)) {
  if (Test-Path $rf) {
    $len = (Get-Item $rf).Length
    $bak = (@(Get-ChildItem ($rf + ".bak*") -ErrorAction SilentlyContinue).Count -gt 0)
    Write-Host ("  " + $rf + " | bytes=" + $len + " | backup=" + $bak)
  }
}

Write-Host "Deployed skills count (must be in tool-loaded dir, not just KitRoot):"
foreach ($sd in @(
  "$env:USERPROFILE\.claude\skills",
  "$env:USERPROFILE\.gemini\skills",
  "$env:USERPROFILE\.gemini\config\skills",
  "$env:USERPROFILE\.gemini\antigravity\skills",
  "D:\workspace\.claude\skills",
  "D:\workspace\.agents\skills"
)) {
  if (Test-Path $sd) {
    $c = @(Get-ChildItem $sd -Recurse -Filter "SKILL.md" -ErrorAction SilentlyContinue).Count
    $hasDev = @("repo-onboard","feature-plan","feature-qa-pr","dev-retro") | Where-Object { Test-Path (Join-Path $sd "$_\SKILL.md") }
    Write-Host ("  " + $sd + " | SKILL.md=" + $c + " | dev_skills=" + $hasDev.Count + "/4")
  }
}

Write-Host "Hooks & local-config checks:"
$hooksCfg = "$env:USERPROFILE\.gemini\config\hooks.json"
if (Test-Path $hooksCfg) {
  $hbak = (@(Get-ChildItem ($hooksCfg + ".bak*") -ErrorAction SilentlyContinue).Count -gt 0)
  $hbytes = [System.IO.File]::ReadAllBytes($hooksCfg)
  $hasBom = ($hbytes.Length -ge 3 -and $hbytes[0] -eq 0xEF -and $hbytes[1] -eq 0xBB -and $hbytes[2] -eq 0xBF)
  try {
    $hraw = Get-Content $hooksCfg -Raw -Encoding UTF8 -ErrorAction Stop
    if ([string]::IsNullOrWhiteSpace($hraw)) { throw "Empty JSON" }
    $hjson = $hraw | ConvertFrom-Json -ErrorAction Stop
    $hasPitfallsHook = ($hraw -match '"SessionStart"' -and $hraw -match 'inject-pitfalls\.py')
    $hasDelegateGuard = $false
    foreach ($definition in $hjson.PSObject.Properties) {
      foreach ($group in $definition.Value.PreToolUse) {
        if ($group.hooks.command -match 'guard-delegate\.py') { $hasDelegateGuard = $true }
      }
    }
    Write-Host ("  " + $hooksCfg + " | JSON=VALID | has_pitfalls_hook=" + $hasPitfallsHook + " | has_delegate_guard=" + $hasDelegateGuard + " | utf8_bom=" + $hasBom + " | backup=" + $hbak)
  } catch {
    Write-Host ("  " + $hooksCfg + " | JSON=INVALID | utf8_bom=" + $hasBom + " | backup=" + $hbak)
  }
} else {
  Write-Host ("  MISSING: " + $hooksCfg)
}

$localCfg = "$env:USERPROFILE\.dev-harness\local-config.json"
if (Test-Path $localCfg) {
  $lbytes = [System.IO.File]::ReadAllBytes($localCfg)
  $lBom = ($lbytes.Length -ge 3 -and $lbytes[0] -eq 0xEF -and $lbytes[1] -eq 0xBB -and $lbytes[2] -eq 0xBF)
  try {
    $lraw = Get-Content $localCfg -Raw -Encoding UTF8 -ErrorAction Stop
    if ([string]::IsNullOrWhiteSpace($lraw)) { throw "Empty JSON" }
    $ljson = $lraw | ConvertFrom-Json -ErrorAction Stop
    $hasVaultCfg = ($null -ne $ljson.vaultRoot -or $null -ne $ljson.vaultProjectsDirs)
    Write-Host ("  " + $localCfg + " | JSON=VALID | has_vault_path=" + $hasVaultCfg + " | utf8_bom=" + $lBom)
  } catch {
    Write-Host ("  " + $localCfg + " | JSON=INVALID | utf8_bom=" + $lBom)
  }
} else {
  Write-Host ("  MISSING: " + $localCfg)
}

Write-Section "9. ISOLATION & SECURITY CHECK (MUST BE CLEAN)"
$workspaceParent = Split-Path $KitRoot -Parent
$hitDirs = @(Get-ChildItem $workspaceParent -Directory -ErrorAction SilentlyContinue | Where-Object { $_.Name -match "^Second-Brain$|-ai-memory$|-obsidian-wiki$" } | Select-Object -ExpandProperty Name)
Write-Host ("Forbidden personal vault dirs in workspace: " + ($(if ($hitDirs.Count -gt 0) { $hitDirs -join ", " } else { "NONE (CLEAN)" })))
$sshDir = "$env:USERPROFILE\.ssh"
if (Test-Path $sshDir) {
  $sshNames = @(Get-ChildItem $sshDir -Name)
  Write-Host ("~/.ssh filenames only (no contents): " + ($(if ($sshNames.Count -gt 0) { $sshNames -join ", " } else { "(empty)" })))
} else {
  Write-Host "~/.ssh: (does not exist)"
}
$gitRemote = (& git -C $KitRoot remote -v 2>$null | Select-Object -First 1)
Write-Host ("KitRoot origin remote: " + ($(if ($gitRemote) { $gitRemote } else { "(ZIP or no remote)" })))

Write-Host ""
Write-Host "=== END OF REPORT (Verify no secrets/internal URLs before sharing) ==="
