# Requires PowerShell 7.2+. Reads artifacts only; does not execute or train an agent.
[CmdletBinding()]
param(
    [string]$Repository = (Split-Path $PSScriptRoot -Parent),
    [string]$HistoricalSource = '',
    [Parameter(Mandatory)][string]$Out
)
$ErrorActionPreference = 'Stop'
$culture = [Globalization.CultureInfo]::InvariantCulture
$utf8 = [Text.UTF8Encoding]::new($false)
$repo = [IO.Path]::GetFullPath($Repository)
$outPath = [IO.Path]::GetFullPath($Out)
if (Test-Path -LiteralPath $outPath) { throw 'Output already exists; use a new directory.' }
$provenance = Get-Content -LiteralPath (Join-Path $repo 'experiments/audits/2026-11-29-version-reconciliation/provenance.json') -Raw -Encoding utf8 | ConvertFrom-Json
$hashes = [Collections.Generic.List[object]]::new()
function Assert-Check($Condition, [string]$Message) {
    if (-not $Condition) { throw $Message }
}
function Num($Value) { [double]::Parse([string]$Value, $culture) }
function Sum-Field($Rows, [string]$Field) {
    $total = 0.0
    foreach ($row in $Rows) { $total += Num $row.$Field }
    $total
}
function Hash-Bytes([byte[]]$Bytes, [string]$Label, [string]$Expected) {
    $header = $utf8.GetBytes("blob $($Bytes.Length)`0")
    $actual = [Convert]::ToHexString([Security.Cryptography.SHA1]::HashData([byte[]]($header + $Bytes))).ToLowerInvariant()
    Assert-Check ($actual -ceq $Expected) "Git blob mismatch: $Label"
    $hashes.Add([ordered]@{path=$Label;bytes=$Bytes.Length;git_blob_sha1=$actual;sha256=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($Bytes)).ToLowerInvariant()})
}
function Read-Historical([string]$Relative) {
    if ($HistoricalSource) {
        return [IO.File]::ReadAllBytes((Join-Path $HistoricalSource $Relative))
    }
    $psi = [Diagnostics.ProcessStartInfo]::new('git')
    $psi.WorkingDirectory = $repo
    $psi.UseShellExecute = $false
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $psi.StandardOutputEncoding = $utf8
    $psi.ArgumentList.Add('show')
    $psi.ArgumentList.Add("$($provenance.versions.v010.commit):$Relative")
    $process = [Diagnostics.Process]::Start($psi)
    $body = $process.StandardOutput.ReadToEnd()
    $errorText = $process.StandardError.ReadToEnd()
    $process.WaitForExit()
    Assert-Check ($process.ExitCode -eq 0) "Cannot read historical source: $errorText"
    return $utf8.GetBytes($body)
}
foreach ($entry in $provenance.artifacts) {
    $bytes = [IO.File]::ReadAllBytes((Join-Path $repo $entry.path))
    Hash-Bytes $bytes $entry.path $entry.git_blob_sha1
}
foreach ($entry in $provenance.historical_source) {
    $bytes = Read-Historical $entry.path
    Hash-Bytes $bytes ("v010:" + $entry.path) $entry.git_blob_sha1
}
$runs = [ordered]@{}
$raw = @{}
foreach ($version in @('v010','v011')) {
    $record = $provenance.versions.$version
    $base = Join-Path $repo $record.results_path
    $config = Get-Content -LiteralPath (Join-Path $base 'config.json') -Raw -Encoding utf8 | ConvertFrom-Json
    Assert-Check (($config.seeds -join ',') -ceq ((0..19) -join ',')) 'Unexpected seeds'
    Assert-Check ($config.per_task_budget -eq 1800 -and $config.per_probe_budget -eq 650 -and $config.tasks_per_arm_seed -eq 40 -and $config.probe_count -eq 12) 'Unexpected pilot configuration'
    foreach ($name in @('core.py','experiment.py')) {
        $label = if ($version -eq 'v010') { "v010:tdsi/$name" } else { "core/tdsi/$name" }
        $hash = @($hashes | Where-Object path -CEQ $label)
        Assert-Check ($hash.Count -eq 1 -and $hash[0].sha256 -ceq $config.code_sha256.$name) "Code/config mismatch: $version/$name"
    }
    $rows = @(Import-Csv -LiteralPath (Join-Path $base 'tasks.csv') -Encoding utf8)
    $checks = @(Import-Csv -LiteralPath (Join-Path $base 'checkpoints.csv') -Encoding utf8)
    $summaries = @(Import-Csv -LiteralPath (Join-Path $base 'summary.csv') -Encoding utf8)
    $paired = @(Import-Csv -LiteralPath (Join-Path $base 'paired_D_C.csv') -Encoding utf8)
    $states = @(Get-Content -LiteralPath (Join-Path $base 'states.json') -Raw -Encoding utf8 | ConvertFrom-Json)
    $stdout = @(Get-Content -LiteralPath (Join-Path $base 'stdout.json') -Raw -Encoding utf8 | ConvertFrom-Json)
    $timing = @(Import-Csv -LiteralPath (Join-Path $base 'timing.csv') -Encoding utf8)
    $events = @(Get-Content -LiteralPath (Join-Path $base 'events.jsonl') -Encoding utf8 | ForEach-Object { $_ | ConvertFrom-Json })
    Assert-Check ($rows.Count -eq 3200 -and $checks.Count -eq 320 -and $states.Count -eq 80 -and $paired.Count -eq 20 -and $timing.Count -eq 80 -and $summaries.Count -eq 4 -and $stdout.Count -eq 4) 'Unexpected artifact counts'
    $unique = @($rows | Group-Object seed,arm,task)
    Assert-Check ($unique.Count -eq 3200 -and @($unique | Where-Object Count -NE 1).Count -eq 0) 'Duplicate task keys'
    foreach ($row in $rows) {
        $details = $row.work_detail | ConvertFrom-Json
        $sum = 0.0
        foreach ($property in $details.PSObject.Properties) { $sum += Num $property.Value }
        Assert-Check ($sum -eq (Num $row.work) -and $sum -le $config.per_task_budget -and $sum -ge 0) 'Task cost mismatch or cap violation'
        Assert-Check ($row.solved -in @('0','1') -and $row.selected -in @('0','1') -and (Num $row.solved) -le (Num $row.selected)) 'Invalid outcome'
    }
    $arms = [ordered]@{}
    foreach ($arm in @('A','B','C','D')) {
        $ar = @($rows | Where-Object arm -CEQ $arm)
        $ac = @($checks | Where-Object arm -CEQ $arm)
        $summary = @($summaries | Where-Object arm -CEQ $arm)
        Assert-Check ($ar.Count -eq 800 -and $ac.Count -eq 80 -and $summary.Count -eq 1) 'Arm counts mismatch'
        $stages = [ordered]@{}
        foreach ($phase in @('stable','novel','drift')) {
            $pr = @($ar | Where-Object phase -CEQ $phase)
            $expected = if ($phase -eq 'novel') {160} else {320}
            Assert-Check ($pr.Count -eq $expected) 'Phase count mismatch'
            $stages[$phase] = [int](Sum-Field $pr 'solved')
            Assert-Check ([math]::Abs(($stages[$phase] / $expected) - (Num $summary[0].($phase + '_accuracy'))) -lt 1e-10) 'Phase summary mismatch'
        }
        $final = @($ac | Where-Object checkpoint -CEQ 'drift')
        $totalWork = Sum-Field $ar 'work'
        Assert-Check ((Sum-Field $ar 'solved') -eq (Num $summary[0].solved)) 'Solved summary mismatch'
        Assert-Check ($totalWork -eq (Sum-Field $final 'growth_work')) 'Cumulative checkpoint cost mismatch'
        Assert-Check ([math]::Abs($totalWork/20 - (Num $summary[0].mean_growth_work)) -lt 1e-8) 'Mean cost mismatch'
        foreach ($label in @('initial','stable','novel','drift')) {
            $probes = @($ac | Where-Object checkpoint -CEQ $label)
            $field = if ($label -eq 'drift') {'final_probe'} else {$label + '_probe'}
            Assert-Check ([math]::Abs((Sum-Field $probes 'wins')/20 - (Num $summary[0].$field)) -lt 1e-10) 'Probe summary mismatch'
        }
        Assert-Check ([math]::Abs((Sum-Field $final 'nodes')/20 - (Num $summary[0].mean_final_nodes)) -lt 1e-10) 'Node summary mismatch'
        $growth = 0.0
        foreach ($seedId in 0..19) {
            $initial = @($ac | Where-Object { $_.seed -eq [string]$seedId -and $_.checkpoint -eq 'initial' })[0]
            $endpoint = if ($version -eq 'v010') {'drift'} else {'novel'}
            $end = @($ac | Where-Object { $_.seed -eq [string]$seedId -and $_.checkpoint -eq $endpoint })[0]
            $growth += ((Num $end.wins) - (Num $initial.wins))*1000/[math]::Max((Num $end.growth_work),1)
        }
        $growthField = if ($version -eq 'v010') {'growth_efficiency_per_1000_work'} else {'predrift_growth_efficiency_per_1000_work'}
        Assert-Check ([math]::Abs($growth/20 - (Num $summary[0].$growthField)) -lt 1e-10) 'Growth statistic mismatch'
        foreach ($property in $summary[0].PSObject.Properties) {
            $standard = @($stdout | Where-Object arm -CEQ $arm)[0].($property.Name)
            if ($property.Name -eq 'arm') { Assert-Check ($standard -ceq $property.Value) 'Stdout arm mismatch' }
            else { Assert-Check ([math]::Abs((Num $standard) - (Num $property.Value)) -lt 1e-8) 'Stdout/CSV mismatch' }
        }
        $arms[$arm] = [ordered]@{solved=[int](Sum-Field $ar 'solved');tasks=800;phase_solved=$stages;mean_cumulative_work=$totalWork/20;mean_final_probe=(Sum-Field $final 'wins')/20;selected_but_hidden_failed=@($ar | Where-Object { $_.selected -eq '1' -and $_.solved -eq '0' }).Count}
    }
    foreach ($seed in 0..19) {
        $pattern = @($rows | Where-Object { $_.seed -eq [string]$seed -and $_.arm -eq 'A' } | Sort-Object { [int]$_.task } | ForEach-Object { "$($_.phase):$($_.target_id)" }) -join '|'
        foreach ($arm in @('A','B','C','D')) {
            $sr = @($rows | Where-Object { $_.seed -eq [string]$seed -and $_.arm -eq $arm } | Sort-Object { [int]$_.task })
            $sc = @($checks | Where-Object { $_.seed -eq [string]$seed -and $_.arm -eq $arm })
            Assert-Check ($sr.Count -eq 40 -and $sc.Count -eq 4) 'Paired seed count mismatch'
            Assert-Check ((($sr | ForEach-Object { "$($_.phase):$($_.target_id)" }) -join '|') -ceq $pattern) 'Unpaired task schedule'
            foreach ($label in @('initial','stable','novel','drift')) {
                $cp = @($sc | Where-Object checkpoint -CEQ $label)
                $eligible = switch ($label) { initial { @() }; stable { @($sr | Where-Object phase -EQ 'stable') }; novel { @($sr | Where-Object phase -NE 'drift') }; drift { $sr } }
                Assert-Check ($cp.Count -eq 1 -and (Num $cp[0].growth_work) -eq (Sum-Field $eligible 'work')) 'Intermediate cost mismatch'
            }
        }
        $pair = @($paired | Where-Object seed -EQ $seed)
        Assert-Check ($pair.Count -eq 1) 'Missing paired record'
        $cr = @($rows | Where-Object { $_.seed -eq [string]$seed -and $_.arm -eq 'C' })
        $dr = @($rows | Where-Object { $_.seed -eq [string]$seed -and $_.arm -eq 'D' })
        Assert-Check (((Sum-Field $dr 'solved') - (Sum-Field $cr 'solved')) -eq (Num $pair[0].D_minus_C_solved)) 'Paired outcome mismatch'
        Assert-Check (((Sum-Field $dr 'work') - (Sum-Field $cr 'work')) -eq (Num $pair[0].D_minus_C_work)) 'Paired cost mismatch'
        $cf = @($checks | Where-Object { $_.seed -eq [string]$seed -and $_.arm -eq 'C' -and $_.checkpoint -eq 'drift' })[0]
        $df = @($checks | Where-Object { $_.seed -eq [string]$seed -and $_.arm -eq 'D' -and $_.checkpoint -eq 'drift' })[0]
        Assert-Check (((Num $df.wins) - (Num $cf.wins)) -eq (Num $pair[0].D_minus_C_final_probe)) 'Paired probe mismatch'
    }
    $runs[$version] = [ordered]@{commit=$record.commit;learning_rows=$rows.Count;checkpoints=$checks.Count;states=$states.Count;event_count=$events.Count;arms=$arms;D_revoke_events=@($events | Where-Object { $_.arm -eq 'D' -and $_.action -eq 'revoke' }).Count;D_defer_audit_events=@($events | Where-Object { $_.arm -eq 'D' -and $_.action -eq 'defer_audit' }).Count}
    $raw[$version] = $rows
}
$differences = [Collections.Generic.List[object]]::new()
for ($i=0; $i -lt 3200; $i++) {
    $before = $raw.v010[$i]; $after = $raw.v011[$i]
    Assert-Check ("$($before.seed)/$($before.arm)/$($before.task)/$($before.phase)/$($before.target_id)" -ceq "$($after.seed)/$($after.arm)/$($after.task)/$($after.phase)/$($after.target_id)") 'Versions use different task schedules'
    $changed = @($before.PSObject.Properties | Where-Object { $_.Value -cne $after.($_.Name) } | ForEach-Object Name)
    if ($changed.Count) { $differences.Add([pscustomobject][ordered]@{seed=[int]$after.seed;arm=$after.arm;task=[int]$after.task;phase=$after.phase;target_id=$after.target_id;changed_fields=$changed -join '|';v010_solved=[int]$before.solved;v011_solved=[int]$after.solved;v010_work=[int]$before.work;v011_work=[int]$after.work}) }
}
$result = [ordered]@{schema=1;status='passed';evidence_type='artifact_integrity_and_independent_reaggregation';source_commit=$provenance.source_main_commit;desktop_identity='unverified';pilot_reexecuted_in_this_audit=$false;runtime=[ordered]@{powershell=$PSVersionTable.PSVersion.ToString();os=[Runtime.InteropServices.RuntimeInformation]::OSDescription};verified_files=$hashes.Count;runs=$runs;changed_task_rows=$differences.Count;changed_task_rows_by_arm=@($differences | Group-Object arm | ForEach-Object { [ordered]@{arm=$_.Name;count=$_.Count} });limitations=@('No Python agent rerun in this audit.','No independent desktop snapshot was supplied.','Artifact agreement does not validate hidden evaluator semantics or prove TDSI.','Historical byte identities are checked against pinned GitHub metadata; ordinary Git line-ending conversion can cause rejection.')}
[IO.Directory]::CreateDirectory($outPath) | Out-Null
$result | ConvertTo-Json -Depth 16 | Set-Content -LiteralPath (Join-Path $outPath 'audit.json') -Encoding utf8NoBOM
$hashes | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $outPath 'artifact_hashes.json') -Encoding utf8NoBOM
$differences | Export-Csv -LiteralPath (Join-Path $outPath 'changed_tasks.csv') -NoTypeInformation -Encoding utf8NoBOM
$result | ConvertTo-Json -Depth 16
