param(
  [Parameter(Mandatory = $true)][string]$PrmDirectory,
  [string]$DockerImage = "geodynamics/aspect@sha256:13194b45ca7b9d8d980380e76fce590ea0ed94ee9c2effb76664799dd464b649",
  [ValidateSet("wsl", "docker")][string]$Backend = "wsl"
)

$ErrorActionPreference = "Stop"
$directory = (Resolve-Path -LiteralPath $PrmDirectory).Path
$files = @(Get-ChildItem -LiteralPath $directory -Filter '*.prm' -File)
if ($files.Count -eq 0) { throw "No .prm files in $directory" }
if ($Backend -eq 'wsl') {
  $converted = & wsl wslpath -a $directory
  if ($LASTEXITCODE -ne 0) { throw 'Could not convert directory to WSL path' }
  $mount = $converted.Trim() + ':/workspace'
} else {
  $mount = $directory + ':/workspace'
}

foreach ($file in $files) {
  $dockerArgs = @('run', '--rm', '-v', $mount, '-w', '/workspace', $DockerImage, 'aspect', $file.Name)
  if ($Backend -eq 'wsl') { & wsl docker @dockerArgs } else { & docker @dockerArgs }
  if ($LASTEXITCODE -ne 0) { throw "ASPECT failed for $($file.Name), exit code $LASTEXITCODE" }
}
