$ErrorActionPreference = 'Stop'
[array]$key = Get-UninstallRegistryKey -SoftwareName 'Gnyida*' | Where-Object { $_.PSChildName -eq 'Gnyida_is1' }
if ($key.Count -eq 1) {
  Uninstall-ChocolateyPackage -PackageName $env:ChocolateyPackageName -FileType 'exe' -SilentArgs '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART' -File ($key[0].UninstallString -replace '"', '')
} else {
  Write-Warning 'Gnyida was not found in the list of installed programs. Nothing was uninstalled.'
}
