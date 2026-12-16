$ErrorActionPreference = 'Stop'
if (-not $env:OMNIS_FILM_DIR) { throw 'Set OMNIS_FILM_DIR to an isolated film folder.' }
& python (Join-Path $PSScriptRoot 'film30_voice.py') @args
if ($LASTEXITCODE -ne 0) { throw 'Local synthesis failed.' }
