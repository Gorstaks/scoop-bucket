$ErrorActionPreference = 'Stop'
Install-BinFile -Name 'harmony' -Path (Join-Path $PSScriptRoot 'Harmony.exe') -UseStart
