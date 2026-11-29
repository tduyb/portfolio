<#
.SYNOPSIS
  Xuất danh sách SharePoint site của tenant contoso kèm thông tin truy cập -> data/sites-export.csv

.REQUIREMENTS
  PowerShell 7.4+, module PnP.PowerShell, quyền SharePoint Admin,
  Entra app registration (vd "PnP-GOV") — truyền ClientId qua tham số, không lưu trong file.

.EXAMPLE
  pwsh -File .\scripts\Export-GroupSites.ps1 -ClientId <app-client-id>
#>
param(
    [Parameter(Mandatory)] [string] $ClientId,
    [string] $Tenant   = 'contoso',
    [string] $OutFile  = (Join-Path $PSScriptRoot '..\data\sites-export.csv'),
    [switch] $SkipPermissions   # bỏ qua bước đọc quyền từng site (nhanh hơn)
)

$ErrorActionPreference = 'Stop'
$adminUrl = "https://$Tenant-admin.sharepoint.com"

Connect-PnPOnline -Url $adminUrl -ClientId $ClientId -Interactive
$sites = Get-PnPTenantSite -Detailed |
    Where-Object { $_.Template -notmatch 'SPSPERS|APPCATALOG|SRCHCEN|REDIRECTSITE|POINTPUBLISHING' -and $_.Url -match '/sites/|/teams/' }

$everyone = 'spo-grid-all-users'   # claim của "Everyone except external users"
$result = foreach ($s in $sites) {
    $access = ''
    if (-not $SkipPermissions) {
        try {
            Connect-PnPOnline -Url $s.Url -ClientId $ClientId -Interactive
            $hits = foreach ($g in Get-PnPGroup) {
                $m = Get-PnPGroupMember -Group $g | Where-Object { $_.LoginName -match $everyone }
                if ($m) { $g.Title }
            }
            $access = if ($hits) { 'All employees (' + ($hits -join '; ') + ')' } else { 'Members only' }
        } catch { $access = "Unknown: $($_.Exception.Message)" }
    }
    [pscustomobject]@{
        Title        = $s.Title
        Url          = $s.Url
        Template     = $s.Template          # SITEPAGEPUBLISHING#0 = Communication, GROUP#0 = Team site (M365 group)
        Owner        = $s.Owner
        Sharing      = $s.SharingCapability
        LastModified = $s.LastContentModifiedDate
        StorageMB    = $s.StorageUsageCurrent
        Access       = $access
    }
}

$result | Sort-Object Title | Export-Csv -LiteralPath $OutFile -NoTypeInformation -Encoding utf8
Write-Host "Đã xuất $($result.Count) site -> $OutFile"
