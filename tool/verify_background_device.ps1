<#
.SYNOPSIS
    Verifies one background interop run on a real device.

.DESCRIPTION
    Drives the real user path: Studio menu, background entry, log capture, assertions.

    This helper checks the UIAbility transport, which creates a window.
    It does not verify a windowless service. Current policy prohibits running
    it on the migration workstation. A future run needs an explicitly
    authorized GitHub-hosted device route. Assertions include:

      - the receiver's window holds the focus for a bounded time (<= 2000 ms);
      - the focus returns to Studio, not to the launcher;
      - the run ends with done and exit 0;
      - the process is not killed by the system (kill reason is our own exit);
      - the program output reaches Studio's terminal.

    The device keyguard blocks every launch (10106102). This script never unlocks
    the device and never enters credentials. It reports the blocker instead.

.PARAMETER Device
    Explicit hdc target. Never publish the target or raw device captures.

.PARAMETER Hdc
    Path to hdc.exe.

.PARAMETER Seconds
    How long the run is observed. The fixture program sleeps 38 seconds.

.EXAMPLE
    pwsh -File tool/verify_background_device.ps1 -Device $env:QFLI_DEVICE -Hdc $env:QFLI_HDC
#>
[CmdletBinding()]
param(
  [Parameter(Mandatory = $true)][string]$Device,
  [Parameter(Mandatory = $true)][string]$Hdc,
  [int]$Seconds = 75,
  [int]$MaxFocusMs = 2000,
  [string]$OutDirectory = "$PSScriptRoot/../output/device-bg"
)

$ErrorActionPreference = 'Stop'
$studioBundle = 'com.azurekiln.qflistudio'
$javaBundle = 'com.azurekiln.qfli.java'
$menuText = '后台运行（实验）'
$failures = [System.Collections.Generic.List[string]]::new()

function Invoke-Hdc {
  param([string[]]$Arguments)
  $output = & $Hdc -t $Device @Arguments 2>&1
  return ($output | Out-String)
}

function Save-Layout {
  param([string]$Name)
  $remote = "/data/local/tmp/$Name.json"
  & $Hdc -t $Device shell "uitest dumpLayout -p $remote -b $studioBundle" | Out-Null
  $local = Join-Path $OutDirectory "$Name.json"
  & $Hdc -t $Device file recv $remote $local | Out-Null
  return $local
}

function Find-Bounds {
  param([string]$LayoutPath, [string]$Text)
  $layout = Get-Content $LayoutPath -Raw | ConvertFrom-Json
  $queue = [System.Collections.Generic.Queue[object]]::new()
  $queue.Enqueue($layout)
  while ($queue.Count -gt 0) {
    $node = $queue.Dequeue()
    if ($null -eq $node) { continue }
    if ($node.attributes.text -eq $Text) { return [string]$node.attributes.bounds }
    foreach ($child in $node.children) { $queue.Enqueue($child) }
  }
  return $null
}

function Get-LayoutTexts {
  param([string]$LayoutPath)
  $layout = Get-Content $LayoutPath -Raw | ConvertFrom-Json
  $texts = [System.Collections.Generic.List[string]]::new()
  $queue = [System.Collections.Generic.Queue[object]]::new()
  $queue.Enqueue($layout)
  while ($queue.Count -gt 0) {
    $node = $queue.Dequeue()
    if ($null -eq $node) { continue }
    if ($node.attributes.text) { $texts.Add([string]$node.attributes.text) }
    foreach ($child in $node.children) { $queue.Enqueue($child) }
  }
  return $texts
}

New-Item -ItemType Directory -Force -Path $OutDirectory | Out-Null

# A locked device refuses every launch with 10106102. The lock state is read
# from the screen lock service, so no ability is started to find out.
$lockState = Invoke-Hdc @('shell', 'hidumper -s ScreenlockService -a -all')
if ($lockState -match 'deviceLocked\s+true') {
  Write-Host 'BLOCKED: the device keyguard is locked, so every launch returns 10106102.' -ForegroundColor Yellow
  Write-Host 'Unlock the device, then run this script again. Nothing was changed.' -ForegroundColor Yellow
  exit 3
}

Invoke-Hdc @('shell', 'hilog -r') | Out-Null
$stream = Join-Path $OutDirectory 'run.log'
$job = Start-Job -ScriptBlock {
  param($h, $t, $p, $s)
  & $h -t $t shell "timeout $s hilog" 2>&1 | Out-File -Encoding utf8 $p
} -ArgumentList $Hdc, $Device, $stream, $Seconds
Start-Sleep -Milliseconds 800

# Foreground Studio and open the editor menu.
Invoke-Hdc @('shell', "aa start -b $studioBundle -a EntryAbility") | Out-Null
Start-Sleep -Seconds 4
# The editor app bar carries no text, so the overflow button is a fixed point.
& $Hdc -t $Device shell 'uitest uiInput click 1170 255' | Out-Null
Start-Sleep -Milliseconds 900
$layout = Save-Layout 'menu'
$bounds = Find-Bounds $layout $menuText
if ($null -eq $bounds) {
  Write-Host "FAIL: the menu entry '$menuText' was not found. Is a project open?" -ForegroundColor Red
  exit 1
}
if ($bounds -match '\[(\d+),(\d+)\]\[(\d+),(\d+)\]') {
  $x = [int]((([int]$matches[1]) + ([int]$matches[3])) / 2)
  $y = [int]((([int]$matches[2]) + ([int]$matches[4])) / 2)
} else {
  Write-Host "FAIL: unreadable bounds '$bounds'" -ForegroundColor Red
  exit 1
}
& $Hdc -t $Device shell "uitest uiInput click $x $y" | Out-Null

Receive-Job $job -Wait | Out-Null
Remove-Job $job
$log = Get-Content $stream

# 1. This helper verifies only the implemented UIAbility transport.
if (-not ($log | Select-String -SimpleMatch 'QFLI_BG_LIFECYCLE onCreate')) {
  $failures.Add('the receiver never started')
}

# 2. Focus must return to Studio, and the receiver may only hold it briefly.
$receiverFocus = $log | Select-String -Pattern 'NotifyFocusStatus: name: com\.azurekiln\.qfli\.java.*isFocused: 1'
$studioBack = $log | Select-String -Pattern 'NotifyFocusStatus: name: com\.azurekiln\.qflistudio.*isFocused: 1'
$desktopAfter = $log | Select-String -Pattern 'NotifyFocusStatus: name: SCBDesktop8.*isFocused: 1'
if (-not $receiverFocus) { $failures.Add('the receiver never took focus, so the window path did not run') }
if (-not $studioBack) { $failures.Add('Studio never regained focus after the run') }
if ($receiverFocus -and $studioBack) {
  $focusStart = [datetime]::ParseExact(($receiverFocus[-1].Line -split ' ')[1], 'HH:mm:ss.fff', $null)
  $focusEnd = [datetime]::ParseExact(($studioBack[-1].Line -split ' ')[1], 'HH:mm:ss.fff', $null)
  if ($focusEnd -lt $focusStart) { $focusEnd = $focusEnd.AddDays(1) }
  $held = ($focusEnd - $focusStart).TotalMilliseconds
  Write-Host "receiver held focus for $([int]$held) ms"
  if ($held -gt $MaxFocusMs) { $failures.Add("the receiver held focus for $([int]$held) ms, over the $MaxFocusMs ms bound") }
}
# The launcher is only acceptable as a transient hand-off, never as where the
# user is left: the last focus record must belong to Studio.
$lastFocus = $log | Select-String -Pattern 'NotifyFocusStatus: name: (\S+).*isFocused: 1' | Select-Object -Last 1
if ($lastFocus -and $lastFocus.Line -notmatch 'com\.azurekiln\.qflistudio') {
  $failures.Add('the run left the user outside Studio')
}

# 3. The allowance must be granted, and it must be what keeps the process alive.
if (-not ($log | Select-String -Pattern 'QFLI_BG_ALLOWANCE ok')) {
  $failures.Add('no transient allowance was granted')
}
if (-not ($log | Select-String -Pattern 'has transient|ERR_HAS_TRANSIENT_TASK')) {
  $failures.Add('the resource scheduler never saw the transient task')
}

# 4. The process must end because we ended it, not because the system took it.
$kill = $log | Select-String -Pattern 'PROCESS_KILL.*qfli\.java.*Kill Reason:([^,]+)'
if ($kill) {
  $reason = $kill[-1].Line -replace '.*Kill Reason:([^,]+).*', '$1'
  if ($reason.Trim() -ne 'app exit') { $failures.Add("the process was killed by the system: $reason") }
}

# 5. The result must come back: done, exit 0, and the program's own output.
$terminal = $log | Select-String -Pattern 'QFLI_BACKGROUND terminal kind=(\w+) exit=(\d+)'
if (-not $terminal) { $failures.Add('no terminal event reached Studio') }
else {
  $last = $terminal[-1].Line
  if ($last -notmatch 'kind=done exit=0') { $failures.Add("the run did not finish cleanly: $last") }
}
$after = Save-Layout 'after'
$texts = Get-LayoutTexts $after
if (-not ($texts | Where-Object { $_ -match 'BG_START' })) { $failures.Add('program stdout did not reach Studio') }
if (-not ($texts | Where-Object { $_ -eq '运行完成' })) { $failures.Add('Studio did not report a completed run') }

$evidence = Join-Path $OutDirectory 'evidence.md'
$summary = @(
  '# Device background run evidence',
  '',
  "- captured: $((Get-Date).ToString('yyyy-MM-dd HH:mm:ss'))",
  '- device: explicit target supplied (redacted)',
  '- log: private capture retained outside published evidence',
  "- log lines: $($log.Count)",
  '',
  '## Assertions',
  ''
)
if ($failures.Count -eq 0) {
  $summary += '- PASS: bounded focus, focus returned to Studio, allowance held, own exit, done exit 0, stdout delivered.'
  $summary | Set-Content -Encoding utf8 $evidence
  Write-Host 'PASS: background run completes with done exit 0 and the user stays in Studio.' -ForegroundColor Green
  exit 0
}
foreach ($failure in $failures) { $summary += "- FAIL: $failure" }
$summary | Set-Content -Encoding utf8 $evidence
foreach ($failure in $failures) { Write-Host "FAIL: $failure" -ForegroundColor Red }
exit 1
