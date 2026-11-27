# INERT HISTORICAL SOURCE: device default redacted; do not execute or collect data.
# See recovered-source/README.md and provenance.md for evidence limits.

# Scenario runner: verify -> screenshot -> sample -> re-verify.
#
# Each scenario must prove the target page is on screen BEFORE sampling and
# still there AFTER, because a 0 fps reading taken on a locked screen or a
# native dialog is not target-page evidence.
#
# Usage:
#   powershell -File tools/power-report/run_scenario.ps1 -Name list -Seconds 30
#
# Only navigates when -TapX/-TapY are supplied, so the caller stays in control
# of the exact target coordinates (read from the 1272x2860 uitest bounds).

param(
    [Parameter(Mandatory = $true)][string]$Name,
    [int]$Seconds = 30,
    [string]$Target = '',
    [string]$Package = 'com.azurekiln.qfli.java',
    [int]$TapX = -1,
    [int]$TapY = -1,
    # Text that must appear in the UI dump for the page to count as verified.
    [string[]]$Expect = @()
)

$ErrorActionPreference = 'Stop'
$captures = Join-Path $PSScriptRoot 'captures'
New-Item -ItemType Directory -Force -Path $captures | Out-Null

function Get-LayoutText {
    param([string]$Remote)
    & hdc -t $Target shell uitest dumpLayout -p $Remote 2>&1 | Out-Null
    $local = Join-Path $env:TEMP (Split-Path $Remote -Leaf)
    & hdc -t $Target file recv $Remote $local 2>&1 | Out-Null
    if (-not (Test-Path $local)) { return @() }
    $json = Get-Content -LiteralPath $local -Raw -Encoding UTF8
    $obj = $json | ConvertFrom-Json
    $texts = New-Object System.Collections.Generic.List[string]
    function Walk($node) {
        $a = $node.attributes
        if ($a -and $a.text) { $texts.Add([string]$a.text) }
        if ($node.children) { foreach ($c in $node.children) { Walk $c } }
    }
    Walk $obj
    return $texts
}

function Test-Expected {
    param([string[]]$Texts, [string[]]$Needles)
    if (-not $Needles -or $Needles.Count -eq 0) { return $true }
    foreach ($n in $Needles) {
        if (-not ($Texts | Where-Object { $_ -like "*$n*" })) { return $false }
    }
    return $true
}

function Get-ForegroundOwners {
    # Names of the windows currently on top. `hidumper -w <id>` reports the
    # owning window name; this is how a foreign app taking the foreground is
    # detected before any sampling.
    $dump = & hdc -t $Target shell hidumper -s WindowManagerService -a '-a' 2>&1
    $focus = ($dump | Select-String -Pattern 'Focus window:\s*(\d+)').Matches
    if (-not $focus -or $focus.Count -eq 0) { return @() }
    $id = $focus[0].Groups[1].Value
    $win = & hdc -t $Target shell "hidumper -s WindowManagerService -a '-w $id'" 2>&1
    $name = ($win | Select-String -Pattern 'WindowName\s*:\s*(\S+)').Matches
    if ($name -and $name.Count -gt 0) { return @($name[0].Groups[1].Value) }
    return @()
}

function Assert-OurAppForeground {
    # The app must own the focused window, and the page markers must be present.
    # Both are required: the UI dump alone can be stale, and the window name
    # alone does not prove we are on the intended page.
    $owners = Get-ForegroundOwners
    Write-Output "focused window owners: $($owners -join ',')"
    $ours = $owners | Where-Object { $_ -like 'qfli*' }
    if (-not $ours) {
        Write-Output 'ABORT: qfli is not the focused window - another app or the launcher is on top.'
        Write-Output 'Refusing to sample. Re-launch with aa start before retrying.'
        exit 4
    }
}

Write-Output "=== scenario: $Name ==="

if ($TapX -ge 0 -and $TapY -ge 0) {
    Assert-OurAppForeground
    Write-Output "tap: $TapX,$TapY"
    & hdc -t $Target shell uitest uiInput click $TapX $TapY 2>&1 | Out-Null
    Start-Sleep -Seconds 3
}

$before = Get-LayoutText '/data/local/tmp/rs_before.json'
Assert-OurAppForeground
if (-not (Test-Expected -Texts $before -Needles $Expect)) {
    Write-Output 'ABORT: expected page markers not found before sampling.'
    Write-Output "looked for: $($Expect -join ' | ')"
    Write-Output "found (first 8): $(($before | Select-Object -First 8) -join ' / ')"
    exit 2
}
Write-Output 'page verified BEFORE sampling.'

# Real screenshot of the verified page (device-native 1272x2860).
& hdc -t $Target shell snapshot_display -f "/data/local/tmp/$Name.jpeg" 2>&1 | Out-Null
& hdc -t $Target file recv "/data/local/tmp/$Name.jpeg" (Join-Path $captures "$Name.jpeg") 2>&1 | Out-Null

$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$rawFile = Join-Path $captures "$Name-$stamp.txt"
$raw = & hdc -t $Target shell SP_daemon -N $Seconds -PKG $Package -f -c -p -print 2>&1
$raw | Set-Content -Path $rawFile -Encoding UTF8

$fps = @($raw | Select-String -Pattern '(?m)^order:\d+ fps=(\d+)' -AllMatches |
    ForEach-Object { $_.Matches } | ForEach-Object { [int]$_.Groups[1].Value })
$procCpu = @($raw | Select-String -Pattern 'ProcCpuUsage=([\d.]+)' -AllMatches |
    ForEach-Object { $_.Matches } | ForEach-Object { [double]$_.Groups[1].Value })

Write-Output "samples: fps=$($fps.Count) cpu=$($procCpu.Count)"
if ($fps.Count -gt 0) {
    Write-Output "app fps: min=$(($fps | Measure-Object -Minimum | Select-Object -ExpandProperty Minimum) ) max=$(($fps | Measure-Object -Maximum | Select-Object -ExpandProperty Maximum) ) nonZero=$(@($fps | Where-Object { $_ -ne 0 }).Count)"
}

# Screen must still be on AFTER sampling, else the window was invalid.
$screenOn = (& hdc -t $Target shell 'hidumper -s RenderService -a screen' 2>&1) |
    Select-String -Pattern 'powerStatus=POWER_STATUS_ON' -Quiet
Write-Output "screen still on after sampling: $screenOn"

$after = Get-LayoutText '/data/local/tmp/rs_after.json'
$stillThere = Test-Expected -Texts $after -Needles $Expect
Write-Output "target page still present after sampling: $stillThere"
Write-Output "raw: $rawFile"
