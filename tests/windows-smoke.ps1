$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
$env:OS_DB = Join-Path $env:RUNNER_TEMP "alpha-$([guid]::NewGuid()).db"
Remove-Item Env:DOSSIER_FONT -ErrorAction SilentlyContinue
$api = 'http://127.0.0.1:8765/api'
foreach ($step in 1, 2) {
    if ($step -eq 2) {
        & .\setup.bat native
        if ($LASTEXITCODE -ne 0) { throw "setup.bat failed" }
    }
    $command = if ($step -eq 1) { '/c CHAY.bat' } else { '/c start.bat native' }
    $proc = Start-Process -FilePath $env:ComSpec -ArgumentList $command -PassThru -NoNewWindow
    try {
        $ready = $false
        foreach ($attempt in 1..45) {
            if ($proc.HasExited) { throw 'start.bat failed' }
            try {
                Invoke-RestMethod $api -TimeoutSec 2 | Out-Null
                $ready = $true
                break
            } catch { Start-Sleep -Seconds 1 }
        }
        if (!$ready) { throw 'Startup timed out' }
        if ($step -eq 1) {
            $project = Invoke-RestMethod "$api/demo" -Method Post -ContentType 'application/json' -Body '{}'
            if (!$project.demo) { throw 'Expected DEMO project' }
        } else {
            $saved = Invoke-RestMethod "$api/$($project.id)"
            if ($saved.boq_sha256 -ne $project.boq_sha256) { throw 'Missing project after restart' }
            $zip = Join-Path $env:RUNNER_TEMP 'draft.zip'
            Invoke-WebRequest "$api/$($project.id)/zip" -OutFile $zip
            if ((Get-Item $zip).Length -eq 0) { throw 'Empty ZIP' }
        }
    } finally {
        & .\stop.bat native
        if ($LASTEXITCODE -ne 0 -or !$proc.WaitForExit(30000)) { throw 'stop.bat failed' }
        if ($proc.ExitCode -ne 0) { throw 'Server did not exit cleanly' }
    }
}
