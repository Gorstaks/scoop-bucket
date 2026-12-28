$ErrorActionPreference = 'Stop'
$installer = Join-Path $PSScriptRoot 'GnyidaSetup-@VERSION@.exe'
$packageArgs = @{
  packageName    = $env:ChocolateyPackageName
  fileType       = 'exe'
  file64         = $installer
  softwareName   = 'Gnyida*'
  silentArgs     = '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP-'
  validExitCodes = @(0)
}
Install-ChocolateyInstallPackage @packageArgs
Remove-Item $installer -Force -ErrorAction SilentlyContinue
