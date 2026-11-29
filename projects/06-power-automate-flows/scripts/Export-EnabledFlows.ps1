<#
.SYNOPSIS
  Export package (.zip) cho mọi cloud flow đang Enabled (My flows + Shared with me)
  của tài khoản đăng nhập, trong 1 environment Power Automate. Đồng thời ghi inventory.

.NOTES
  - Đăng nhập tương tác (cửa sổ Microsoft), chọn tài khoản automation@contoso.edu.
  - Token chỉ giữ trong bộ nhớ, không lưu file.
  - Dùng API nội bộ giống nút "Export > Package (.zip)" trên make.powerautomate.com.
  - Chạy: powershell -ExecutionPolicy Bypass -File .\scripts\Export-EnabledFlows.ps1
#>
param(
    [string]$EnvironmentId = 'Default-00000000-0000-0000-0000-000000000000',
    [string]$OutRoot = (Join-Path (Split-Path $PSScriptRoot -Parent) 'exports'),
    [switch]$IncludeDisabled
)

$ErrorActionPreference = 'Stop'
Import-Module Microsoft.PowerApps.Administration.PowerShell -ErrorAction Stop

$FlowAud = 'https://service.flow.microsoft.com/'
$BapAud  = 'https://service.powerapps.com/'

function Get-AccessToken([string]$Audience) {
    Add-PowerAppsAccount -Audience $Audience | Out-Null
    $t = $global:currentSession.resourceTokens[$Audience].accessToken
    if (-not $t) { throw "Không lấy được token cho $Audience" }
    return $t
}

function Invoke-Api {
    param([string]$Method = 'GET', [string]$Uri, [string]$Audience, $Body)
    $headers = @{ Authorization = "Bearer $(Get-AccessToken $Audience)"; 'Content-Type' = 'application/json' }
    $params = @{ Method = $Method; Uri = $Uri; Headers = $headers; UseBasicParsing = $true }
    if ($null -ne $Body) { $params.Body = [Text.Encoding]::UTF8.GetBytes(($Body | ConvertTo-Json -Depth 50 -Compress)) }
    $resp = Invoke-WebRequest @params
    # Thao tác bất đồng bộ: 202 + Location -> poll đến khi xong
    $tries = 0
    while ($resp.StatusCode -eq 202 -and $resp.Headers['Location'] -and $tries -lt 60) {
        Start-Sleep -Seconds 2; $tries++
        $resp = Invoke-WebRequest -Method GET -Uri $resp.Headers['Location'] -Headers $headers -UseBasicParsing
    }
    if ($resp.Content) { return ($resp.Content | ConvertFrom-Json) }
}

function Get-SafeName([string]$s) {
    $n = ($s -replace '[\\/:*?"<>|#%\[\]]', '_').Trim()
    if ($n.Length -gt 120) { $n = $n.Substring(0, 120) }
    return $n
}

# ---------- 1. Liệt kê flow ----------
Write-Host "Đăng nhập (chọn automation@contoso.edu)..." -ForegroundColor Cyan
$flowBase = "https://api.flow.microsoft.com/providers/Microsoft.ProcessSimple/environments/$EnvironmentId/flows"
$all = @{}
foreach ($scope in @('personal', 'team')) {
    $uri = "$flowBase`?api-version=2016-11-01&`$filter=search('$scope')&`$top=250"
    while ($uri) {
        $page = Invoke-Api -Uri $uri -Audience $FlowAud
        foreach ($f in $page.value) {
            if (-not $all.ContainsKey($f.name)) {
                $f | Add-Member -NotePropertyName Scope -NotePropertyValue $(if ($scope -eq 'personal') { 'My flows' } else { 'Shared with me' }) -Force
                $all[$f.name] = $f
            }
        }
        $uri = $page.nextLink
    }
}
$flows = $all.Values | Sort-Object { $_.properties.displayName }
$targets = if ($IncludeDisabled) { $flows } else { $flows | Where-Object { $_.properties.state -eq 'Started' } }
Write-Host ("Tổng {0} flow, {1} flow sẽ export." -f $flows.Count, @($targets).Count) -ForegroundColor Cyan

# ---------- 2. Export từng flow ----------
$stamp  = Get-Date -Format 'yyyy-MM-dd'
$outDir = Join-Path $OutRoot $stamp
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$bapBase = "https://api.bap.microsoft.com/providers/Microsoft.BusinessAppPlatform/environments/$EnvironmentId"

$rows = foreach ($f in $targets) {
    $p = $f.properties
    $name = $p.displayName
    $zipName = (Get-SafeName $name) + "_$($f.name.Substring(0,8)).zip"
    $status = 'OK'; $err = ''
    try {
        $flowRid = "/providers/Microsoft.Flow/flows/$($f.name)"
        $list = Invoke-Api -Method POST -Uri "$bapBase/listPackageResources?api-version=2016-11-01" -Audience $BapAud `
                    -Body @{ baseResourceIds = @($flowRid) }
        $included = @()
        foreach ($prop in $list.resources.PSObject.Properties) {
            $r = $prop.Value
            if ($r.type -eq 'Microsoft.Flow/flows') {
                $r | Add-Member -NotePropertyName suggestedCreationType -NotePropertyValue 'Update' -Force
            } elseif ($r.suggestedCreationType -eq $null) {
                $r | Add-Member -NotePropertyName suggestedCreationType -NotePropertyValue 'Existing' -Force
            }
            $included += $r.id
        }
        $body = @{
            includedResourceIds = $included
            details   = @{ displayName = $name; description = "Export $stamp"; creator = 'ITVN.Automation'; sourceEnvironment = $EnvironmentId }
            resources = $list.resources
        }
        $exp = Invoke-Api -Method POST -Uri "$bapBase/exportPackage?api-version=2016-11-01" -Audience $BapAud -Body $body
        $link = $exp.packageLink.value
        if (-not $link) { throw "Không có packageLink (status=$($exp.status)) $($exp.errors | ConvertTo-Json -Compress)" }
        Invoke-WebRequest -Uri $link -OutFile (Join-Path $outDir $zipName) -UseBasicParsing
        Write-Host "  [OK]  $name" -ForegroundColor Green
    } catch {
        $status = 'FAIL'; $err = $_.Exception.Message
        Write-Host "  [ERR] $name : $err" -ForegroundColor Red
    }

    $trigger = ''
    try { $trigger = ($p.definitionSummary.triggers | Select-Object -First 1 | ForEach-Object { "$($_.type)$(if($_.kind){'/'+$_.kind})" }) } catch {}
    [pscustomobject]@{
        DisplayName  = $name
        FlowId       = $f.name
        Scope        = $f.Scope
        State        = $p.state
        Trigger      = $trigger
        Created      = $p.createdTime
        LastModified = $p.lastModifiedTime
        Creator      = $p.creator.userId
        Connectors   = (($p.connectionReferences.PSObject.Properties.Value.displayName | Sort-Object -Unique) -join ', ')
        Zip          = $(if ($status -eq 'OK') { "exports/$stamp/$zipName" } else { '' })
        Export       = $status
        Error        = $err
    }
}

# ---------- 3. Inventory ----------
$root = Split-Path $OutRoot -Parent
$rows | Export-Csv -Path (Join-Path $root 'flows-inventory.csv') -NoTypeInformation -Encoding UTF8
# Inventory đầy đủ (kể cả flow tắt) để theo dõi
$flows | ForEach-Object {
    [pscustomobject]@{ DisplayName = $_.properties.displayName; FlowId = $_.name; Scope = $_.Scope; State = $_.properties.state; LastModified = $_.properties.lastModifiedTime }
} | Export-Csv -Path (Join-Path $root 'flows-all.csv') -NoTypeInformation -Encoding UTF8

$ok = @($rows | Where-Object Export -eq 'OK').Count
Write-Host "Xong: $ok/$(@($rows).Count) zip -> $outDir" -ForegroundColor Cyan
