$ErrorActionPreference = 'Stop'
Install-BinFile -Name 'gcenter' -Path (Join-Path $PSScriptRoot 'GCenter.exe') -UseStart
