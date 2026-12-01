$ErrorActionPreference = "Stop"
# Run explicitly; installs official packages via Windows Package Manager.
winget install --id Gyan.FFmpeg --exact --source winget
if ($LASTEXITCODE -ne 0) { throw "FFmpeg setup did not complete." }
winget install --id DenoLand.Deno --exact --source winget
if ($LASTEXITCODE -ne 0) { throw "Deno setup did not complete." }
Write-Host "Restart Nazzelha after installation."
