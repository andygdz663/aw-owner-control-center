param(
 [Parameter(Mandatory=$true)][ValidateSet('Enroll','Receive')][string]$Mode,
 [Parameter(Mandatory=$true)][string]$ApprovedOrigin,
 [Parameter(Mandatory=$true)][ValidatePattern('^[a-f0-9]{64}$')][string]$DeviceCode,
 [string]$Label='QA laptop'
)
$ErrorActionPreference='Stop'
$root=$PSScriptRoot
$state=Join-Path $root 'enrollment.json'
$python=Join-Path $root '.venv\Scripts\python.exe'
$receiver=Join-Path $root 'device_receiver.py'
$inbox=Join-Path $env:LOCALAPPDATA 'CloserAW-License-Inbox'
$u=[uri]$ApprovedOrigin
if($u.Scheme -ne 'https' -or ($u.Host -like '*.vercel.app' -and $u.Host -cne 'aw-device-gateway-staging-1jm4yknzn-andygdz93-9655s-projects.vercel.app') -or $u.UserInfo -or $u.Query -or $u.Fragment -or $u.AbsolutePath -ne '/' -or !$u.IsDefaultPort){throw 'Approved custom HTTPS gateway required'}
$base=$u.GetLeftPart([UriPartial]::Authority)
function Invoke-Receiver([string[]]$Arguments,[Security.SecureString]$Secret){
 $ptr=[Runtime.InteropServices.Marshal]::SecureStringToBSTR($Secret)
 try{
  $plain=[Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
  $result=$plain | & $python $receiver @Arguments
  if($LASTEXITCODE -ne 0){throw 'Receiver request failed'}
  return ($result -join "\n")
 }finally{[Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr);$plain=$null}
}
if($Mode -eq 'Enroll'){
 if(Test-Path $state){throw 'Existing enrollment preserved'}
 $code=Read-Host 'One-time device pairing code' -AsSecureString
 try{$r=(Invoke-Receiver @('enroll','--origin',$base,'--label',$Label) $code)|ConvertFrom-Json}finally{$code.Dispose()}
 $id=[guid]::ParseExact($r.id,'D').ToString()
 $token=ConvertTo-SecureString $r.token -AsPlainText -Force
 try{$data=@{origin=$base;id=$id;device=$DeviceCode;token=(ConvertFrom-SecureString $token)}|ConvertTo-Json -Compress}finally{$token.Dispose();$r=$null}
 $stream=[IO.File]::Open($state,[IO.FileMode]::CreateNew)
 try{$bytes=[Text.Encoding]::UTF8.GetBytes($data);$stream.Write($bytes,0,$bytes.Length)}finally{$stream.Dispose()}
 'Device enrolled; token encrypted for current Windows user.'
}else{
 if(!(Test-Path $state)){throw 'Enrollment required'}
 $s=Get-Content $state -Raw|ConvertFrom-Json
 if($s.origin -cne $base -or $s.device -cne $DeviceCode){throw 'Enrollment binding mismatch'}
 $token=ConvertTo-SecureString $s.token
 try{$received=Invoke-Receiver @('receive','--origin',$base,'--device',$DeviceCode,'--inbox',$inbox) $token}finally{$token.Dispose()}
 if($received -cnotin @('staged','unchanged','no-valid-license')){throw 'Unexpected receiver status'}
 Write-Output $received
 if($received -cin @('staged','unchanged')){
  $candidate=Join-Path $inbox 'latest.json'
  $activation=Join-Path $root 'activate_protected_010p.py'
  if(!(Test-Path -LiteralPath $candidate)){throw 'Verified inbox candidate missing'}
  & $python $activation $candidate
  if($LASTEXITCODE -ne 0){throw 'Activation refused; existing license preserved if preflight failed'}
 }
}
