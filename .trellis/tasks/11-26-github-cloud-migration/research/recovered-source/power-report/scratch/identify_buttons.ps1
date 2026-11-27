# INERT HISTORICAL SOURCE: device default redacted; do not execute or collect data.
# See recovered-source/README.md and provenance.md for evidence limits.

# Identify the detail-page icon buttons objectively.
#
# The four icon buttons carry no text/description in the uitest dump, so they
# cannot be told apart by index (doing so misidentified Run as Copy). This
# script probes each candidate and classifies it by its OBSERVED EFFECT:
#
#   * a button that produces inline program output  -> Run
#   * a button that only transiently changes the tree -> Copy (snackbar)
#
# It then prints the mapping so the copy scenario can target a verified control.

param(
    [string]$Target = '',
    [string]$Package = 'com.azurekiln.qfli.java'
)

$ErrorActionPreference = 'Stop'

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

# Re-enter the detail page from the list so each probe starts clean.
& hdc -t $Target shell uitest uiInput click 636 658 2>&1 | Out-Null
Start-Sleep -Seconds 3

$baseline = Get-Texts '/data/local/tmp/ib_base.json'
Write-Output "baseline texts: $($baseline.Count)"
Write-Output "baseline has program output ('Hello, Java!' alone): $(($baseline | Where-Object { $_ -eq 'Hello, Java!' }).Count)"

# Candidate buttons along the code-box toolbar (x centres), y = 689.
foreach ($x in 610, 778, 946, 1114) {
    $before = Get-Texts '/data/local/tmp/ib_b.json'
    & hdc -t $Target shell uitest uiInput click $x 689 2>&1 | Out-Null
    Start-Sleep -Seconds 2
    $after = Get-Texts '/data/local/tmp/ib_a.json'

    $new = @($after | Where-Object { $before -notcontains $_ })
    # Inline program output appears as its own TextInput node with the text of
    # the expected output; a snackbar shows the copy confirmation.
    $producedOutput = @($new | Where-Object { $_ -eq 'Hello, Java!' }).Count -gt 0
    $sawCopied = @($new | Where-Object { $_ -like '*已复制*' }).Count -gt 0

    $kind = 'unknown'
    if ($sawCopied) { $kind = 'COPY (snackbar)' }
    elseif ($producedOutput) { $kind = 'RUN (inline output)' }
    Write-Output "x=$x => $kind   newTexts=$($new.Count)"
    if ($new.Count -gt 0) {
        Write-Output ("    new: " + (($new | Select-Object -First 3) -join ' | '))
    }

    # Reset to the list then back to the detail for the next probe.
    & hdc -t $Target shell uitest uiInput keyEvent Back 2>&1 | Out-Null
    Start-Sleep -Seconds 2
    & hdc -t $Target shell uitest uiInput click 636 658 2>&1 | Out-Null
    Start-Sleep -Seconds 3
}
