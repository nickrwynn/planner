# Provision StudyFlows on AWS Lightsail.
# Requires: aws login (or credentials), OpenSSH client.
# Does not rotate secrets on redeploy. Does not deploy unless the operator runs this script.
# This repository change does not itself contact the live host.
param(
  [string]$Region = "us-east-1",
  [string]$InstanceName = "studyflows",
  [string]$BundleId = "medium_3_0",
  [string]$BlueprintId = "ubuntu_24_04",
  [string]$RepoUrl = "https://github.com/nickrwynn/planner.git",
  [string]$RepoRef = "main",
  # Cursor Auto key for Ask / Study Lab. Defaults to the local .env value so a
  # redeploy does not silently wipe it.
  [string]$CursorApiKey = ""
)

# Native aws.exe writes to stderr often; do not treat that as a terminating error.
$ErrorActionPreference = "Continue"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$env:Path = [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path", "User")
$env:AWS_DEFAULT_REGION = $Region
$env:AWS_PAGER = ""

function Assert-LastExit([string]$Message) {
  if ($LASTEXITCODE -ne 0) { throw $Message }
}

Write-Host "Checking AWS identity..."
$identJson = aws sts get-caller-identity --output json
Assert-LastExit "aws sts failed - run aws login first"
$ident = $identJson | ConvertFrom-Json
Write-Host "Account=$($ident.Account)"

function New-AppSecret([int]$Len = 40) {
  $bytes = New-Object byte[] $Len
  [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
  $s = [Convert]::ToBase64String($bytes) -replace "[^a-zA-Z0-9]", "x"
  return $s.Substring(0, [Math]::Min($Len, 48))
}

$az = "${Region}a"
$userDataPath = Join-Path $Root "infra\aws\user-data.sh"
if (-not (Test-Path $userDataPath)) { throw "Missing infra/aws/user-data.sh" }

Write-Host "Creating / reusing Lightsail instance in $az..."
$exists = $false
cmd /c "aws lightsail get-instance --instance-name $InstanceName >nul 2>&1"
if ($LASTEXITCODE -eq 0) { $exists = $true }

if (-not $exists) {
  # Pass user-data via file:// so PowerShell/aws do not split shell script lines.
  $userDataUnix = $userDataPath -replace '\\', '/'
  aws lightsail create-instances --instance-names $InstanceName --availability-zone $az --blueprint-id $BlueprintId --bundle-id $BundleId --user-data "file://$userDataUnix"
  Assert-LastExit "create-instances failed"
}

Write-Host "Waiting for instance running + public IP..."
$ip = $null
for ($i = 1; $i -le 60; $i++) {
  $inst = (aws lightsail get-instance --instance-name $InstanceName --output json | ConvertFrom-Json).instance
  Write-Host ("  [{0}] state={1} ip={2}" -f $i, $inst.state.name, $inst.publicIpAddress)
  if ($inst.state.name -eq "running" -and $inst.publicIpAddress) {
    $ip = $inst.publicIpAddress
    break
  }
  Start-Sleep -Seconds 10
}
if (-not $ip) { throw "Instance never became ready" }

Write-Host "Opening ports 22/80/443..."
aws lightsail open-instance-public-ports --instance-name $InstanceName --port-info fromPort=22,toPort=22,protocol=tcp | Out-Null
aws lightsail open-instance-public-ports --instance-name $InstanceName --port-info fromPort=80,toPort=80,protocol=tcp | Out-Null
aws lightsail open-instance-public-ports --instance-name $InstanceName --port-info fromPort=443,toPort=443,protocol=tcp | Out-Null

$staticName = "$InstanceName-ip"
cmd /c "aws lightsail get-static-ip --static-ip-name $staticName >nul 2>&1"
if ($LASTEXITCODE -ne 0) {
  Write-Host "Allocating static IP..."
  aws lightsail allocate-static-ip --static-ip-name $staticName | Out-Null
  Assert-LastExit "allocate-static-ip failed"
}
aws lightsail attach-static-ip --static-ip-name $staticName --instance-name $InstanceName | Out-Null
$ip = (aws lightsail get-static-ip --static-ip-name $staticName --output json | ConvertFrom-Json).staticIp.ipAddress
Write-Host "Static IP: $ip"

$origin = "https://$ip.sslip.io"
Write-Host "Public origin: $origin"

Write-Host "Downloading Lightsail SSH key..."
$keyPath = Join-Path $env:TEMP "lightsail-studyflows.pem"
$knownHostsPath = Join-Path $env:TEMP "lightsail-studyflows-known_hosts"
$kp = aws lightsail download-default-key-pair --output json | ConvertFrom-Json
$pem = $null
if ($kp.privateKey) { $pem = $kp.privateKey }
elseif ($kp.privateKeyBase64 -and $kp.privateKeyBase64.Contains("BEGIN")) { $pem = $kp.privateKeyBase64 }
elseif ($kp.privateKeyBase64) {
  $pem = [Text.Encoding]::ASCII.GetString([Convert]::FromBase64String(($kp.privateKeyBase64 -replace '\s','')))
}
if (-not $pem) { throw "No private key in download-default-key-pair response" }
$pem = $pem -replace "`r", ""
if (-not $pem.EndsWith("`n")) { $pem += "`n" }
[IO.File]::WriteAllText($keyPath, $pem)
icacls $keyPath /inheritance:r | Out-Null
icacls $keyPath /grant:r "$($env:USERNAME):(R)" | Out-Null
Write-Host "SSH key written to $keyPath"

function Get-SshHostKeyMode {
  if (Test-Path $knownHostsPath) { return "yes" }
  return "accept-new"
}

function Invoke-Remote([string]$RemoteCmd) {
  $mode = Get-SshHostKeyMode
  $output = & ssh -i $keyPath -o "StrictHostKeyChecking=$mode" -o "UserKnownHostsFile=$knownHostsPath" -o ConnectTimeout=20 "ubuntu@$ip" $RemoteCmd
  return @{ Code = $LASTEXITCODE; Output = (($output | Out-String).Trim()) }
}

function Copy-Remote([string]$LocalPath, [string]$RemotePath) {
  $mode = Get-SshHostKeyMode
  & scp -i $keyPath -o "StrictHostKeyChecking=$mode" -o "UserKnownHostsFile=$knownHostsPath" $LocalPath "ubuntu@${ip}:$RemotePath" | Out-Null
  return $LASTEXITCODE
}

function Copy-UnixFile([string]$LocalPath, [string]$RemotePath) {
  $text = [IO.File]::ReadAllText($LocalPath) -replace "`r`n", "`n" -replace "`r", "`n"
  $tmp = Join-Path $env:TEMP ("sf-" + [IO.Path]::GetFileName($LocalPath))
  $utf8 = New-Object System.Text.UTF8Encoding $false
  [IO.File]::WriteAllText($tmp, $text, $utf8)
  return Copy-Remote $tmp $RemotePath
}

Write-Host "Waiting for SSH..."
$sshOk = $false
for ($i = 1; $i -le 40; $i++) {
  $result = Invoke-Remote "echo SSH_OK"
  if ($result.Code -eq 0) { $sshOk = $true; break }
  Start-Sleep -Seconds 8
}
if (-not $sshOk) { throw "SSH failed" }

Write-Host "Waiting for Docker bootstrap (cloud-init)..."
$dockerOk = $false
for ($i = 1; $i -le 40; $i++) {
  $probe = Invoke-Remote "if test -f /var/lib/studyflows/bootstrap-docker-ready; then echo OK; else echo WAIT; fi"
  Write-Host "  docker bootstrap: $($probe.Output)"
  if ("$($probe.Output)" -match "OK") { $dockerOk = $true; break }
  Start-Sleep -Seconds 15
}
if (-not $dockerOk) {
  Write-Host "Docker marker missing - installing Docker via SSH fallback..."
  $code = Copy-UnixFile $userDataPath "/tmp/user-data.sh"
  if ($code -ne 0) { throw "Failed to copy user-data.sh" }
  $boot = Invoke-Remote "sudo bash /tmp/user-data.sh"
  if ($boot.Code -ne 0) { throw "Docker bootstrap fallback failed" }
}

# Carry the key over from the local .env when it was not passed explicitly.
if (-not $CursorApiKey) {
  $localEnv = Join-Path $Root ".env"
  if (Test-Path $localEnv) {
    $match = Select-String -Path $localEnv -Pattern '^CURSOR_API_KEY=(.+)$' | Select-Object -First 1
    if ($match) { $CursorApiKey = $match.Matches[0].Groups[1].Value.Trim() }
  }
}
if (-not $CursorApiKey) {
  Write-Host "WARNING: no CURSOR_API_KEY - Ask and Study Lab will be disabled on the server."
}

$remoteEnvLocal = Join-Path $env:TEMP "studyflows-remote-init.env"
$initPg = New-AppSecret 32
$initJwt = New-AppSecret 48
$remoteEnv = @"
REPO_URL=$RepoUrl
REPO_REF=$RepoRef
PUBLIC_ORIGIN=$origin
INIT_PG_PASSWORD=$initPg
INIT_JWT_SECRET=$initJwt
INIT_INTEGRATIONS_SECRET=$(New-AppSecret 48)
INIT_OAUTH_STATE_SECRET=$(New-AppSecret 48)
INIT_CURSOR_API_KEY=$CursorApiKey
"@
[IO.File]::WriteAllText($remoteEnvLocal, $remoteEnv.Replace("`r`n", "`n"))
icacls $remoteEnvLocal /inheritance:r | Out-Null
icacls $remoteEnvLocal /grant:r "$($env:USERNAME):(R)" | Out-Null

$deployLocal = Join-Path $Root "scripts\lightsail-remote-deploy.sh"
if (-not (Test-Path $deployLocal)) { throw "Missing scripts/lightsail-remote-deploy.sh" }

Write-Host "Uploading deploy files..."
if ((Copy-UnixFile $deployLocal "/tmp/studyflows-remote-deploy.sh") -ne 0) { throw "Failed to copy deploy script" }
if ((Copy-Remote $remoteEnvLocal "/tmp/studyflows-remote-init.env") -ne 0) { throw "Failed to copy init env" }
Remove-Item $remoteEnvLocal -Force

Write-Host "Running remote deploy (docker build may take 10-20 min)..."
$deploy = Invoke-Remote "chmod 700 /tmp/studyflows-remote-deploy.sh /tmp/studyflows-remote-init.env && set -a && . /tmp/studyflows-remote-init.env && set +a && bash /tmp/studyflows-remote-deploy.sh; status=`$?; rm -f /tmp/studyflows-remote-init.env; exit `$status"
if ($deploy.Output) { Write-Host $deploy.Output }
if ($deploy.Code -ne 0) { throw "Remote deploy failed" }

$outPath = Join-Path $Root "infra\aws\last-deploy.json"
@{
  account = $ident.Account
  region = $Region
  instance = $InstanceName
  staticIp = $ip
  publicAppOrigin = $origin
  capServerUrl = $origin
} | ConvertTo-Json | Set-Content $outPath -Encoding utf8

Write-Host ""
Write-Host "=== StudyFlows deploy finished ==="
Write-Host "CAP_SERVER_URL / app URL: $origin"
Write-Host "Saved: $outPath"
Write-Host "Keep TestFlight on sslip.io until mystudyflow.app is unblocked and validated."
