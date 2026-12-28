$env:SCOOP = "$env:RUNNER_TEMP\scoop"
New-Item -ItemType Directory -Force "$env:SCOOP\apps\scoop", "$env:SCOOP\buckets"
Move-Item scoop-core "$env:SCOOP\apps\scoop\current"
Move-Item main-bucket "$env:SCOOP\buckets\main"
$env:PATH = "$env:SCOOP\shims;$env:PATH"
$failed = @()
foreach ($f in Get-ChildItem bucket/*.json) {
  pwsh -File "$env:SCOOP\apps\scoop\current\bin\scoop.ps1" install $f.FullName
  $package = Get-Content $f -Raw | ConvertFrom-Json
  $exe = if ($package.shortcuts) { $package.shortcuts[0][0] } else { $package.bin[0][0] }
  if ($LASTEXITCODE -or !(Test-Path "$env:SCOOP\apps\$($f.BaseName)\current\$exe")) { $failed += $f.Name }
}
if ($failed) { throw "Failed packages $failed" }
