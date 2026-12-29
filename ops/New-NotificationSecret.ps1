# Run only after selecting kind-lab3 context. Never print the secret.
$ErrorActionPreference = 'Stop'
if ((kubectl config current-context) -ne 'kind-lab3') { throw 'Expected context kind-lab3' }
$slack = Read-Host 'Slack incoming webhook URL' -AsSecureString
$smtp = Read-Host 'SMTP app password' -AsSecureString
function Convert-Secret([Security.SecureString]$secret) {
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
    try { [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
}
$s = Convert-Secret $slack
$p = Convert-Secret $smtp
try {
    if ($s -notmatch '^https://hooks\.slack\.com/' -or [string]::IsNullOrWhiteSpace($p)) { throw 'Invalid webhook or empty password' }
    @{
        apiVersion = 'v1'; kind = 'Secret'
        metadata = @{ name = 'lab3-notify'; namespace = 'monitoring' }
        type = 'Opaque'
        stringData = @{ 'slack-webhook' = $s; 'smtp-password' = $p }
    } | ConvertTo-Json -Depth 6 -Compress | kubectl apply --server-side -f -
    if ($LASTEXITCODE -ne 0) { throw 'Secret creation failed' }
} finally { Remove-Variable s,p,slack,smtp -ErrorAction SilentlyContinue }

