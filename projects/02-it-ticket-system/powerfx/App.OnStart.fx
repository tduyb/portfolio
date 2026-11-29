// App.OnStart — IT Ticket System - Live (cập nhật 18/11/2026)
// Sau khi sửa trong Studio: App → … → Run OnStart. User phải đóng/mở lại app mới nhận thay đổi.

Set(
    _userdomain,
    Lower(
        Last(
            ForAll(
                Split(User().Email, "@"),
                {Result: ThisRecord.Value}
            )
        ).Result
    )
);
// Phân quyền: admins → technicians → user
If(
    !IsBlank(LookUp(admins, person.Email = User().Email)),
    Set(_admin, true),
    If(
        !IsBlank(LookUp(technicians, person.Email = User().Email)),
        Set(_technician, true),
        Set(_user, true)
    )
);
// Theme contoso.com (23/11/2026) — trong app là MỘT dòng (dán qua Find & Replace); xem powerfx/Theme.fx.
// PrimaryColor giữ tên, nay = brandNavy (trước: xanh ngọc RGBA(99, 155, 148, 1)).
Set(brandNavy, RGBA(20, 38, 77, 1)); Set(brandNavyHover, RGBA(36, 60, 112, 1)); Set(brandNavyDark, RGBA(12, 25, 52, 1)); Set(brandRed, RGBA(191, 32, 38, 1)); Set(brandRedHover, RGBA(160, 24, 30, 1)); Set(brandBg, RGBA(240, 244, 252, 1)); Set(brandSurface, RGBA(255, 255, 255, 1)); Set(brandInputFill, RGBA(247, 249, 254, 1)); Set(brandBorder, RGBA(217, 217, 217, 1)); Set(brandTint, RGBA(20, 38, 77, 0.08)); Set(brandText, RGBA(20, 38, 77, 1)); Set(brandTextMuted, RGBA(20, 38, 77, 0.8)); Set(brandTextOnDark, RGBA(240, 244, 252, 1)); Set(PrimaryColor, brandNavy); Set(varCountry, "All"); Set(varNow, Now());
// FontSize
Set(FontHeaderText, Switch(Self.ActiveScreen.Size, ScreenSize.Small, 10, ScreenSize.Medium, 12, 14));
Set(FontHeader, Switch(Self.ActiveScreen.Size, ScreenSize.Small, 11, ScreenSize.Medium, 14, 20));
Set(FontTextvsLabel, Switch(Self.ActiveScreen.Size, ScreenSize.Small, 6, ScreenSize.Medium, 9, 11));
Set(FontButton, Switch(Self.ActiveScreen.Size, ScreenSize.Small, 10, ScreenSize.Medium, 12, 14));

// Menu Tab
ClearCollect(
    ColMenuData,
    [
        {Name: "🏠 Home", Action: "Navigate", Screen: Home1, URL: ""},
        {Name: "🧾 Report", Action: "Navigate", Screen: ScreenReport, URL: ""},
        {
            Name: If(_admin = true Or _technician = true, "⚙ Ticket Settings", "⚙ Ticket Properties"),
            Action: "Navigate",
            Screen: Administrationscreen,
            URL: ""
        },
        {
            Name: "🌐 Hubspot",
            Action: "Launch",
            Screen: Blank(),
            URL: "https://app.hubspot.com/login?hubs_signup-url=www.hubspot.com/&hubs_signup-cta=homepage-nav-login&hubs_content=www.hubspot.com/&hubs_content-cta=homepage-nav-login"
        },
        {Name: "🌐 Acumatica", Action: "Launch", Screen: Blank(), URL: "https://contoso.acumatica.com/Frames/Login.aspx"},
        {Name: "🌐 Superset", Action: "Launch", Screen: Blank(), URL: "https://dashboard.contoso.com/login/"}
    ]
);

// Center dropdown: user trong danh sách chọn Center từ dropdown, user khác nhập tay
// Email viết chữ thường. Lưu ý: itticketsystem có tạo ticket cho Myanmar → cân nhắc bỏ khỏi danh sách.
Set(
    gblCenterUsers,
    [
        "admin1@contoso.com",
        "admin2@contoso.com",
        "servicedesk@contoso.com"
    ]
);
Set(gblUseCenterDropdown, Lower(User().Email) in gblCenterUsers);
Set(
    gblCenters,
    [
        "Headquarter Office",
        "Center 01",
        "Center 02",
        "Center 03",
        "Nationwide"
    ]
);

// Bộ lọc Home1: "All" | "My" | "Unassigned"
Set(varTicketView, "All")
