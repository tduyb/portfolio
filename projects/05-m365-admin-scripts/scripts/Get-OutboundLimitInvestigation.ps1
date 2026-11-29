<#
.SYNOPSIS
    Điều tra cảnh báo Defender "Email sending limit exceeded" / "User restricted from sending email" cho một mailbox.
    CHỈ ĐỌC — không thay đổi gì trên tenant.

.DESCRIPTION
    1. Mailbox có đang bị chặn gửi (Restricted entities) không.
    2. Thông tin mailbox: loại (User/Shared), forwarding, SMTP AUTH.
    3. Ai có quyền Full Access / Send As / Send on Behalf (mailbox dùng chung → nhiều người/ứng dụng cùng gửi).
    4. Inbox rule (rule forward/xoá là dấu hiệu bị chiếm tài khoản).
    5. Message trace mail GỬI ĐI trong N ngày: số lượng theo ngày / giờ, top người nhận, top subject,
       tỉ lệ ra ngoài, IP nguồn (FromIP) → phân biệt bulk mail hợp lệ / app SMTP / bị chiếm.
    6. Ngưỡng của outbound spam policy đang áp dụng.
    Xuất CSV vào thư mục log cạnh script.

.EXAMPLE
    .\Get-OutboundLimitInvestigation.ps1 -Mailbox service@contoso.edu
    .\Get-OutboundLimitInvestigation.ps1 -Mailbox service@contoso.edu -Days 10 -InternalDomains contoso.edu,contoso.com
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory)] [string]   $Mailbox,
    [ValidateRange(1, 90)] [int]      $Days = 7,
    [string[]] $InternalDomains = @('contoso.edu', 'contoso.com', 'fabrikam.edu', 'northwind.edu', 'adatum.com', 'adatum.vn'),
    [string]   $LogPath = (Join-Path $PSScriptRoot 'logs')
)

$ErrorActionPreference = 'Stop'

if (-not (Get-Command Get-EXOMailbox -ErrorAction SilentlyContinue)) {
    Import-Module ExchangeOnlineManagement
    Connect-ExchangeOnline -ShowBanner:$false
}

$stamp  = Get-Date -Format 'yyyyMMdd-HHmm'
$safe   = $Mailbox -replace '[^a-zA-Z0-9]', '_'
$outDir = Join-Path $LogPath "$safe-$stamp"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

function Write-Section($t) { Write-Host "`n===== $t =====" -ForegroundColor Cyan }

# ---------- 1. Restricted entities ----------
Write-Section '1. Bị chặn gửi (Restricted entities)?'
$blocked = Get-BlockedSenderAddress -SenderAddress $Mailbox -ErrorAction SilentlyContinue
if ($blocked) {
    Write-Host "ĐANG BỊ CHẶN GỬI:" -ForegroundColor Red
    $blocked | Format-List SenderAddress, Reason, CreatedDatetime, ChangedDatetime
    Write-Host "Mở khoá (sau khi đã xử lý nguyên nhân): Defender portal > Email & collaboration > Review > Restricted entities, hoặc Remove-BlockedSenderAddress -SenderAddress $Mailbox" -ForegroundColor Yellow
} else {
    Write-Host 'Không bị chặn gửi (chỉ cảnh báo).' -ForegroundColor Green
}

# ---------- 2. Mailbox ----------
Write-Section '2. Thông tin mailbox'
$mbx = Get-EXOMailbox -Identity $Mailbox -Properties RecipientTypeDetails, ForwardingSmtpAddress, ForwardingAddress, DeliverToMailboxAndForward, WhenCreated
$cas = Get-EXOCasMailbox -Identity $Mailbox -Properties SmtpClientAuthenticationDisabled
$mbx | Select-Object DisplayName, PrimarySmtpAddress, RecipientTypeDetails, ForwardingSmtpAddress, ForwardingAddress, DeliverToMailboxAndForward, WhenCreated | Format-List
Write-Host ("SMTP AUTH (SmtpClientAuthenticationDisabled): {0}  (null = theo cấu hình tenant; False = đang BẬT → có thể app/thiết bị gửi qua smtp.office365.com)" -f $cas.SmtpClientAuthenticationDisabled)

# ---------- 3. Quyền ----------
Write-Section '3. Ai được gửi bằng mailbox này'
$fa = Get-EXOMailboxPermission -Identity $Mailbox | Where-Object { $_.User -notlike 'NT AUTHORITY*' -and $_.User -notlike 'S-1-5*' }
$sa = Get-EXORecipientPermission -Identity $Mailbox | Where-Object { $_.Trustee -notlike 'NT AUTHORITY*' }
$sob = (Get-Mailbox -Identity $Mailbox).GrantSendOnBehalfTo
$fa  | Select-Object User, AccessRights | Format-Table -AutoSize
$sa  | Select-Object Trustee, AccessRights | Format-Table -AutoSize
if ($sob) { Write-Host "Send on Behalf: $($sob -join ', ')" }
$fa | Select-Object User, @{n='AccessRights';e={$_.AccessRights -join ','}} | Export-Csv (Join-Path $outDir 'perm_fullaccess.csv') -NoTypeInformation -Encoding UTF8
$sa | Select-Object Trustee, @{n='AccessRights';e={$_.AccessRights -join ','}} | Export-Csv (Join-Path $outDir 'perm_sendas.csv') -NoTypeInformation -Encoding UTF8

# ---------- 4. Inbox rules ----------
Write-Section '4. Inbox rules'
$rules = Get-InboxRule -Mailbox $Mailbox -IncludeHidden -ErrorAction SilentlyContinue
if ($rules) {
    $rules | Select-Object Name, Enabled, ForwardTo, ForwardAsAttachmentTo, RedirectTo, DeleteMessage, MoveToFolder, From, SubjectContainsWords |
        Format-Table -AutoSize -Wrap
    $rules | Select-Object Name, Enabled, @{n='ForwardTo';e={$_.ForwardTo -join ';'}}, @{n='RedirectTo';e={$_.RedirectTo -join ';'}}, DeleteMessage, MoveToFolder, Description |
        Export-Csv (Join-Path $outDir 'inbox_rules.csv') -NoTypeInformation -Encoding UTF8
    Write-Host 'Chú ý rule forward/redirect ra ngoài, rule xoá hoặc chuyển vào RSS/Archive — dấu hiệu bị chiếm.' -ForegroundColor Yellow
} else { Write-Host 'Không có inbox rule.' }

# ---------- 5. Message trace (gửi đi) ----------
Write-Section "5. Message trace mail gửi đi $Days ngày gần nhất"
$useV2 = [bool](Get-Command Get-MessageTraceV2 -ErrorAction SilentlyContinue)
$all = New-Object System.Collections.Generic.List[object]
$end = (Get-Date).ToUniversalTime()
$cur = $end.AddDays(-$Days)
while ($cur -lt $end) {
    $chunkEnd = $cur.AddDays(1); if ($chunkEnd -gt $end) { $chunkEnd = $end }
    if ($useV2) {
        $r = Get-MessageTraceV2 -SenderAddress $Mailbox -StartDate $cur -EndDate $chunkEnd -ResultSize 5000
    } else {
        $r = Get-MessageTrace -SenderAddress $Mailbox -StartDate $cur -EndDate $chunkEnd -PageSize 5000
    }
    if ($r) { $r | ForEach-Object { $all.Add($_) } }
    if (@($r).Count -ge 5000) { Write-Warning "Ngày $($cur.ToString('yyyy-MM-dd')) chạm 5000 dòng — kết quả có thể thiếu, chia nhỏ khoảng thời gian." }
    $cur = $chunkEnd
}
Write-Host "Tổng dòng (mỗi người nhận 1 dòng): $($all.Count)"

if ($all.Count -gt 0) {
    $rows = $all | Select-Object @{n='ReceivedLocal';e={$_.Received.ToLocalTime()}}, SenderAddress, RecipientAddress, Subject, Status, FromIP, Size, MessageId,
        @{n='External';e={ $d = ($_.RecipientAddress -split '@')[-1].ToLower(); -not ($InternalDomains -contains $d) }}
    $rows | Export-Csv (Join-Path $outDir 'trace_sent.csv') -NoTypeInformation -Encoding UTF8

    $msgCount = ($rows | Select-Object -ExpandProperty MessageId -Unique).Count
    $ext = ($rows | Where-Object External).Count
    Write-Host ("Số message: {0} | Số lượt người nhận: {1} | Ra ngoài: {2} ({3:P0})" -f $msgCount, $rows.Count, $ext, ($ext / [math]::Max(1, $rows.Count)))

    Write-Host "`n-- Theo ngày --"
    $rows | Group-Object { $_.ReceivedLocal.ToString('yyyy-MM-dd') } | Sort-Object Name | Select-Object Name, Count | Format-Table -AutoSize

    Write-Host '-- Top 10 giờ cao điểm --'
    $byHour = $rows | Group-Object { $_.ReceivedLocal.ToString('yyyy-MM-dd HH:00') } | Sort-Object Count -Descending | Select-Object -First 10 Name, Count
    $byHour | Format-Table -AutoSize

    Write-Host '-- Top 15 subject --'
    $rows | Group-Object Subject | Sort-Object Count -Descending | Select-Object -First 15 Count, Name | Format-Table -AutoSize -Wrap
    $rows | Group-Object Subject | Sort-Object Count -Descending | Select-Object Count, Name | Export-Csv (Join-Path $outDir 'top_subjects.csv') -NoTypeInformation -Encoding UTF8

    Write-Host '-- Top 15 domain người nhận --'
    $rows | Group-Object { ($_.RecipientAddress -split '@')[-1].ToLower() } | Sort-Object Count -Descending | Select-Object -First 15 Count, Name | Format-Table -AutoSize

    Write-Host '-- IP nguồn (FromIP) --'
    $rows | Group-Object FromIP | Sort-Object Count -Descending | Select-Object Count, Name | Format-Table -AutoSize

    Write-Host '-- Trạng thái --'
    $rows | Group-Object Status | Select-Object Count, Name | Format-Table -AutoSize
}

# ---------- 6. Ngưỡng outbound spam policy ----------
Write-Section '6. Outbound spam policy'
Get-HostedOutboundSpamFilterPolicy | Select-Object Name, IsDefault, RecipientLimitExternalPerHour, RecipientLimitInternalPerHour, RecipientLimitPerDay, ActionWhenThresholdReached, AutoForwardingMode |
    Format-Table -AutoSize
Get-HostedOutboundSpamFilterRule -ErrorAction SilentlyContinue | Select-Object Name, Priority, State, HostedOutboundSpamFilterPolicy, From, FromMemberOf, SenderDomainIs | Format-Table -AutoSize
Write-Host '0 = dùng giới hạn mặc định của dịch vụ (khoảng 10.000 người nhận/ngày, 30 message/phút mỗi mailbox).'

Write-Host "`nĐã xuất CSV vào: $outDir" -ForegroundColor Green
