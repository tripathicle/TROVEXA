param(
    [string]$BaseUrl = "http://localhost:3000",
    [int]$TimeoutSeconds = 180
)

$ErrorActionPreference = "Stop"
$deadline = (Get-Date).AddSeconds($TimeoutSeconds)

foreach ($path in @("/health", "/ready")) {
    $url = "$BaseUrl$path"
    $ok = $false
    while ((Get-Date) -lt $deadline) {
        try {
            $response = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 5
            if ($response.StatusCode -eq 200) {
                Write-Host "$url -> $($response.StatusCode)"
                $ok = $true
                break
            }
        }
        catch {
            Start-Sleep -Seconds 2
        }
    }
    if (-not $ok) {
        throw "Smoke check failed: $url did not return 200 within $TimeoutSeconds seconds"
    }
}

Write-Host "Smoke checks passed."
