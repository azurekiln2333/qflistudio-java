# INERT HISTORICAL SOURCE: device default redacted; do not execute or collect data.
# See recovered-source/README.md and provenance.md for evidence limits.

# Scenario 3: tap Copy, wait for the snackbar to dismiss, then sample.
#
# The copy control was identified by OBSERVED EFFECT, not by button index: on
# this build, clicking (778,689) raises the copy-confirmation snackbar,
# while (610,689) runs the program and prints inline output. An earlier
# run clicked 610, was actually a Run, and was discarded as invalid.
# (610,689) runs the program and prints inline output. An earlier run clicked
# 610 and was therefore a Run, discarded as invalid.
#
# The snackbar is a transient animation; sampling while it is on screen would
# measure the animation, not the post-snackbar idle state the scenario targets.
# So this script taps Copy, waits for the snackbar to appear, waits for it to
# go, and only then runs the 30 s capture.

param(
    [string]$Target = '',
    [string]$Package = 'com.azurekiln.qfli.java',
    [int]$CopyX = 778,
    [int]$CopyY = 689,
    [int]$Seconds = 30
)

$ErrorActionPreference = 'Stop'
$captures = Join-Path $PSScriptRoot 'captures'
New-Item -ItemType Directory -Force -Path $captures | Out-Null

function Get-Texts {
    param([string]$Remote)
    & hdc -t $Target shell uitest dumpLayout -p $Remote 2>&1 | Out-Null
    $local = Join-Path $env:TEMP (Split-Path $Remote -Leaf)
    & hdc -t $Target file recv $Remote $local 2>&1 | Out-Null
    if (-not (Test-Path $local)) { return @() }
    $obj = Get-Content -LiteralPath $local -Raw -Encoding UTF8 | ConvertFrom-Json
    $out = New-Object System.Collections.Generic.List[string]
    function Walk($n) {
        if ($n.attributes -and $n.attributes.text) { $out.Add([string]$n.attributes.text) }
        if ($n.children) { foreach ($c in $n.children) { Walk $c } }
    }
    Walk $obj
    return $out
}

Write-Output "=== scenario: copy + snackbar settles ==="
Write-Output "tap copy at $CopyX,$CopyY"
& hdc -t $Target shell uitest uiInput click $CopyX $CopyY 2>&1 | Out-Null

# Snackbar text = the copy confirmation. Built from code points so this
# file stays ASCII-clean; a literal here was mangled by console encoding.
$snackbarText = ([char]0x793A + [char]0x4F8B + [char]0x4EE3 + [char]0x7801 + [char]0x5DF2 + [char]0x590D + [char]0x5236)

# Wait for the snackbar to appear (bounded, no infinite loop).
$seenSnackbar = $false
for ($i = 0; $i -lt 20; $i++) {
    Start-Sleep -Milliseconds 300
    $t = Get-Texts '/data/local/tmp/c_probe.json'
    if ($t | Where-Object { $_ -like "*$snackbarText*" }) { $seenSnackbar = $true; break }
}
Write-Output "snackbar observed ('$snackbarText'): $seenSnackbar"
if (-not $seenSnackbar) {
    Write-Output 'ABORT: the copy confirmation never appeared - not a copy action; nothing sampled.'
    exit 3
}

# Wait for it to disappear (bounded).
$cleared = $false
for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Milliseconds 400
    $t = Get-Texts '/data/local/tmp/c_probe2.json'
    if (-not ($t | Where-Object { $_ -like "*$snackbarText*" })) { $cleared = $true; break }
}
Write-Output "snackbar dismissed before sampling: $cleared"

& hdc -t $Target shell snapshot_display -f '/data/local/tmp/copy.jpeg' 2>&1 | Out-Null
& hdc -t $Target file recv '/data/local/tmp/copy.jpeg' (Join-Path $captures 'copy.jpeg') 2>&1 | Out-Null

$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$rawFile = Join-Path $captures "copy-$stamp.txt"
$raw = & hdc -t $Target shell SP_daemon -N $Seconds -PKG $Package -f -c -p -print 2>&1
$raw | Set-Content -Path $rawFile -Encoding UTF8

$fps = @($raw | Select-String -Pattern '(?m)^order:\d+ fps=(\d+)' -AllMatches |
    ForEach-Object { $_.Matches } | ForEach-Object { [int]$_.Groups[1].Value })
Write-Output "samples: fps=$($fps.Count)"
if ($fps.Count -gt 0) {
    Write-Output "app fps: min=$(($fps | Measure-Object -Minimum).Minimum) max=$(($fps | Measure-Object -Maximum).Maximum) nonZero=$(@($fps | Where-Object { $_ -ne 0 }).Count)"
}
$screenOn = (& hdc -t $Target shell 'hidumper -s RenderService -a screen' 2>&1) |
    Select-String -Pattern 'powerStatus=POWER_STATUS_ON' -Quiet
Write-Output "screen still on after sampling: $screenOn"
Write-Output "raw: $rawFile"
