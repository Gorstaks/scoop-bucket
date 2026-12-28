$ErrorActionPreference = 'Stop'
Install-BinFile -Name 'gorstak-benchmark' -Path (Join-Path $PSScriptRoot 'Benchmark.exe') -UseStart
