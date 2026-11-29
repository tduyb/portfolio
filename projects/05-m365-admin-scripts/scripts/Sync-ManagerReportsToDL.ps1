<#
.SYNOPSIS
    Lay tat ca nhan vien duoi quyen mot manager (moi cap) va add vao distribution list.

.EXAMPLE
    # Chay thu, chi in ra se add ai, khong thay doi gi
    .\Sync-ManagerReportsToDL.ps1 -WhatIf

.EXAMPLE
    # Chay that
    .\Sync-ManagerReportsToDL.ps1

.EXAMPLE
    # Chi lay nhan vien bao cao truc tiep (1 cap)
    .\Sync-ManagerReportsToDL.ps1 -DirectOnly

.EXAMPLE
    # Dong bo 2 chieu: go luon nguoi khong con duoi quyen Matt khoi DL
    .\Sync-ManagerReportsToDL.ps1 -RemoveExtra

.EXAMPLE
    # Chay tu dong (Task Scheduler) bang app-only auth, khong can dang nhap
    .\Sync-ManagerReportsToDL.ps1 -AppId <guid> -CertificateThumbprint <thumb> -Organization <tenant>.onmicrosoft.com

.NOTES
    Can module: Install-Module ExchangeOnlineManagement -Scope CurrentUser
    Quyen: Exchange Administrator hoac Recipient Management.
#>
[CmdletBinding(SupportsShouldProcess)]
param(
    [string]$Manager = 'manager@contoso.edu',
    [string]$Group   = 'team-dl@contoso.edu',

    [switch]$DirectOnly,       # chi lay 1 cap bao cao truc tiep
    [switch]$IncludeManager,   # add ca chinh manager vao DL
    [switch]$RemoveExtra,      # go member khong con duoi quyen manager

    # Dung cho chay tu dong (unattended)
    [string]$AppId,
    [string]$CertificateThumbprint,
    [string]$Organization,

    [string]$LogPath = (Join-Path $PSScriptRoot ("Sync-ManagerReportsToDL_{0:yyyyMMdd_HHmmss}.csv" -f (Get-Date)))
)

$ErrorActionPreference = 'Stop'
Import-Module ExchangeOnlineManagement

# --- Ket noi ---------------------------------------------------------------
if ($AppId) {
    Connect-ExchangeOnline -AppId $AppId -CertificateThumbprint $CertificateThumbprint `
        -Organization $Organization -ShowBanner:$false
} else {
    Connect-ExchangeOnline -ShowBanner:$false
}

try {
    # --- Kiem tra manager va group ----------------------------------------
    $mgr = Get-User -Identity $Manager
    $dl  = Get-DistributionGroup -Identity $Group
    Write-Host "Manager : $($mgr.DisplayName) <$($mgr.WindowsEmailAddress)>"
    Write-Host "Group   : $($dl.DisplayName) <$($dl.PrimarySmtpAddress)>"

    # --- Lay nhan vien duoi quyen (duyet theo tung cap) -------------------
    $visited = New-Object 'System.Collections.Generic.HashSet[string]'
    [void]$visited.Add($mgr.DistinguishedName)
    $reports = New-Object System.Collections.Generic.List[object]
    $queue   = New-Object System.Collections.Generic.Queue[object]
    $queue.Enqueue([pscustomobject]@{ User = $mgr; Level = 0 })

    while ($queue.Count -gt 0) {
        $cur = $queue.Dequeue()
        $dn  = $cur.User.DistinguishedName.Replace("'", "''")
        $children = @(Get-User -Filter "Manager -eq '$dn'" -ResultSize Unlimited)

        foreach ($c in $children) {
            if (-not $visited.Add($c.DistinguishedName)) { continue }   # chong vong lap
            $item = [pscustomobject]@{ User = $c; Level = $cur.Level + 1; ManagerName = $cur.User.DisplayName }
            $reports.Add($item)
            if (-not $DirectOnly) { $queue.Enqueue($item) }
        }
    }

    if ($IncludeManager) {
        $reports.Add([pscustomobject]@{ User = $mgr; Level = 0; ManagerName = '' })
    }

    # Chi giu tai khoan dang hoat dong va co mailbox / mail user
    $skipped = @($reports | Where-Object {
        $_.User.AccountDisabled -or $_.User.RecipientTypeDetails -notin 'UserMailbox', 'MailUser'
    })
    $targets = @($reports | Where-Object { $_ -notin $skipped })

    Write-Host ("Tim thay {0} nguoi duoi quyen, {1} hop le, {2} bo qua (disabled / khong co mail)." -f `
        $reports.Count, $targets.Count, $skipped.Count)

    # --- So sanh voi member hien tai --------------------------------------
    $current = @(Get-DistributionGroupMember -Identity $dl.Identity -ResultSize Unlimited)
    $currentSet = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
    foreach ($m in $current) { if ($m.PrimarySmtpAddress) { [void]$currentSet.Add([string]$m.PrimarySmtpAddress) } }

    $targetSet = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
    foreach ($t in $targets) { [void]$targetSet.Add([string]$t.User.WindowsEmailAddress) }

    $log = New-Object System.Collections.Generic.List[object]

    # --- Add --------------------------------------------------------------
    foreach ($t in $targets) {
        $mail = [string]$t.User.WindowsEmailAddress
        $row  = [ordered]@{
            DisplayName = $t.User.DisplayName; Email = $mail; Level = $t.Level
            ReportsTo = $t.ManagerName; Action = ''; Result = ''
        }
        if ($currentSet.Contains($mail)) {
            $row.Action = 'None'; $row.Result = 'Da la member'
        }
        elseif ($PSCmdlet.ShouldProcess($mail, "Add vao $($dl.PrimarySmtpAddress)")) {
            try {
                Add-DistributionGroupMember -Identity $dl.Identity -Member $t.User.DistinguishedName `
                    -BypassSecurityGroupManagerCheck -Confirm:$false
                $row.Action = 'Add'; $row.Result = 'OK'
            } catch {
                $row.Action = 'Add'; $row.Result = "LOI: $($_.Exception.Message)"
            }
        }
        else {
            $row.Action = 'Add'; $row.Result = 'WhatIf'
        }
        $log.Add([pscustomobject]$row)
    }

    foreach ($s in $skipped) {
        $log.Add([pscustomobject][ordered]@{
            DisplayName = $s.User.DisplayName; Email = [string]$s.User.WindowsEmailAddress; Level = $s.Level
            ReportsTo = $s.ManagerName; Action = 'Skip'
            Result = "Disabled=$($s.User.AccountDisabled); Type=$($s.User.RecipientTypeDetails)"
        })
    }

    # --- Remove (tuy chon) ------------------------------------------------
    if ($RemoveExtra) {
        foreach ($m in $current) {
            $mail = [string]$m.PrimarySmtpAddress
            if (-not $mail -or $targetSet.Contains($mail)) { continue }
            $row = [ordered]@{
                DisplayName = $m.DisplayName; Email = $mail; Level = ''
                ReportsTo = ''; Action = 'Remove'; Result = ''
            }
            if ($PSCmdlet.ShouldProcess($mail, "Go khoi $($dl.PrimarySmtpAddress)")) {
                try {
                    Remove-DistributionGroupMember -Identity $dl.Identity -Member $m.DistinguishedName `
                        -BypassSecurityGroupManagerCheck -Confirm:$false
                    $row.Result = 'OK'
                } catch {
                    $row.Result = "LOI: $($_.Exception.Message)"
                }
            } else {
                $row.Result = 'WhatIf'
            }
            $log.Add([pscustomobject]$row)
        }
    }

    # --- Bao cao ----------------------------------------------------------
    $log | Sort-Object Action, Level, DisplayName | Format-Table -AutoSize
    $log | Export-Csv -Path $LogPath -NoTypeInformation -Encoding UTF8 -WhatIf:$false
    Write-Host "Log: $LogPath"
    $log | Group-Object Action, Result | ForEach-Object { Write-Host ("{0,4}  {1}" -f $_.Count, $_.Name) }
}
finally {
    Disconnect-ExchangeOnline -Confirm:$false
}
