[CmdletBinding()]
param(
    [string] $PartsDirectory,
    [string] $DestinationDirectory = (Join-Path $PSScriptRoot 'downloads')
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$manifest = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'windows-manifest.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$baseUrl = 'https://github.com/MIL-PROJECT/ictwork/releases/download/studio-v3.0.0'
$expected = 'ccc3a53bf194db1017b7dd58f89eb70f72895c78257fc7aef256947182bf2440'
if ($manifest.file -ne 'OMNIS-AI-Plus-Studio-Setup.exe' -or $manifest.sha256 -ne $expected -or $manifest.version -ne '3.0.0' -or $manifest.parts.Count -ne 4) {
    throw 'Unexpected release manifest.'
}
function Test-StudioFile {
    param([string] $Path, [long] $Size, [string] $SHA256)
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return $false }
    if ((Get-Item -LiteralPath $Path).Length -ne $Size) { return $false }
    return ((Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash -eq $SHA256)
}
[void][System.IO.Directory]::CreateDirectory($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($DestinationDirectory))
$folder = (Resolve-Path -LiteralPath $DestinationDirectory).ProviderPath
$target = Join-Path $folder $manifest.file
if (Test-Path -LiteralPath $target) {
    if (-not (Test-StudioFile $target $manifest.bytes $expected)) { throw 'A different file exists. Use a new -DestinationDirectory.' }
    Write-Output "Already verified: $target"
    return
}
$localOnly = -not [string]::IsNullOrWhiteSpace($PartsDirectory)
if ($localOnly) {
    $cache = (Resolve-Path -LiteralPath $PartsDirectory).ProviderPath
} else {
    $cache = Join-Path $folder 'parts-v3.0.0'
    [void][System.IO.Directory]::CreateDirectory($cache)
}
$index = 0
foreach ($part in $manifest.parts) {
    $index++
    if ($part.name -ne ('OMNIS-Studio-Windows.part{0:D2}' -f $index)) { throw 'Invalid part name.' }
    $path = Join-Path $cache $part.name
    if (-not (Test-Path -LiteralPath $path)) {
        if ($localOnly) { throw "Missing local part: $path" }
        $incoming = Join-Path $cache ([guid]::NewGuid().ToString('N') + '.partial')
        try {
            Write-Host "Downloading part $index of 4"
            $url = "$baseUrl/$($part.name)"
            $curl = Get-Command curl.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
            if ($curl) {
                & $curl.Source -q --fail --silent --show-error --location --proto '=https' --proto-redir '=https' --retry 3 --connect-timeout 25 --output $incoming $url
                if ($LASTEXITCODE -ne 0) { throw 'Download failed. Check the connection and retry.' }
            } else {
                $client = New-Object System.Net.WebClient
                try { $client.DownloadFile($url, $incoming) } finally { $client.Dispose() }
            }
            if (-not (Test-StudioFile $incoming $part.bytes $part.sha256)) { throw 'Release part verification failed.' }
            try { [System.IO.File]::Move($incoming, $path) }
            catch [System.IO.IOException] { if (-not (Test-StudioFile $path $part.bytes $part.sha256)) { throw } }
        } finally {
            if (Test-Path -LiteralPath $incoming -PathType Leaf) { Remove-Item -LiteralPath $incoming }
        }
    } elseif (-not (Test-StudioFile $path $part.bytes $part.sha256)) {
        throw "Invalid cached part. Move it aside and retry: $path"
    }
    Write-Host "Verified part $index of 4"
}
$temp = Join-Path $folder ([guid]::NewGuid().ToString('N') + '.partial')
try {
    $stream = [System.IO.File]::Open($temp, [System.IO.FileMode]::CreateNew, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
    try {
        foreach ($part in $manifest.parts) {
            $source = [System.IO.File]::OpenRead((Join-Path $cache $part.name))
            try { $source.CopyTo($stream, 1048576) } finally { $source.Dispose() }
        }
    } finally { $stream.Dispose() }
    if (-not (Test-StudioFile $temp $manifest.bytes $expected)) { throw 'Installer SHA-256 mismatch.' }
    try { [System.IO.File]::Move($temp, $target) }
    catch [System.IO.IOException] { if (-not (Test-StudioFile $target $manifest.bytes $expected)) { throw } }
} finally {
    if (Test-Path -LiteralPath $temp -PathType Leaf) { Remove-Item -LiteralPath $temp }
}
Write-Output "Verified: $target"
Write-Output "SHA-256: $expected"
