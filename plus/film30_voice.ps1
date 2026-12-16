$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$voice = [System.Speech.Synthesis.SpeechSynthesizer]::new()
$voice.SelectVoice('Microsoft Heami Desktop')
$voice.Rate = 0
$folder = Join-Path $env:OMNIS_AI_WORK 'film\voice'
New-Item -Path $folder -ItemType Directory -Force | Out-Null
$scenes = Get-Content -Encoding UTF8 -LiteralPath (Join-Path $PSScriptRoot 'film30.json') -Raw | ConvertFrom-Json
try {
  for ($i=0; $i -lt $scenes.Count; $i++) {
    $scene = $scenes[$i]
    for ($j=1; $j -lt $scene.Count; $j++) {
      $file = Join-Path $folder ('{0:00}-{1}.wav' -f ($i+1), $j)
      $voice.SetOutputToWaveFile($file)
      $voice.Speak($scene[$j])
      $voice.SetOutputToNull()
    }
  }
} finally { $voice.Dispose() }
