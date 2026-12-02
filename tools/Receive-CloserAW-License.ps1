param(
 [Parameter(Mandatory=$true)][uri]$ApiBase,
 [Parameter(Mandatory=$true)][ValidatePattern('^[a-f0-9]{64}$')][string]$DeviceCode
)
$ErrorActionPreference = 'Stop'
if ($ApiBase.Scheme -ne 'https' -or $ApiBase.Host -cne 'aw-owner-010e-lifecycle-m2vw10pjc-andygdz93-9655s-projects.vercel.app' -or $ApiBase.UserInfo -or $ApiBase.Query -or $ApiBase.Fragment -or $ApiBase.AbsolutePath -ne '/') { throw 'Only the isolated HTTPS lab is allowed.' }
$secret = Read-Host 'Registered device bearer token' -AsSecureString
$ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
try {
 $token = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
 $response = Invoke-RestMethod -Uri ($ApiBase.AbsoluteUri + 'api/index?op=fetch-license') -Method Post -Headers @{Authorization="Bearer $token"} -ContentType 'application/json' -Body '{}' -MaximumRedirection 0
 $folder = Join-Path $env:LOCALAPPDATA 'CloserAW-License-Inbox'
 foreach ($item in $response.licenses) {
  if ($item.scheme -ne 'ed25519' -or $item.device_code -cne $DeviceCode) { continue }
  $obj = $item.envelope | ConvertFrom-Json
  if ($obj.payload.device -cne $DeviceCode -or $obj.payload.product -cne 'CloserAW.AgentToolkit' -or $obj.payload.license_id -cne $item.id) { continue }
  $id = [guid]::ParseExact($item.id,'D').ToString()
  if ([long]$obj.payload.expires_at -le [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()) { continue }
  [void][IO.Directory]::CreateDirectory($folder)
  $path = Join-Path $folder ($id + '.json')
  if (-not [IO.File]::Exists($path)) {
   $stream = [IO.File]::Open($path,[IO.FileMode]::CreateNew)
   try { $bytes = [Text.Encoding]::UTF8.GetBytes([string]$item.envelope); $stream.Write($bytes,0,$bytes.Length) } finally { $stream.Dispose() }
  }
  Write-Output "Received for manual import: $path"
 }
} finally {
 [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
 Remove-Variable token -ErrorAction SilentlyContinue
}
# The existing Closer AW application must independently verify the signature
# during manual import. This script never changes installed application files.
