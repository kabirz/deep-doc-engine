param(
    [Parameter(Mandatory=$true)][string]$InFile,
    [Parameter(Mandatory=$true)][string]$OutFile,
    [string]$BrowserPath = ""
)
# ASCII-only: PowerShell 5.1 reads BOM-less scripts as ANSI.
# Chromium-family print via headless --print-to-pdf (Edge or Chrome).
# BrowserPath: optional explicit exe; empty = auto-detect Edge first, then Chrome.
$ErrorActionPreference = "Stop"
if ($BrowserPath -ne "") {
    if (-not (Test-Path $BrowserPath)) { Write-Error "BrowserPath not found: $BrowserPath"; exit 2 }
    $browser = $BrowserPath
} else {
    $cands = @(
        "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe",
        "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe",
        "$env:LOCALAPPDATA\Microsoft\Edge\Application\msedge.exe",
        "$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
        "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe",
        "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    )
    $browser = $cands | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
    if (-not $browser) {
        foreach ($n in @("msedge", "edge", "chrome", "google-chrome", "chromium")) {
            $w = Get-Command $n -ErrorAction SilentlyContinue
            if ($w) { $browser = $w.Source; break }
        }
    }
    if (-not $browser) { Write-Error "No Edge/Chrome found"; exit 2 }
}
if (Test-Path $OutFile) { Remove-Item $OutFile -Force }
$uri = ([System.Uri]((Resolve-Path $InFile).Path)).AbsoluteUri
$args = @("--headless", "--disable-gpu", "--no-pdf-header-footer", "--disable-extensions",
          "--print-to-pdf=$OutFile", $uri)
$p = if ($PSVersionTable.PSVersion.Major -lt 6) {
    # Windows PowerShell 5.1 (Windows only)
    Start-Process -FilePath $browser -ArgumentList $args -PassThru -WindowStyle Hidden
} elseif ($IsWindows) {
    Start-Process -FilePath $browser -ArgumentList $args -PassThru -WindowStyle Hidden
} else {
    # pwsh on Linux/macOS: -WindowStyle is not supported there
    Start-Process -FilePath $browser -ArgumentList $args -PassThru
}
$deadline = (Get-Date).AddSeconds(300)
while (-not (Test-Path $OutFile) -and -not $p.HasExited -and (Get-Date) -lt $deadline) { Start-Sleep -Milliseconds 700 }
if (-not $p.HasExited) { try { $p.WaitForExit(180000) | Out-Null } catch {} }
if (-not (Test-Path $OutFile)) { Write-Error "PDF not generated"; exit 3 }
$size = (Get-Item $OutFile).Length
Write-Output ("OK {0} ({1} bytes) via {2}" -f $OutFile, $size, $browser)
