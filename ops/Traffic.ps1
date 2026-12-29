param(
    [ValidateSet('normal','error','slow')][string]$Mode = 'normal',
    [ValidateRange(1,600)][int]$Seconds = 120,
    [string]$BaseUrl = 'http://127.0.0.1:18080'
)
$path = @{ normal='/api/summary'; error='/api/fail'; slow='/api/slow' }[$Mode]
$end = (Get-Date).AddSeconds($Seconds)
$count = 0
while ((Get-Date) -lt $end) {
    try {
        $response = Invoke-WebRequest -UseBasicParsing -Uri "$BaseUrl$path" -TimeoutSec 5
        $code = [int]$response.StatusCode
    } catch {
        if ($_.Exception.Response) { $code = [int]$_.Exception.Response.StatusCode }
        else { $code = 'Connection error' }
    }
    $count++
    Write-Host "$count $Mode $code"
    Start-Sleep -Milliseconds 500
}

