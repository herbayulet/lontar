# Lontar installer for Windows (PowerShell 5+). No git required.
#
#   irm https://raw.githubusercontent.com/herbayulet/lontar/main/install.ps1 | iex
#   .\install.ps1 -Client claude
#   .\install.ps1 -Local .
#
# Butuh Python 3.10+. Kalau tidak mau pasang Python, pakai lontar-windows.exe
# dari halaman Releases. Data tetap di %USERPROFILE%\.agent-harness.
param(
  [ValidateSet("opencode", "claude", "claude-code", "cursor", "gemini", "none")][string]$Client = "opencode",
  [string]$Version = "main",
  [string]$Dest = "$env:LOCALAPPDATA\Lontar",
  [string]$Local = "",
  [switch]$AddPath
)

$ErrorActionPreference = "Stop"
$Repo = "herbayulet/lontar"

function Find-Python {
  $candidates = @($env:LONTAR_PYTHON, "py", "python", "python3") | Where-Object { $_ }
  foreach ($c in $candidates) {
    try {
      $args = if ($c -eq "py") { @("-3", "-c", "import sys; raise SystemExit(0 if sys.version_info >= (3,10) else 1)") }
              else { @("-c", "import sys; raise SystemExit(0 if sys.version_info >= (3,10) else 1)") }
      & $c @args 2>$null
      if ($LASTEXITCODE -eq 0) { return $c }
    } catch { }
  }
  return $null
}

$Python = Find-Python
if (-not $Python) {
  Write-Host "Lontar butuh Python 3.10+." -ForegroundColor Yellow
  Write-Host "Pasang dari https://www.python.org/downloads/ , atau pakai lontar-windows.exe dari Releases."
  exit 1
}

$tmp = Join-Path $env:TEMP ("lontar-" + [guid]::NewGuid().ToString("n"))
New-Item -ItemType Directory -Path $tmp | Out-Null
try {
  if ($Local) {
    $src = (Resolve-Path $Local).Path
  } else {
    $url = if ($Version.StartsWith("v")) { "https://codeload.github.com/$Repo/zip/refs/tags/$Version" }
           else { "https://codeload.github.com/$Repo/zip/refs/heads/$Version" }
    $zip = Join-Path $tmp "lontar.zip"
    Write-Host "mengunduh $url"
    Invoke-WebRequest -Uri $url -OutFile $zip -UseBasicParsing
    Expand-Archive -Path $zip -DestinationPath (Join-Path $tmp "out") -Force
    $src = (Get-ChildItem (Join-Path $tmp "out") -Directory | Select-Object -First 1).FullName
  }

  New-Item -ItemType Directory -Path $Dest -Force | Out-Null
  foreach ($item in @("src", "docs", "assets", "integrations", "README.md", "README.id.md", "LICENSE", "package.json")) {
    $from = Join-Path $src $item
    if (Test-Path $from) { Copy-Item $from (Join-Path $Dest $item) -Recurse -Force }
  }
  Set-Content -Path (Join-Path $Dest "VERSION") -Value $Version -Encoding ascii

  $cmd = Join-Path $Dest "lontar.cmd"
  $pythonCmd = if ($Python -eq "py") { 'py -3' } else { $Python }
  Set-Content -Path $cmd -Encoding ascii -Value @(
    "@echo off",
    "`"$pythonCmd`" `"%~dp0src\lontar.py`" %*"
  )

  if ($AddPath) {
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    if ($userPath -notlike "*$Dest*") {
      [Environment]::SetEnvironmentVariable("Path", "$userPath;$Dest", "User")
      Write-Host "PATH user ditambah: $Dest (buka terminal baru)" -ForegroundColor Green
    }
  }

  Write-Host "terpasang di $Dest" -ForegroundColor Green
  Write-Host "perintah: $cmd"

  switch ($Client) {
    "claude"      { & $cmd install --claude }
    "claude-code" { & $cmd install --claude-code }
    "cursor"      { & $cmd install --cursor }
    "gemini"      { & $cmd install --gemini }
    "opencode"    { & $cmd install --opencode }
    "none"        { }
  }
} finally {
  Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
}
