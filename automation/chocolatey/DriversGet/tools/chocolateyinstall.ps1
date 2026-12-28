$ErrorActionPreference = 'Stop'
Install-BinFile -Name 'driversget' -Path (Join-Path $PSScriptRoot 'DriversGet.exe') -UseStart
