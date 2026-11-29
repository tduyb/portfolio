// Theme — IT Ticket System theo tone contoso.com (23/11/2026)
// Nguồn màu: computed style trang chủ contoso.com (đọc qua Chrome 23/11/2026).
// Cách dùng: dán khối này vào App.OnStart, THAY dòng Set(PrimaryColor, RGBA(99, 155, 148, 1)) cũ.
// Sau đó App → … → Run OnStart, rồi sửa thuộc tính màu của control theo docs/theme-contoso.md.

// ===== Màu thương hiệu =====
Set(brandNavy,       RGBA(20, 38, 77, 1));      // #14264D  màu chính: header, tiêu đề, nút chính
Set(brandNavyHover,  RGBA(36, 60, 112, 1));     // #243C70  hover nút navy
Set(brandNavyDark,   RGBA(12, 25, 52, 1));      // #0C1934  pressed / đang chọn
Set(brandRed,        RGBA(191, 32, 38, 1));     // #BF2026  nhấn: bắt buộc (*), Cancel, cảnh báo
Set(brandRedHover,   RGBA(160, 24, 30, 1));     // #A0181E
Set(brandBg,         RGBA(240, 244, 252, 1));   // #F0F4FC  nền màn hình
Set(brandSurface,    RGBA(255, 255, 255, 1));   // #FFFFFF  card, form, gallery
Set(brandInputFill,  RGBA(247, 249, 254, 1));   // #F7F9FE  nền ô nhập (nhạt hơn brandBg)
Set(brandBorder,     RGBA(217, 217, 217, 1));   // #D9D9D9  viền, đường kẻ
Set(brandTint,       RGBA(20, 38, 77, 0.08));   // navy 8%: dòng gallery hover / được chọn
Set(brandText,       RGBA(20, 38, 77, 1));      // chữ chính (navy)
Set(brandTextMuted,  RGBA(20, 38, 77, 0.8));    // chữ phụ, nhãn (navy 80% — như body text của web)
Set(brandTextOnDark, RGBA(240, 244, 252, 1));   // chữ trên nền navy

// Giữ tên biến cũ để mọi control đang tham chiếu PrimaryColor tự đổi theo (nút My Tickets, Pickup...).
Set(PrimaryColor, brandNavy);

// Nút phụ (Unassigned Tickets — trước là cam đất RGBA(214,106,64,1)): dùng viền navy, nền trắng
// hoặc đỏ thương hiệu nếu muốn nổi bật. Xem docs/theme-contoso.md mục Home1.
Set(brandSecondary,  brandRed);

// Font: web dùng Futura (Power Apps không có) → dùng Font.'Segoe UI' (gần nhất, có sẵn mọi máy).
Set(brandFont, Font.'Segoe UI');
