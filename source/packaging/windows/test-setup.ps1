param(
    [Parameter(Mandatory=$true)][string]$Setup
)

$ErrorActionPreference = 'Stop'
$Setup = (Resolve-Path -LiteralPath $Setup).Path
$work = Join-Path ([IO.Path]::GetTempPath()) ("coursegrid-test-" + [Guid]::NewGuid().ToString('N'))
$installed = Join-Path $work 'installed'
$results = Join-Path $work 'results'
$null = New-Item -ItemType Directory -Path $work
$uninstaller = Join-Path $installed 'Uninstall.exe'

function Start-Checked([string]$Program, [string[]]$Arguments) {
    $process = Start-Process -FilePath $Program -ArgumentList $Arguments -PassThru -Wait
    if ($process.ExitCode -ne 0) {
        throw "$Program exited with code $($process.ExitCode)."
    }
}

try {
    Start-Checked $Setup @('/S', "/D=$installed")
    $launch = Join-Path $installed 'runtime\pythonw.exe'
    $launcher = Join-Path $installed 'launcher.py'
    $example = Join-Path $installed 'examples\01-start.xlsx'
    $installerCheck = @("""$launcher""", '--installer-check', """$example""", """$results""")
    $savedPath = $env:Path
    try {
        $env:Path = "$env:SystemRoot\System32;$env:SystemRoot"
        Start-Checked $launch $installerCheck
    } finally {
        $env:Path = $savedPath
    }
    $console = Join-Path $installed 'runtime\python.exe'
    $validationExample = Join-Path $installed 'examples\01-start.xlsx'
    $validateCode = 'from coursegrid_studio.cli import main; raise SystemExit(main())'
    Start-Checked $console @('-c', """$validateCode""", 'validate', '--input', """$validationExample""")
    $report = Get-Content (Join-Path $results 'installer-check.json') -Raw | ConvertFrom-Json
    if ($report.status -ne 'OPTIMAL' -or $report.objective -ne 0 -or
        $report.audit -ne 'passed' -or -not $report.html_export -or
        -not $report.desktop_summary -or -not $report.clear_log -or
        $report.help_and_license -ne 'passed') {
        throw "The installed application failed the desktop example."
    }
    Write-Output "Installed desktop ran its bundled example on Windows x64."
} finally {
    if (Test-Path -LiteralPath $uninstaller) {
        Start-Checked $uninstaller @('/S')
    }
    if (Test-Path -LiteralPath $work) {
        Remove-Item -LiteralPath $work -Recurse -Force
    }
}
