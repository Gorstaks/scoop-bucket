$ErrorActionPreference = 'Stop'
$installer = Join-Path $PSScriptRoot 'GnyidaSetup-@VERSION@.exe'
if (-not [Environment]::Is64BitOperatingSystem) { throw 'Gnyida requires 64-bit Windows.' }
$log = Join-Path ([IO.Path]::GetTempPath()) ('GnyidaSetup-' + [guid]::NewGuid().ToString('N') + '.log')
Write-Host "Gnyida installer log: $log"
$packageArgs = @{
  packageName    = $env:ChocolateyPackageName
  fileType       = 'exe'
  file64         = $installer
  softwareName   = 'Gnyida*'
  silentArgs     = ('/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP- /LOG="{0}"' -f $log)
  validExitCodes = @(0)
}
Install-ChocolateyInstallPackage @packageArgs
foreach ($name in 'Gnyida', 'GnyidaGuard') {
  if (-not (Get-Service -Name $name -ErrorAction SilentlyContinue)) {
    throw "Required service $name was not installed. Check $log"
  }
}
Remove-Item $installer -Force -ErrorAction SilentlyContinue
