"""IT Ticket Classifier v4 - phân loại theo sheet Catalogue-VN của "GROUP - IT Service Catalogue".

Rule engine thuần Python (chỉ dùng thư viện chuẩn), không dùng AI.

    from classifier_v4_catalogue_vn import classify_ticket
    result = classify_ticket(title, description)

Dữ liệu catalogue nằm trong catalogue_vn.json (tạo bằng build_catalogue.py), đặt cùng thư mục.
Mỗi rule trỏ tới một dòng catalogue theo cột "No."; các trường Service name, Application name,
Request Type, Ticket Type, SLA, Main responsible luôn lấy nguyên văn từ catalogue.
Ticket không khớp rõ ràng một dòng nào thì trả Manual Review, không đoán.
"""
import json
import re
import unicodedata
from pathlib import Path

VERSION = "4.8"
SOURCE = "Catalogue-VN Rule Engine"
CATALOGUE_FILE = Path(__file__).with_name("catalogue_vn.json")

CONFIDENCE_RULE = 0.95      # khớp rule cụ thể
CONFIDENCE_DEFAULT = 0.75   # chỉ nhận ra ứng dụng, lấy dòng duy nhất/gần nhất của ứng dụng đó
CONFIDENCE_DESCRIPTION = 0.70   # tiêu đề không đủ, phải dựa vào phần mô tả (dễ nhiễu hơn)

# ---------------------------------------------------------------------------
# Catalogue
# ---------------------------------------------------------------------------

with open(CATALOGUE_FILE, encoding="utf-8") as _f:
    CATALOGUE = {entry["no"]: entry for entry in json.load(_f)}

# ---------------------------------------------------------------------------
# Classification (8 Service Domain) và Category (4 Ticket Type)
# ---------------------------------------------------------------------------

# Nhãn đúng như list Classifications trên SharePoint.
D01 = "01. Software & Business Applications"
D02 = "02. Data & BI"
D03 = "03. Identity & Access Management"
D04 = "04. End User & Workplace Services"
D05 = "05. Infrastructure, Connectivity & Communication Services"
D06 = "06. Cybersecurity & Privacy"
D07 = "07. IT Admin & Asset management"
D08 = "08. IT Projects & Site enablement"

# Ticket Type của catalogue -> Title trong list Categories trên SharePoint.
# Nếu SharePoint viết khác (ví dụ "Services Request") thì chỉ cần sửa vế phải ở đây.
CATEGORY_LABELS = {
    "Incident": "Incident",
    "Service Request": "Service Request",
    "Problem": "Problem",
    "Special Approval": "Special Approval",
}

# Thứ tự ưu tiên: số dòng -> ứng dụng -> Main responsible -> Service name.
DOMAIN_BY_NO = {
    # Tài khoản, mật khẩu, 2FA, quyền truy cập, thành viên nhóm -> 03
    3: D03, 4: D03, 13: D03, 20: D03, 21: D03, 22: D03, 26: D03, 27: D03, 31: D03, 33: D03,
    47: D03, 51: D03, 53: D03, 55: D03, 65: D03, 114: D03,
    162: D03, 163: D03, 164: D03, 170: D03, 171: D03, 177: D03,
    # License -> 07
    15: D07, 35: D07, 50: D07,
    # Tích hợp 3CX - HubSpot -> 01
    52: D01,
    # Cài phần mềm, NSE tại center -> 01
    69: D01, 73: D01, 74: D01, 76: D01,
    # Mạng tại thiết bị/center -> 05
    67: D05, 78: D05,
}
DOMAIN_BY_APPLICATION = {
    "3CX": D05, "SMS": D05, "Outlook(Mail)": D05, "Microsoft Teams": D05,
    "OneDrive / Sharepoint": D05, "OneDrive Sharepoint": D05,
    "Bitdefender": D06, "Cybersecurity": D06,
    "Superset": D02,
    "Personal Computing": D04, "Location devices": D04,
}
DOMAIN_BY_RESPONSIBLE = {
    "Network & Infrastructure": D05,
    "Network & Security": D06,
}
DOMAIN_BY_SERVICE = {
    "IT Admin & Asset management": D07,
    "IT Develoment": D08,
}
# PIC mặc định theo Classification (flow có thể dùng thẳng trường "Suggested PIC").
PIC_BY_CLASSIFICATION = {
    D06: "security.lead@contoso.com",
}

# Loại ticket đã thống nhất cách xếp nhưng Catalogue-VN chưa có dòng tương ứng:
# vẫn tự phân loại (không Manual Review), chỉ để trống Request Type / SLA / Catalogue No.
DOMAIN_ONLY = {
    "SECURITY": {
        "Classification": D06, "Ticket Type": "Incident",
        "Service name": "IT Services", "Application name": "Cybersecurity",
        "Main responsible": "Network & Security",
        "Reason": "Sự cố bảo mật (phishing, email độc hại...) - chưa có dòng trong Catalogue-VN",
    },
    "M365_PROFILE": {
        "Classification": D03, "Ticket Type": "Service Request",
        "Service name": "Business Services", "Application name": "Outlook(Mail)",
        "Main responsible": "IT Support Technician",
        "Reason": "Đổi thông tin tài khoản Microsoft 365 - chưa có dòng trong Catalogue-VN",
    },
    "CONNECT_DEVICE": {
        "Classification": D05, "Ticket Type": "Service Request",
        "Service name": "IT Services", "Application name": "Local network",
        "Main responsible": "Network & Infrastructure",
        "Reason": "Kết nối thiết bị vào mạng/internet - chưa có dòng trong Catalogue-VN",
    },
}

# Không thuộc phạm vi IT -> Manual Review kèm lý do rõ ràng.
OUT_OF_IT_SCOPE = "laminator*|may ep plastic"

DOMAIN_DEFAULT = D01   # ứng dụng nghiệp vụ: HubSpot, Creatio, Acumatica, NSE, Office...


def service_domain(entry):
    if entry["no"] in DOMAIN_BY_NO:
        return DOMAIN_BY_NO[entry["no"]]
    if entry["application_name"] in DOMAIN_BY_APPLICATION:
        return DOMAIN_BY_APPLICATION[entry["application_name"]]
    if entry["main_responsible"] in DOMAIN_BY_RESPONSIBLE:
        return DOMAIN_BY_RESPONSIBLE[entry["main_responsible"]]
    if entry["service_name"] in DOMAIN_BY_SERVICE:
        return DOMAIN_BY_SERVICE[entry["service_name"]]
    return DOMAIN_DEFAULT


# ---------------------------------------------------------------------------
# System Related (cột "System Related" trên IT Ticket System)
# ---------------------------------------------------------------------------

# Giá trị hợp lệ: các hệ thống Tier 1 trong list SystemInventory (file Tier_SystemInventory_import.xlsx).
# Hệ thống không thuộc Tier 1 (Bitdefender, 3CX, CCTV, AdGuard DNS, FAST...) trả "Other".
SYSTEM_INVENTORY = [
    "Acumatica", "AWS", "BetterHR", "ClickUp", "Creatio", "Cloudflare", "Boldsign", "Hubspot", "M365",
    "Microsoft system (AD, DHCP)", "NSE", "Scoolcode", "Superset", "Vanguard", "Zapier",
    "Bubble Commercial", "Other",
]
SYSTEM_OTHER = "Other"

# 1) Theo Application name của dòng catalogue đã khớp.
SYSTEM_BY_APPLICATION = {
    "Acumatica": "Acumatica",
    "Creatio": "Creatio",
    "HubSpot": "Hubspot",
    "NSE Dashboard": "NSE",
    "Scoolcode": "Scoolcode",
    "Superset": "Superset",
    "ALEX/BUBBLE": "Bubble Commercial",
    "Outlook(Mail)": "M365",
    "Microsoft Teams": "M365",
    "OneDrive Sharepoint": "M365",
    "Office 365 Suite ( Word , Excel , Powerpoint,..)": "M365",
    "Microsoft Bookings": "M365",
    "Power Automation": "M365",
    "AD Services": "Microsoft system (AD, DHCP)",
}

# 2) Nếu ứng dụng chưa có ở bảng trên: tìm tên hệ thống trong tiêu đề, rồi mới đến tiêu đề + mô tả.
#    Xét từ trên xuống, hệ thống cụ thể trước, M365 và Microsoft system sau cùng.
SYSTEM_KEYWORDS = [
    ("Acumatica", "acumatica"),
    ("BetterHR", "betterhr|better hr"),
    ("ClickUp", "clickup|click up"),
    ("Creatio", "creatio"),
    ("Cloudflare", "cloudflare|cloudflared"),
    ("Boldsign", "boldsign|bold sign"),
    ("Zapier", "zapier"),
    ("Vanguard", "vanguard"),
    ("Hubspot", "hubspot|hub spot|huspot"),
    ("Superset", "superset|super set"),
    ("Scoolcode", "scoolcode|schoolcode|scool code"),
    ("NSE", "nse"),
    ("Bubble Commercial", "bubble"),
    ("AWS", "aws|amazon web services|ec2|s3 bucket|iam role*"),
    ("Microsoft system (AD, DHCP)", "active directory|ad account*|ad user*|domain controller|domain account*|"
                                    "dhcp|gpo|group policy|file server|shared folder*|network drive|mapped drive"),
    ("M365", "m365|microsoft 365|office 365|office365|o365|outlook|exchange|teams|ms teams|sharepoint|"
             "share point|onedrive|one drive|entra|azure ad|power automate|power apps|powerapps|"
             "ms bookings|microsoft bookings|defender|mailbox*|group mail|distribution list"),
]


def system_related(title, description, application=None):
    """Trả về một giá trị trong SYSTEM_INVENTORY."""
    if application in SYSTEM_BY_APPLICATION:
        return SYSTEM_BY_APPLICATION[application]
    # Tiêu đề trước: mô tả hay nhắc tới hệ thống khác (ví dụ link, chữ ký email).
    for text in (normalize(title), normalize(f"{title or ''} {description or ''}")):
        for system, keywords in SYSTEM_KEYWORDS:
            if has(text, keywords):
                return system
    return SYSTEM_OTHER


# ---------------------------------------------------------------------------
# Chuẩn hóa văn bản và so khớp từ khóa
# ---------------------------------------------------------------------------

_NEGATIONS = [
    (r"\b(can['’]?t|can not|couldn['’]?t|could not|unable to|not able to|"
     r"khong the|ko the|khong duoc|ko duoc)\b", " cannot "),
    (r"\b(doesn['’]?t|don['’]?t|does not|do not|isn['’]?t|is not|aren['’]?t|are not|"
     r"won['’]?t|will not|didn['’]?t|did not|khong|ko)\b", " not "),
]


def normalize(text):
    """Chữ thường, bỏ dấu tiếng Việt, gom phủ định, bỏ ký tự đặc biệt."""
    text = (text or "").lower().replace("đ", "d")
    text = unicodedata.normalize("NFD", text)
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    for pattern, replacement in _NEGATIONS:
        text = re.sub(pattern, replacement, text)
    text = re.sub(r"[^a-z0-9+#]+", " ", text)
    return " " + " ".join(text.split()) + " "


_PATTERN_CACHE = {}


def _compile(keywords):
    """"a|b c|inst*" -> regex khớp nguyên từ; dấu * ở cuối nghĩa là khớp tiền tố."""
    if keywords not in _PATTERN_CACHE:
        parts = []
        for keyword in keywords.split("|"):
            keyword = keyword.strip()
            prefix = keyword.endswith("*")
            body = r"\s+".join(re.escape(word) for word in keyword.rstrip("*").split())
            parts.append(body + (r"[a-z0-9]*" if prefix else ""))
        _PATTERN_CACHE[keywords] = re.compile(
            r"(?<![a-z0-9])(?:" + "|".join(parts) + r")(?![a-z0-9])")
    return _PATTERN_CACHE[keywords]


def has(text, keywords):
    return bool(_compile(keywords).search(text))


def has_all(text, *groups):
    """Mọi nhóm đều phải khớp; nhóm bắt đầu bằng "!" nghĩa là KHÔNG được khớp."""
    for group in groups:
        if group.startswith("!"):
            if has(text, group[1:]):
                return False
        elif not has(text, group):
            return False
    return True


PROBLEM = ("cannot|not working|not work|not respond*|error*|fail*|issue*|problem*|trouble*|broken|"
           "down|crash*|stuck|stucking|freez*|frozen|hang|hanging|hangs|bi loi|loi|hu|hong|bi do|"
           "bi treo|treo may|not hoat dong|not vao|white screen|blank screen|blank|not load*|not function*|"
           "malfunction*|brozen|check my laptop|check my pc|check my computer")
DEVICE = ("laptop*|pc|pcs|computer*|desktop*|notebook|macbook|imac|workstation|may tinh|"
          "may ban|device*|thiet bi")
INSTALL = "install*|reinstall*|uninstall*|setup|set up|cai dat|cai lai|cai giup|cai phan mem|go cai"
ACCOUNT = "account*|user|users|tai khoan"
CREATE = "create|creating|new|add|open|register|tao|cap|arrange|provide|need|request"
LOGIN = "login|log in|logon|sign in|signin|signing in|dang nhap|locked|lock"
PASSWORD = "password*|passcode|mat khau|pass"
PERMISSION = "permission*|access|grant|authoriz*|share|sharing|phan quyen|cap quyen|quyen"

# ---------------------------------------------------------------------------
# Rule
# ---------------------------------------------------------------------------
# Mỗi nhóm: (tên, từ khóa nhận diện hoặc None, [(No., nhóm từ khóa 1, nhóm 2, ...)], dòng mặc định)
# - Nhóm từ khóa bắt đầu bằng "!" là điều kiện loại trừ.
# - Nhóm được xét theo thứ tự; trong nhóm, rule đầu tiên có mọi nhóm từ khóa đều khớp sẽ thắng.
# - "Dòng mặc định" (số hoặc None): dùng khi nhận ra ứng dụng nhưng không rule nào khớp.
#   None nghĩa là trả Manual Review kèm thông tin ứng dụng.

HUBSPOT_RULES = [
    (52, "3cx"),
    (133, "cancel*", "contract*"),
    (134, "cancel*", "suspen*"),
    (149, "reopen*|re open*", "terminat*"),
    (161, "terminat*", "non extension|not extend*|not extension"),
    (135, "cancel*|xoa|huy|go|remove", "terminat*"),
    (136, "cancel*", "payment*"),
    (137, "cancel*", "promotion*"),
    (138, "cancel*", "information chang*|info chang*|change information|changed request"),
    (139, "cancel*", "deposit*|collection*"),
    (140, "receiver*|recipient*", "email*|mail"),
    (141, "remind*"),
    (142, "retrieve|download|get", "document*|contract*", "sign*"),
    (143, "discount*"),
    (144, "reassign*|owner", "cleared|mistake|removed|reassign*"),
    (169, "secondary getter"),
    (146, "caller|getter", "incorrect|wrong|mistake"),
    (145, "caller|getter"),
    (148, "course start date|start date", "outside|commercial rule*|special"),
    (147, "course start date|start date|start day"),
    (150, "close date"),
    (151, "payment schedule"),
    (153, "payment plan"),
    (152, "seller"),
    (155, "extra month*"),
    (156, "referral*"),
    (157, "auto extension|autoextension"),
    (159, "30 7|end date window|days before end date"),
    (160, "remove show"),
    (158, "create|creating|support", "deal*"),
    (163, "2fa|mfa|two factor|authenticator"),
    (166, "promotion*"),
    (165, "report*|dashboard*"),
    (162, ACCOUNT, "create|creating|new|setup|set up|deactiv*|disable|arrange|tao"),
    (164, LOGIN + "|" + PASSWORD),
    (168, "pending|where|status of"),
    (168, "check|kiem tra", "deal*|case*"),
    (167, "rule*|procedure*|policy", "question*|ask|clarif*|special case*"),
]

CREATIO_RULES = [
    (172, "loss|lost"),
    (173, "product group"),
    (174, "account name"),
    (175, "contract", "category|type"),
    (176, "opportunit*", "category|type"),
    (177, ACCOUNT, "create|creating|new|setup|set up|deactiv*|disable|arrange|tao"),
    (171, LOGIN + "|" + PASSWORD),
]

THREECX_RULES = [
    (52, "hubspot"),
    (11, "blacklist*|black list*"),
    (7, "change|move|moving|relocate|chuyen|doi", "telephone*|desk phone*|ip phone*|deskphone*|dien thoai ban|phone"),
    (3, ACCOUNT + "|extension*", "create|creating|creation|new|tao|arrange|move"),
    (5, "group call|ring group|show call|queue*|call group|group|groups"),
    (10, "record*|ghi am"),
    (8, "report*"),
    (9, "telephone*|desk phone*|ip phone*|deskphone*|dien thoai ban"),
    (3, ACCOUNT + "|extension*", "create|creating|new|add|tao|arrange|request|move"),
    (4, PASSWORD + "|username|" + LOGIN),
    (6, "call|calls|calling|goi", PROBLEM + "|unstable|check|kiem tra"),
    (2, INSTALL + "|configure|config|invitation|invite|link|phone|mobile|qr"),
    (3, ACCOUNT),
    (6, "hotline*|call|calls|calling|goi|dial*|outbound|inbound"),
    (1, PROBLEM),
]

OUTLOOK_RULES = [
    (27, "2fa|mfa|two factor|authenticator|multi factor"),
    (20, "group mail|groupmail|mail group|distribution list|distribution group|dl|group email|email group"),
    (28, "trace|unblock*|quarantin*|blocked|block|release|spam|junk"),
    (24, "calendar*|lich"),
    (20, "mailbox*", "access|add|shared|share|grant"),
    (26, "domain", "migrate|change|move"),
    (26, "alias*"),
    (26, "create|creating|new|tao|open", "email*|mail|mailbox*|outlook account|microsoft 365 account|m365 account|office 365 account"),
    (25, "create|creating|new|tao", "team|teams|group|m365 group"),
    (21, PASSWORD, "reset|forgot|forget|change|expired|quen|doi"),
    (22, LOGIN + "|" + PASSWORD),
    (23, "send*|receiv*|recall*|deliver*|bounce*|undeliver*|gui|nhan|attachment*"),
    (19, PROBLEM),
]

TEAMS_RULES = [
    (69, INSTALL),
    (34, "meeting room*|room"),
    (31, "owner*|member*|ownership"),
    (30, "channel*|group*", "add|remove|create|delete|new|them|xoa"),
    (33, LOGIN + "|" + PASSWORD),
    (32, "meeting*|webinar*|invite*|recording*|hop"),
    (29, PROBLEM),
]

GROUPS = [
    # ---- Cảnh báo tự động từ hệ thống giám sát (xét đầu tiên)
    ("OpenVAS", "openvas", [], 112),
    ("Defender", "defender", [
        (108, "bitdefender", "phishing"),
        ("SECURITY", "email|mail", "removed|reported|phish*|junk|campaign|malicious"),
        ("SECURITY", "phish*"),
    ], 113),
    ("Backup job", "backup job|backup success|backup error|backup warning|backup failed|replication job", [], 110),
    ("Zabbix", "unavailable by icmp ping|website status|event id", [
        (60, "ftth|ill|isp|vnpt|viettel|fpt|cmc", "icmp ping"),
    ], 99),

    # ---- Ứng dụng do Technical Product Support / Data Engineer phụ trách
    ("HubSpot", "hubspot|hub spot|huspot|sub source*|ssl 3|sub sources|getter|lead distribution|deal|deals", HUBSPOT_RULES, None),
    ("Creatio", "creatio", CREATIO_RULES, None),
    ("Superset", "superset|super set", [
        (58, PERMISSION + "|role*"),
        (57, ACCOUNT + "|acc|" + LOGIN),
    ], None),

    # ---- Bảo mật (xét trước các ứng dụng khác để virus/phishing không bị lấn)
    ("Bitdefender", "bitdefender|antivirus|anti virus|virus*|malware|trojan|ransomware|infected", [
        (105, "bitdefender|antivirus|anti virus", INSTALL),
        (106, "policy|policies|group"),
        (107, "security report*|status report*|weekly report*|monthly report*"),
    ], 108),
    ("Cybersecurity", "vulnerabilit*|pentest|penetration test|security scan|compromised|hacked|"
                      "account takeover|unauthorized login|suspicious login|suspicious sign in", [
        (112, "vulnerabilit*|pentest|penetration test|security scan"),
    ], 113),

    # ---- Máy in (xét sớm để "scan to email", "toner" không bị nhóm khác lấn)
    ("Printer", "printer*|may in|photocopy|toner*|cartridge*|catridge*|muc in|drum|printing|pritings|print|prints", [
        (123, "toner*|cartridge*|catridge*|muc in|drum|ink|refill"),
        (123, "purchase*|pr|buy|buying|mua|quotation|bao gia"),
        (66, "quota|limit*|times|color printing|colour printing"),
        (70, INSTALL + "|add|connect*|map|ket noi"),
        (66, PROBLEM + "|jam*|ket giay|check"),
    ], None),

    # ---- Communication Services
    ("3CX", "3cx|softphone|hotline*|desk phone*|ip phone*|deskphone*|telephone*|dien thoai ban|calling account*", THREECX_RULES, None),
    ("SMS", "sms|brandname|vietguys", [
        (128, "purchase*|pr|buy|mua|quotation"),
        (13, ACCOUNT),
        (14, "report*"),
    ], 12),

    # ---- Ứng dụng nghiệp vụ theo BU
    ("Microsoft Bookings", "bookings|booking page|ms booking|microsoft booking", [
        (35, "license*"),
        (36, "double|overlap*|duplicate*|trung lich"),
    ], 37),
    ("NSE", "nse|student*|hoc vien|hoc sinh|wallstreetenglish|prospect test|bai test|link test|placement test*", [
        (170, "nse", ACCOUNT, "staff|ec|coach|employee*"),
        (40, "placement test*|placement|prospect test|bai test|link test"),
        (38, "sound|mic|microphone|audio|micro|am thanh"),
        (170, "nse", ACCOUNT, "create|creating|creation|new|setup|set up|deactiv*|disable|tao|staff"),
        (76, "nse", "loading|keep load*|spinning"),
        (74, LOGIN + "|" + PASSWORD + "|" + ACCOUNT),
        (73, "nse", "open|website|web|access|cannot"),
        (39, "student*|hoc vien|wallstreetenglish", "website|web|lesson*|ml|study|learn*|truy cap|trang hoc"),
    ], None),
    ("Scoolcode", "scoolcode|schoolcode|scool code", [
        (42, "learn*|lesson*|course*|class"),
    ], 41),
    ("ALEX/BUBBLE", "alex|bubble", [
        (43, "plugin*|plug in|extension|" + INSTALL),
        (44, "camera|webcam"),
        (45, "record*|audit*"),
    ], None),
    ("Brain CRM", "brain|brain crm", [
        (114, "vpn"),
        (47, ACCOUNT, "create|creating|new|tao|arrange|request"),
    ], 46),
    ("Acumatica", "acumatica", [], 49),
    ("Lucid Chart", "lucid|lucidchart", [], 51),
    ("Design App", "canva|adobe|photoshop|illustrator|figma|capcut|premiere|indesign|"
                   "lightroom|after effects|coreldraw|krita|design software|design app", [
        (50, ACCOUNT + "|license*"),
    ], 117),
    ("Power Automation", "power automate|power automation|flow|flows", [], 56),

    # ---- Camera
    ("CCTV", "cctv|camera*|record export|export record|xuat record|trich xuat", [
        (66, DEVICE, PROBLEM, "!cctv"),
        (111, "export*|xuat|trich xuat|footage|record|recording*|playback|review"),
        (82, PERMISSION + "|view|xem"),
    ], None),

    # ---- Mạng do Network & Infrastructure phụ trách
    ("VPN", "vpn|forticlient", [], 104),
    ("Firewall", "firewall|whitelist*|white list*|unblock website|blocked website|block website|"
                 "allow website|open port|web filter", [
        (92, "create|add|new|allow|whitelist*|white list*|open|unblock"),
    ], 93),

    # ---- Microsoft 365
    ("OneDrive / Sharepoint", "onedrive|one drive|sharepoint|share point|document center", [
        (54, "create|delete|new|remove|tao|xoa", "site*|folder*|library|thu muc"),
        (55, PROBLEM),
        (53, PERMISSION + "|add|member*|contributor|role"),
    ], None),
    ("Microsoft Teams", "teams|ms teams|microsoft teams", TEAMS_RULES, None),
    ("Team", "team", [
        (31, "owner*|member*|ownership"),
        (30, "channel*", "add|remove|create|delete|new|them|xoa"),
    ], None),
    ("AD Services", "active directory|ad account|ad user|domain account|domain user|gpo|"
                    "group policy|shared folder*|share folder*|file server|network drive|"
                    "mapped drive|o mang", [
        (96, "gpo|group policy"),
        (95, "audit|clean up|cleanup|inactive|outdated"),
        (64, "create|new|tao", "shared folder*|share folder*|folder*"),
        (97, PERMISSION),
        (63, "group*|ou"),
    ], 62),
    ("Union list", "cong doan|trade union", [
        (20, "thanh vien|member*|danh sach|list"),
    ], None),
    ("M365 profile", "display name|ten hien thi", [], "M365_PROFILE"),
    ("Onboarding", "onboarding|on boarding|new employee*|new staff|new hire*|new joiner*|nhan vien moi", [
        (26, "email*|mail|mailbox*|account*|microsoft 365|m365|office 365"),
        (83, DEVICE),
    ], 26),
    ("Outlook(Mail)", "outlook|email*|e mail*|mail|mails|mailbox*|group mail|distribution list|alias*|"
                      "microsoft 365 account|m365 account|office 365 account|microsoft account|2fa|mfa|authenticator", OUTLOOK_RULES, None),
    ("Group membership", "group", [
        (20, "add|remove|move|them|xoa"),
    ], None),
    ("Password", PASSWORD, [
        (65, DEVICE + "|windows"),
        (21, "reset|forgot|forget|expired|change|unlock|quen|doi"),
    ], None),
    ("Office 365 Suite", "word|excel|powerpoint|office 365|office365|microsoft office|ms office|o365|office license*|a3 license*|license a3", [
        (15, "license*"),
        (16, INSTALL),
        (18, "save|saving|luu"),
    ], 17),

    # ---- IT Admin & Asset management, IT Development
    ("Purchase", "purchase request*|purchase|pr|buy|buying|mua|quotation|bao gia", [
        (123, "printer*|toner*|cartridge*|may in|muc in"),
        (124, "software|license*|subscription*|phan mem"),
        (125, "internet"),
        (126, "cloud storage|storage"),
        (127, "telephone*|phone*"),
        (122, "maintenance|repair*|bao tri|sua chua"),
        (120, DEVICE + "|monitor*|equipment"),
    ], 121),
    ("Payment", "it payment|monthly payment|invoice*|hoa don|thanh toan", [], 119),
    ("Asset", "handover|hand over|ban giao|return laptop|return device|return the laptop|"
              "asset*|serial number|device information|thong tin thiet bi|inventory", [
        (131, "asset*", "report*"),
        (130, "serial number|device information|asset information|thong tin thiet bi|inventory"),
        (129, DEVICE + "|equipment|return laptop|return device|return the laptop"),
    ], None),
    ("Expansion Project", "new center|new centre|renovat*|center opening|terminate center|"
                          "close center|center closure|trung tam moi", [], 132),

    # ---- Mạng (phần còn lại)
    ("Network", None, [
        (60, "isp|fpt|viettel|vnpt|cmc telecom|leased line", "internet|line|outage|duong truyen|down"),
        (103, "new desk*|new room*|new seat*|new office", "network|lan|port|cable*|mang"),
        (101, "cabling|network cable*|lan cable*|patch cord*|day mang"),
        (102, "restart|reboot|khoi dong lai", "switch|router|modem|access point"),
        (94, "wifi|wi fi|wireless network", "password|guest|grant|provide|configure|setup|set up|mat khau|cap|request", "!" + PROBLEM),
        (61, "wifi|wi fi|wireless network|wireless connection|lan|ethernet|local network|mang lan|access point"),
        (78, "internet|mang", "center|centre|classroom*|class room*|trung tam|lop hoc"),
        (59, "internet", "slow|cannot|not|down|disconnect*|unstable|cham|rot|mat|no internet|" + PROBLEM),
        (59, "no internet|mat mang|rot mang|network down|network is down"),
        ("CONNECT_DEVICE", "connect|ket noi", "to the internet|to internet|vao mang|vao internet"),
    ], None),

    # ---- Máy chủ
    ("Data Center", "data center|datacenter|server room|vm|virtual machine*|server|rack|ups", [
        (109, "vm|virtual machine*|server", "new|install*|create|deploy*|provision*|tao"),
    ], 110),

    # ---- Cài phần mềm
    ("Display content", "poster*|standee|displaying devices|tv materials|tv screens|promotion update", [], 77),
    ("Presentation screen", "presentation screen*", [], 87),
    ("Software", INSTALL + "|unzip|rar|zip|winrar|7zip|7 zip|extract|giai nen|prepare", [
        (83, "setup|set up|prepare", DEVICE, "!app|application|software|install*|office|printer*|scan"),
        (70, "scan"),
        (70, "printer*|may in"),
        (115, "finance|accounting|tax|misa|htkk|itaxviewer|ke toan|thue"),
        (116, "hr software|hr app|payroll|hrm|nhan su|timekeeping|cham cong"),
        (118, "3rd party|third party"),
    ], 69),

    ("Software update", "update|updating|upgrade", [
        (69, "app|application|software|phan mem", "!" + DEVICE, "!lead*|deal*|data"),
    ], None),

    # ---- Thiết bị: Personal Computing, Location devices
    ("Devices", None, [
        (72, "blue screen|black screen|bsod|man hinh xanh|man hinh den"),
        (75, "flicker*|stripe*|striped|nhap nhay|soc|bi soc|lines on the screen|lines on screen"),
        (71, "cannot turn on|not turn on|not turning on|not power on|not powering on|no power|"
             "not boot*|cannot boot|cannot start|not start*|not len nguon|not bat|"
             "mo not len|bat not len|khoi dong not len|not mo duoc|not bat duoc|not mo len"),
        (66, DEVICE, "freez*|frozen|stuck|stucking|not respond*|hang|hanging|hangs|bi do|bi treo|treo may"),
        (66, "print|printing|scan|scanner|scanning", PROBLEM),
        (81, "mic|microphone|micro", PROBLEM),
        (66, "bluetooth|touchpad|battery|pin"),
        (87, "repair|sua chua|sua", DEVICE + "|tablet*|screen|may tinh"),
        (80, "speaker*|loa|talking pen"),
        (91, "full storage|fully storage|out of storage|storage is full|free up space|merge drives"),
        (79, "clean up|cleanup|low performance|clear cache"),
        (88, "charger*|adapter*|sac"),
        (80, "mouse|mouses|mice|keyboard*|headphone*|headset*|hdmi|webcam*|chuot|ban phim|tai nghe"),
        (91, "upgrade*|nang cap|full disk|disk full|disk is full|out of space|low disk|storage full|day o cung"),
        (91, "ram|ssd|hdd|hard drive|o cung", "request|need|add|more|them"),
        (98, "tv|tivi|screen|signage|automation", "turn on|turn off|turns on|turns off|automation|midnight|timer|tu bat|tu tat"),
        (68, "meeting room*|conference*|projector*|screen shar*|tv|tivi|polycom|may chieu|phong hop"),
        (68, "meeting*|zoom|hop", PROBLEM),
        (77, "background|wallpaper|hinh nen"),
        (90, "monitor*|man hinh", "request|need|provide|new|additional|second|extra|them|cap"),
        (84, "copy|move|transfer|backup|back up|migrate|sao luu|chuyen", "data|file|files|du lieu"),
        (85, "move|moving|relocate|chuyen|doi cho", "desktop*|pc|computer*|seat|desk|workstation|may tinh|may ban"),
        (83, "prepare|chuan bi|new laptop*|new pc|new computer*|new desktop*", DEVICE),
        (89, "change|changing|replace|exchange|swap|doi|thay", DEVICE),
        (65, PASSWORD + "|" + LOGIN, DEVICE + "|windows"),
        (86, "broken|damaged|cracked|vo|be|roi", DEVICE + "|monitor*|screen", "ho|head office|lqd"),
        (87, "broken|damaged|cracked|vo|be|roi", DEVICE + "|monitor*|screen"),
        (79, "slow|slowly|lag|lagging|laggy|sluggish|cham", DEVICE),
        (66, DEVICE, PROBLEM),
        (66, DEVICE, "time|clock|date|gio"),
    ], None),
]

# Chủ đề bảo mật không có dòng tương ứng trong Catalogue-VN: giữ Classification = 06
# để flow vẫn chuyển đúng người, nhưng đánh dấu Manual Review.
SECURITY_WITHOUT_CATALOGUE_ROW = "phishing|suspicious|scam|spoof*|fraud*|data leak*|data breach*"

# Mô tả quá chung chung -> không đoán.
MIN_MEANINGFUL_CHARS = 8

# ---------------------------------------------------------------------------
# Kết quả
# ---------------------------------------------------------------------------


def _base(confidence, manual_review, reason):
    return {
        "Service name": None,
        "Application name": None,
        "Request Type": None,
        "Ticket Type": None,
        "SLA": None,
        "Main responsible": None,
        "Business Entity": None,
        "Catalogue No": None,
        "Suggested PIC": None,
        "System Related": None,
        "Classification": "Manual Review",
        "Category": "Manual Review",
        "Subcategory": "Manual Review",
        "Confidence": confidence,
        "Source": SOURCE,
        "Manual Review": manual_review,
        "Reason": reason,
    }


def from_catalogue(no, confidence, reason):
    entry = CATALOGUE[no]
    result = _base(confidence, False, reason)
    result.update({
        "Service name": entry["service_name"],
        "Application name": entry["application_name"],
        "Request Type": entry["request_type"],
        "Ticket Type": entry["ticket_type"],
        "SLA": entry["sla"],
        "Main responsible": entry["main_responsible"],
        "Business Entity": entry["business_entity"],
        "Catalogue No": no,
        "Classification": service_domain(entry),
        "Category": CATEGORY_LABELS.get(entry["ticket_type"], "Manual Review"),
        "Subcategory": entry["application_name"],
    })
    result["Suggested PIC"] = PIC_BY_CLASSIFICATION.get(result["Classification"])
    return result


def from_domain_only(key, confidence):
    spec = DOMAIN_ONLY[key]
    result = _base(confidence, False, spec["Reason"])
    result.update({
        "Service name": spec["Service name"],
        "Application name": spec["Application name"],
        "Ticket Type": spec["Ticket Type"],
        "Main responsible": spec["Main responsible"],
        "Classification": spec["Classification"],
        "Category": CATEGORY_LABELS[spec["Ticket Type"]],
        "Subcategory": spec["Application name"],
        "Suggested PIC": PIC_BY_CLASSIFICATION.get(spec["Classification"]),
    })
    return result


def manual_review(reason, application=None):
    """Manual Review; nếu đã nhận ra ứng dụng thì vẫn điền Service name, Application name, Main responsible."""
    result = _base(0.0, True, reason)
    if application:
        entry = next((e for e in CATALOGUE.values() if e["application_name"] == application), None)
        if entry:
            result.update({
                "Service name": entry["service_name"],
                "Application name": entry["application_name"],
                "Main responsible": entry["main_responsible"],
                "Classification": service_domain(entry),
                "Subcategory": entry["application_name"],
            })
    return result


# ---------------------------------------------------------------------------
# Phân loại
# ---------------------------------------------------------------------------


# Các dòng "chung chung": nếu tiêu đề chỉ khớp tới mức này thì đọc thêm mô tả để tìm dòng cụ thể hơn.
GENERIC_ROWS = {1, 12, 19, 21, 29, 66, 68, 69}

URL_PATTERN = re.compile(r"\b[a-z0-9-]+\.(?:com|net|org|vn|io|edu|asia)\b", re.I)


def _match(raw, text):
    """Trả về ("row", no, confidence, reason) | ("domain", key, confidence) | ("app", tên) | None.

    Số dòng trong rule có thể là số (dòng Catalogue-VN) hoặc chuỗi (khóa trong DOMAIN_ONLY).
    """
    # FAST (phần mềm kế toán) trùng với từ tiếng Anh "fast" nên phải xét trên chữ gốc.
    if re.search(r"\bFAST\b|\bFast (accounting|software|app|website|web)\b|phần mềm fast", raw):
        return ("row", 48, CONFIDENCE_DEFAULT, "Nhận ra ứng dụng Fast; dòng duy nhất trong catalogue")

    if has(text, SECURITY_WITHOUT_CATALOGUE_ROW) and not has(text, "bitdefender|defender"):
        return ("domain", "SECURITY", CONFIDENCE_RULE)

    for name, detect, rules, default in GROUPS:
        if detect is not None and not has(text, detect):
            continue
        for rule in rules:
            no, groups = rule[0], rule[1:]
            if has_all(text, *groups):
                if isinstance(no, str):
                    return ("domain", no, CONFIDENCE_RULE)
                return ("row", no, CONFIDENCE_RULE, f"Khớp rule nhóm {name}, dòng catalogue {no}")
        if detect is None:
            continue
        if isinstance(default, str):
            return ("domain", default, CONFIDENCE_DEFAULT)
        if default is not None:
            return ("row", default, CONFIDENCE_DEFAULT,
                    f"Nhận ra nhóm {name}; lấy dòng catalogue {default} là dòng gần nhất")
        if any(e["application_name"] == name for e in CATALOGUE.values()):
            return ("app", name)

    # Không truy cập được một website cụ thể -> rule firewall/web filter.
    if URL_PATTERN.search(raw) and "@" not in raw and has_all(text, "access|truy cap", "cannot|blocked|block|bi chan"):
        return ("row", 93, CONFIDENCE_DEFAULT, "Không truy cập được website; lấy dòng catalogue 93 (firewall)")
    return None


def _build(match, confidence=None, note=""):
    if match[0] == "row":
        return from_catalogue(match[1], confidence or match[2], match[3] + note)
    result = from_domain_only(match[1], confidence or match[2])
    result["Reason"] += note
    return result


def classify_ticket(title, description="", country="VN"):
    """Phân loại ticket và điền thêm System Related."""
    result = _classify(title, description, country)
    result["System Related"] = system_related(title, description, result.get("Application name"))
    return result


def _classify(title, description="", country="VN"):
    """Xét tiêu đề trước (chính xác hơn); chỉ khi tiêu đề chưa đủ mới xét thêm phần mô tả.

    country: giữ để tương thích với api.py trên server (gọi country="VN").
    Catalogue này chỉ áp dụng cho VN; quốc gia khác trả Manual Review.
    """
    if country and str(country).strip().upper() != "VN":
        return manual_review(f"Catalogue-VN không áp dụng cho quốc gia {country}")
    title = title or ""
    full_raw = f"{title} {description or ''}"
    title_text = normalize(title)
    full_text = normalize(full_raw)

    if len(full_text.replace(" ", "")) < MIN_MEANINGFUL_CHARS:
        return manual_review("Ticket không đủ thông tin để phân loại")
    if has(title_text, OUT_OF_IT_SCOPE):
        return manual_review("Không thuộc phạm vi IT")

    by_title = _match(title, title_text)
    hit = by_title if by_title and by_title[0] in ("row", "domain") else None
    title_is_generic = bool(hit) and hit[0] == "row" and hit[1] in GENERIC_ROWS
    if hit and not title_is_generic:
        return _build(hit)

    # Tiêu đề chưa đủ (hoặc chỉ khớp dòng chung chung như "Laptop issue") -> xét thêm mô tả.
    by_full = _match(full_raw, full_text) if full_text != title_text else None
    if by_full and by_full[0] in ("row", "domain"):
        specific = by_full[0] == "domain" or by_full[1] not in GENERIC_ROWS
        if hit is None or specific:
            return _build(by_full, min(by_full[2], CONFIDENCE_DESCRIPTION), " (dựa trên phần mô tả)")
    if hit:
        return _build(hit)

    application = (by_title or by_full or (None, None))[1]
    if application:
        return manual_review(f"Nhận ra ứng dụng {application} nhưng chưa rõ loại yêu cầu", application)
    return manual_review("Không khớp rõ ràng dòng nào trong Catalogue-VN")


def validate_rules():
    """Trả về danh sách số dòng mà rule tham chiếu nhưng không có trong catalogue."""
    missing = set()
    for _name, _detect, rules, default in GROUPS:
        for rule in rules:
            if rule[0] not in CATALOGUE and rule[0] not in DOMAIN_ONLY:
                missing.add(rule[0])
        if default is not None and default not in CATALOGUE and default not in DOMAIN_ONLY:
            missing.add(default)
    return sorted(missing)


if __name__ == "__main__":
    import sys

    title = sys.argv[1] if len(sys.argv) > 1 else "My laptop is stucking, can not do anything"
    description = sys.argv[2] if len(sys.argv) > 2 else ""
    print(json.dumps(classify_ticket(title, description), indent=2, ensure_ascii=False))
