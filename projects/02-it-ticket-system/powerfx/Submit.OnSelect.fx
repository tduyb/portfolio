// Màn hình newandedit — nút Submit (submit_15) — OnSelect (bản 09/12/2026 — thêm Approval)
// - 20/11/2026: thêm Classification (classselect), Category (catselect), System Related (sysreselect) — KHÔNG bắt buộc;
//   chỉ ghi khi có chọn (.Selected.Id không trống), không chọn thì để trống cho classifier / IT khi Pickup.
// - Requestor/On behalf of (ccvalue) không bắt buộc: trống = người tạo.
// - CC (ccinput) nhiều email cách nhau bằng ;
// - BU bắt buộc, kiểm tra theo .Id (cột Lookup).
// - Center: dropdown (centerselect) cho user trong gblCenterUsers, còn lại nhập tay (userlocation).
// - ID-gen: lấy số lớn nhất của năm hiện tại (+1), reset mỗi năm theo yearID (yyyy).
// - RID: 2026 = <country><BU><yyyy><xxxxx>; từ 01/01/2027 = <country><BU><yy><xxxx>.
// - 12/12/2026: ĐỔI định dạng từ 01/01/2027 → RID = <CountryCode><SeqNo>, vd. VN1, VN2…, MM1… (số chạy theo country, KHÔNG reset theo năm).
//   Cột mới CountryCode (Text) + SeqNo (Number), có index. SeqNo = max SeqNo của country + 1; sau khi tạo, nếu ticket khác (ID nhỏ hơn)
//   đã lấy cùng số (2 người Submit cùng lúc) thì ticket này lấy số mới. Country không tra được → "VN". Ticket 2026 giữ định dạng cũ.
//   ID-gen / yearID vẫn ghi như cũ (flow khác còn dùng).
// - 09/12/2026: Need approval (chỉ Services Request, khối ContApprHeader/ContApprDetail): kiểm tra 1–4 approver
//   (email hợp lệ, có trong M365, không phải requestor) + lý do; ticket tạo với Status "Pending Approval",
//   NeedApproval, ApprovalStatus Pending; ghi 1 dòng TicketApprovals → flow "IT Ticket System - Approval" tạo approval Teams.

If(
    newandeditform.Mode = FormMode.New,
    // ===== TẠO MỚI =====
    With(
        {
            _reqEmail: Lower(If(IsBlank(Trim(ccvalue.Text)), User().Email, Trim(ccvalue.Text))),
            _needAppr: ContApprHeader.Visible And apprNeedSelect.Selected.Value = "Yes",
            _apprs: Distinct(
                Filter(
                    ForAll(Split(Substitute(apprApprovers.Text, ",", ";"), ";"), Lower(Trim(ThisRecord.Value))),
                    !IsBlank(Value)
                ),
                Value
            )
        },
        If(
            IsBlank(priorityselect.Selected.Value) Or IsBlank(buselect.Selected.Id) Or IsBlank(If(gblUseCenterDropdown, centerselect.Selected.Value, userlocation.Text)) Or IsBlank(tickettitlev.Text),
            Notify("Please input all require data.", NotificationType.Error),
            !IsBlank(Trim(ccvalue.Text)) And Not(IsMatch(Trim(ccvalue.Text), Match.Email)),
            Notify("Requestor email is invalid.", NotificationType.Error),
            CountIf(Split(ccinput.Text, ";"), !IsBlank(Trim(Value)) And Not(IsMatch(Trim(Value), Match.Email))) > 0,
            Notify("CC email is invalid. Separate multiple emails with ;", NotificationType.Error),
            _needAppr And CountRows(_apprs) = 0,
            Notify("Please enter at least one approver email.", NotificationType.Error),
            _needAppr And CountRows(_apprs) > 4,
            Notify("Maximum 4 approvers.", NotificationType.Error),
            _needAppr And CountIf(_apprs, Not(IsMatch(Value, Match.Email))) > 0,
            Notify("Approver email is invalid. Separate multiple emails with ;", NotificationType.Error),
            _needAppr And _reqEmail in _apprs.Value,
            Notify("The requestor cannot be an approver of their own request.", NotificationType.Error),
            _needAppr And IsBlank(Trim(apprReason.Text)),
            Notify("Please enter the reason for approval.", NotificationType.Error),
            _needAppr And CountIf(_apprs, IsBlank(IfError(Office365Users.UserProfileV2(Value).mail, Blank()))) > 0,
            Notify("One or more approvers were not found in Microsoft 365. Please check the emails.", NotificationType.Error),
            With(
                {
                    // 10/12/2026: country theo Requestor/On behalf of (_reqEmail); không tra được thì theo người tạo
                    _myCountry: Coalesce(IfError(Office365Users.UserProfileV2(_reqEmail).country, Blank()), Office365Users.UserProfileV2(User().Email).country)
                },
                UpdateContext({
                    _newfmt: Year(Today()) >= 2027,
                    _newcc: Coalesce(LookUp(Country, country = _myCountry, Title), "VN"),
                    _newyearid: Text(Today(), "yyyy"),
                    _newid: Coalesce(
                        First(Sort(Filter(Tickets, yearID = Text(Today(), "yyyy")), 'ID-gen', SortOrder.Descending)).'ID-gen',
                        0
                    ) + 1
                });
                UpdateContext({
                    _newseq: If(
                        _newfmt,
                        Coalesce(First(Sort(Filter(Tickets, CountryCode = _newcc), SeqNo, SortOrder.Descending)).SeqNo, 0) + 1,
                        Blank()
                    )
                });
                With(
                    {
                        _t: IfError(
                            Patch(
                                Tickets,
                                Defaults(Tickets),
                                {
                                    Title: tickettitlev.Text,
                                    Descriptions: ticketdescv.Text,
                                    center: If(gblUseCenterDropdown, centerselect.Selected.Value, userlocation.Text),
                                    'ID-gen': _newid,
                                    yearID: _newyearid,
                                    Requestor: {
                                        '@odata.type': "#Microsoft.Azure.Connectors.SharePoint.SPListExpandedUser",
                                        Claims: "i:0#.f|membership|" & _reqEmail,
                                        Department: "",
                                        DisplayName: _reqEmail,
                                        Email: _reqEmail,
                                        JobTitle: "",
                                        Picture: ""
                                    },
                                    ccemail: Trim(ccinput.Text),
                                    BUs: buselect.Selected,
                                    Priority: priorityselect.Selected,
                                    classification: If(IsBlank(classselect.Selected.Id), Blank(), classselect.Selected),
                                    category: If(IsBlank(catselect.Selected.Id), Blank(), catselect.Selected),
                                    systemrelated: If(IsBlank(sysreselect.Selected.Id), Blank(), sysreselect.Selected),
                                    country: _myCountry,
                                    CountryCode: If(_newfmt, _newcc, Blank()),
                                    SeqNo: _newseq,
                                    RID: If(
                                        _newfmt,
                                        _newcc & _newseq,
                                        Concatenate(
                                            Coalesce(LookUp(Country, country = _myCountry, Title), ""),
                                            buselect.Selected.Value,
                                            _newyearid & Text(_newid, "00000")
                                        )
                                    )
                                },
                                newandeditform.Updates,
                                {
                                    Status: If(_needAppr, {Value: "Pending Approval"}, {Value: "Open"}),
                                    NeedApproval: _needAppr,
                                    ApprovalStatus: If(_needAppr, {Value: "Pending"}, Blank())
                                }
                            ),
                            Blank()
                        )
                    },
                    If(
                        IsBlank(_t),
                        Notify("Cannot create ticket. Please check Requestor email: " & _reqEmail, NotificationType.Error),
                        // Chống trùng số khi 2 ticket cùng country được tạo cùng lúc: ticket có ID lớn hơn lấy số mới
                        UpdateContext({_newticket: _t});
                        If(
                            _newfmt And First(Sort(Filter(Tickets, CountryCode = _newcc, SeqNo = _newseq), ID, SortOrder.Ascending)).ID <> _t.ID,
                            With(
                                {_s2: Coalesce(First(Sort(Filter(Tickets, CountryCode = _newcc), SeqNo, SortOrder.Descending)).SeqNo, 0) + 1},
                                UpdateContext({_newticket: Patch(Tickets, _t, {SeqNo: _s2, RID: _newcc & _s2})})
                            )
                        );
                        If(
                            _needAppr,
                            IfError(
                                Patch(
                                    TicketApprovals,
                                    Defaults(TicketApprovals),
                                    {
                                        Title: _newticket.RID,
                                        TicketID: _newticket.ID,
                                        RequestedBy: {
                                            '@odata.type': "#Microsoft.Azure.Connectors.SharePoint.SPListExpandedUser",
                                            Claims: "i:0#.f|membership|" & Lower(User().Email),
                                            Department: "",
                                            DisplayName: User().FullName,
                                            Email: Lower(User().Email),
                                            JobTitle: "",
                                            Picture: ""
                                        },
                                        Approvers: Concat(_apprs, Value, ";"),
                                        ApprovalType: {Value: apprType.Selected.Value},
                                        Justification: apprReason.Text,
                                        ExpiryDate: DateAdd(apprExpiry.Selected.Value, 23 * 60 + 59, TimeUnit.Minutes),
                                        ApprovalStatus: {Value: "Pending"},
                                        PrevTicketStatus: "Open"
                                    }
                                ),
                                Notify("Ticket " & _newticket.RID & " was created, but the approval request could not be saved. Please contact IT.", NotificationType.Error),
                                Notify("Ticket " & _newticket.RID & " created. The approval request will be sent via Teams in a few minutes.", NotificationType.Success)
                            ),
                            Notify("Ticket created successfully.", NotificationType.Success)
                        );
                        ResetForm(newandeditform)
                    )
                )
            )
        )
    ),
    // ===== CHỈNH SỬA =====
    If(
        IsBlank(priorityselect.Selected.Value) Or IsBlank(buselect.Selected.Id) Or IsBlank(If(gblUseCenterDropdown, centerselect.Selected.Value, userlocation.Text)) Or IsBlank(tickettitlev.Text) Or IsBlank(ticketdescv.Text),
        Notify("Please input all require data.", NotificationType.Error),
        !IsBlank(Trim(ccvalue.Text)) And Not(IsMatch(Trim(ccvalue.Text), Match.Email)),
        Notify("Requestor email is invalid.", NotificationType.Error),
        CountIf(Split(ccinput.Text, ";"), !IsBlank(Trim(Value)) And Not(IsMatch(Trim(Value), Match.Email))) > 0,
        Notify("CC email is invalid. Separate multiple emails with ;", NotificationType.Error),
        LookUp(Tickets, ID = GalGrid.Selected.ID, Status.Value) <> "Open",
        Notify("The ticket is processing, details cannot be changed anymore.", NotificationType.Error);
        ResetForm(newandeditform),
        With(
            {_reqEmail: Lower(If(IsBlank(Trim(ccvalue.Text)), GalGrid.Selected.Requestor.Email, Trim(ccvalue.Text)))},
            IfError(
                Patch(
                    Tickets,
                    LookUp(Tickets, ID = GalGrid.Selected.ID),
                    {
                        Title: tickettitlev.Text,
                        Descriptions: ticketdescv.Text,
                        center: If(gblUseCenterDropdown, centerselect.Selected.Value, userlocation.Text),
                        ccemail: Trim(ccinput.Text),
                        BUs: buselect.Selected,
                        Priority: priorityselect.Selected,
                        classification: If(IsBlank(classselect.Selected.Id), Blank(), classselect.Selected),
                        category: If(IsBlank(catselect.Selected.Id), Blank(), catselect.Selected),
                        systemrelated: If(IsBlank(sysreselect.Selected.Id), Blank(), sysreselect.Selected),
                        Requestor: {
                            '@odata.type': "#Microsoft.Azure.Connectors.SharePoint.SPListExpandedUser",
                            Claims: "i:0#.f|membership|" & _reqEmail,
                            Department: "",
                            DisplayName: _reqEmail,
                            Email: _reqEmail,
                            JobTitle: "",
                            Picture: ""
                        }
                    },
                    newandeditform.Updates
                ),
                Notify("Cannot update ticket. Please check Requestor email: " & _reqEmail, NotificationType.Error),
                Notify("Ticket updated successfully.", NotificationType.Success);
                ResetForm(newandeditform)
            )
        )
    )
)
