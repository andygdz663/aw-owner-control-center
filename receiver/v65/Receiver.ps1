param([ValidateSet('identity','enroll','heartbeat')][string]$Mode='identity')
$ErrorActionPreference='Stop'
$root=$PSScriptRoot
$gateway='https://aw-owner-v1-device-gateway-staging.vercel.app/api'
$tokenFile=Join-Path $root 'receiver.dpapi'
$probe=Join-Path $root 'bin\Release\net8.0-windows\ReceiverProbe.exe'
if(!(Test-Path -LiteralPath $probe)){throw 'Receiver probe has not been built.'}
$json=& $probe
if($LASTEXITCODE -ne 0){throw 'V6.5 package or license probe rejected.'}
$x=$json|ConvertFrom-Json
if($Mode -eq 'identity'){
    [pscustomobject]@{label=$x.label; profile_hash=$x.profile_hash; device_code=$x.device_code; app_version=$x.app_version; signed_license_current=$x.current}|Format-List
    exit 0
}
function Call-Gateway($Op,$Body,$Token){
    $uri=$gateway+'?op=v1-device-'+$Op
    $h=@{}
    if($Token){$h.Authorization='Bearer '+$Token}
    Invoke-RestMethod -Method Post -Uri $uri -Headers $h -ContentType 'application/json' -Body ($Body|ConvertTo-Json -Depth 5 -Compress) -MaximumRedirection 0 -TimeoutSec 20
}
if($Mode -eq 'enroll'){
    if(Test-Path -LiteralPath $tokenFile){throw 'Receiver already enrolled. Existing token preserved.'}
    $secret=Read-Host 'Enter one-time Owner Center pairing code' -AsSecureString
    $b=[Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
    try {
        $code=[Runtime.InteropServices.Marshal]::PtrToStringBSTR($b)
        $r=Call-Gateway 'enroll' @{code=$code;profile_hash=$x.profile_hash;device_code=$x.device_code} $null
        if(!$r.token -or !$r.id){throw 'Enrollment response invalid'}
        $encrypted=ConvertFrom-SecureString (ConvertTo-SecureString $r.token -AsPlainText -Force)
        [IO.File]::WriteAllText($tokenFile,$encrypted)
        Write-Output ('ENROLLED: '+$r.id)
    } finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($b); Remove-Variable code -ErrorAction SilentlyContinue }
}
if(!(Test-Path -LiteralPath $tokenFile)){throw 'Enrollment is required before heartbeat.'}
$secure=ConvertTo-SecureString ([IO.File]::ReadAllText($tokenFile))
$b=[Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
try {
    $token=[Runtime.InteropServices.Marshal]::PtrToStringBSTR($b)
    $body=@{app_version=$x.app_version}
    if($null -ne $x.active_envelope){$body.active_envelope=$x.active_envelope}else{$body.active_state='none'}
    $r=Call-Gateway 'preflight' $body $token
    if($r.ok -ne $true){throw 'Preflight not accepted'}
    Write-Output 'PREFLIGHT_ACCEPTED; no activation or license installation performed.'
} finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($b); Remove-Variable token -ErrorAction SilentlyContinue }
