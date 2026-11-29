// Màn hình newandedit — nút Submit (submit_15) — OnSelect (bản 20/11/2026)
// - 20/11/2026: thêm Classification (classselect), Category (catselect), System Related (sysreselect) — KHÔNG bắt buộc;
//   chỉ ghi khi có chọn (.Selected.Id không trống), không chọn thì để trống cho classifier / IT khi Pickup.
// - Requestor/On behalf of (ccvalue) không bắt buộc: trống = người tạo.
// - CC (ccinput) nhiều email cách nhau bằng ;
// - BU bắt buộc, kiểm tra theo .Id (cột Lookup).
// - Center: dropdown (centerselect) cho user trong gblCenterUsers, còn lại nhập tay (userlocation).
// - ID-gen: lấy số lớn nhất của năm hiện tại (+1), reset mỗi năm theo yearID (yyyy).
// - RID: 2026 = <country><BU><yyyy><xxxxx>; từ 01/01/2027 = <country><BU><yy><xxxx>.

If(
    newandeditform.Mode = FormMode.New,
    // ===== TẠO MỚI =====
    If(
        IsBlank(priorityselect.Selected.Value) Or IsBlank(buselect.Selected.Id) Or IsBlank(If(gblUseCenterDropdown, centerselect.Selected.Value, userlocation.Text)) Or IsBlank(tickettitlev.Text),
        Notify("Please input all require data.", NotificationType.Error),
        !IsBlank(Trim(ccvalue.Text)) And Not(IsMatch(Trim(ccvalue.Text), Match.Email)),
        Notify("Requestor email is invalid.", NotificationType.Error),
        CountIf(Split(ccinput.Text, ";"), !IsBlank(Trim(Value)) And Not(IsMatch(Trim(Value), Match.Email))) > 0,
        Notify("CC email is invalid. Separate multiple emails with ;", NotificationType.Error),
        With(
            {
                _myCountry: Office365Users.UserProfileV2(User().Email).country,
                _reqEmail: Lower(If(IsBlank(Trim(ccvalue.Text)), User().Email, Trim(ccvalue.Text)))
            },
            UpdateContext({
                _newyearid: Text(Today(), "yyyy"),
                _newid: Coalesce(
                    First(Sort(Filter(Tickets, yearID = Text(Today(), "yyyy")), 'ID-gen', SortOrder.Descending)).'ID-gen',
                    0
                ) + 1
            });
            IfError(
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
                        RID: Concatenate(
                            Coalesce(LookUp(Country, country = _myCountry, Title), ""),
                            buselect.Selected.Value,
                            If(
                                Year(Today()) >= 2027,
                                Text(Today(), "yy") & Text(_newid, "0000"),
                                _newyearid & Text(_newid, "00000")
                            )
                        )
                    },
                    newandeditform.Updates
                ),
                Notify("Cannot create ticket. Please check Requestor email: " & _reqEmail, NotificationType.Error),
                Notify("Ticket created successfully.", NotificationType.Success);
                ResetForm(newandeditform)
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
