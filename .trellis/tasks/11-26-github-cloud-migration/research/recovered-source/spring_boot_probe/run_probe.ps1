$ErrorActionPreference = 'Stop'
$dir = '<historical-spring-probe-root>'
$cp = (Get-Content (Join-Path $dir 'classpath.txt') -Raw).Trim()
$full = (Join-Path $dir 'out') + ';' + $cp
$stdout = Join-Path $dir 'run.stdout.txt'
$stderr = Join-Path $dir 'run.stderr.txt'
if (Test-Path $stdout) { Remove-Item $stdout }
if (Test-Path $stderr) { Remove-Item $stderr }

$java = '<historical-jdk-executable>'
$sw = [System.Diagnostics.Stopwatch]::StartNew()
$p = Start-Process -FilePath $java -ArgumentList @(
  '-Dfile.encoding=UTF-8', '-Dstdout.encoding=UTF-8', '-Dstderr.encoding=UTF-8',
  '-classpath', $full, 'probe.ProbeApplication'
) -WorkingDirectory $dir -NoNewWindow -PassThru `
  -RedirectStandardOutput $stdout -RedirectStandardError $stderr

$port = $null
$deadline = (Get-Date).AddSeconds(120)
while ((Get-Date) -lt $deadline) {
  Start-Sleep -Milliseconds 250
  if (Test-Path $stdout) {
    $text = Get-Content $stdout -Raw -ErrorAction SilentlyContinue
    if ($text -match 'PROBE_READY port=(\d+)') { $port = $Matches[1]; break }
  }
  if ($p.HasExited) { break }
}
$sw.Stop()

if (-not $port) {
  Write-Host "FAILED: no PROBE_READY within $([math]::Round($sw.Elapsed.TotalSeconds,1))s"
  Write-Host '--- stdout ---'; Get-Content $stdout -ErrorAction SilentlyContinue | Select-Object -Last 40
  Write-Host '--- stderr ---'; Get-Content $stderr -ErrorAction SilentlyContinue | Select-Object -Last 40
  if (-not $p.HasExited) { $p.Kill() }
  exit 1
}

Write-Host "READY port=$port in $([math]::Round($sw.Elapsed.TotalSeconds,2))s"

$status = $null; $body = $null
try {
  $r = Invoke-WebRequest -Uri "http://127.0.0.1:$port/" -UseBasicParsing -TimeoutSec 30
  $status = $r.StatusCode; $body = $r.Content
} catch { Write-Host "HTTP FAILED: $($_.Exception.Message)" }

Write-Host "HTTP status=$status body=$body"

Write-Host '--- server log tail ---'
Get-Content $stdout | Select-String -Pattern 'Tomcat started|Started ProbeApplication|Tomcat initialized' | ForEach-Object { $_.Line.Trim() }

$p.Kill()
$p.WaitForExit(10000) | Out-Null
Write-Host "process stopped, HasExited=$($p.HasExited)"
