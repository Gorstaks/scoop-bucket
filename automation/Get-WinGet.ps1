$ErrorActionPreference = 'Stop'
if (Get-Command winget.exe -ErrorAction SilentlyContinue) {
    winget --version
    if (!$LASTEXITCODE) { exit 0 }
}
$tmp = $env:RUNNER_TEMP
$bundle = 'Microsoft.DesktopAppInstaller_8wekyb3d8bbwe.msixbundle'
$deps = 'DesktopAppInstaller_Dependencies.zip'
$hashes = @{
    $bundle = 'b2e5161a4e767b18965712a709ddb1b9c01e277a315deb0e125637fa2e627a3c'
    $deps = '30201a7a84d2204ec2f22729794f86f726cde5c6f33437d1e54a2bc113b500a0'
}
foreach ($name in $hashes.Keys) {
    Invoke-WebRequest "https://github.com/microsoft/winget-cli/releases/download/v1.30.320/$name" -OutFile "$tmp/$name"
    if ((Get-FileHash "$tmp/$name").Hash -ne $hashes[$name]) { throw $name }
}
$z = [IO.Compression.ZipFile]::OpenRead("$tmp/$bundle")
try {
    [IO.Compression.ZipFileExtensions]::ExtractToFile($z.GetEntry('AppInstaller_x64.msix'), "$tmp/app.msix", $false)
} finally { $z.Dispose() }
[IO.Compression.ZipFile]::ExtractToDirectory("$tmp/app.msix","$tmp/winget")
[IO.Compression.ZipFile]::ExtractToDirectory("$tmp/$deps","$tmp/deps")
foreach ($dep in Get-ChildItem "$tmp/deps" -File -Recurse -Filter '*x64*.appx') {
    $dir = "$tmp/" + $dep.BaseName
    [IO.Compression.ZipFile]::ExtractToDirectory($dep.FullName,$dir)
    Get-ChildItem $dir -File -Filter '*.dll' | Where-Object { !(Test-Path "$tmp/winget/$($_.Name)") } | Copy-Item -Destination "$tmp/winget"
}
if ((Get-AuthenticodeSignature "$tmp/winget/winget.exe").Status -ne 'Valid') { throw 'Signature check failed' }
"$tmp/winget" | Out-File $env:GITHUB_PATH -Append -Encoding utf8
