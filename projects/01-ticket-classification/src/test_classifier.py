"""Test cho classifier_v4_catalogue_vn.py. Chạy:  python test_classifier.py"""
import unittest

import classifier_v4_catalogue_vn as c

M = None  # Manual Review
SEC, PROFILE, CONNECT = "SECURITY", "M365_PROFILE", "CONNECT_DEVICE"  # khóa trong DOMAIN_ONLY

# (title, description, số dòng "No." mong đợi trong Catalogue-VN hoặc M)
CASES = [
    # --- ticket thật lấy từ các lần test trước
    ("Printer issue", "Please provide a new toner cartridge.", 123),
    ("Printer issue", "Printer is jammed and cannot print.", 66),
    ("Cannot connect to WiFi", "I cannot connect my laptop to the office WiFi.", 61),
    ("Need help", "Can you help me with something related to my work?", M),
    ("Reset password", "Please reset my student account password.", 74),
    ("Need VPN access", "Please grant me VPN access.", 104),
    ("Phishing email", "I received a suspicious email asking for my password.", SEC),
    ("New employee onboarding", "Please create Microsoft 365 account and add the employee to group mail.", 26),
    ("Update group mail", "Please add three users and remove two users from the group mail.", 20),
    ("Claude not working", "Claude shows a white blank screen.", M),
    ("Software Installation", "Please install KRITA version 5.2.1.", 117),
    ("Laptop issue", "My laptop is stuck on a black screen.", 72),
    ("Replace wireless mouse", "My wireless mouse is not working. Please provide another one.", 80),
    ("Camera access", "Please grant me access to the camera of V07.", 82),
    ("Access request", "", M),
    ("Acumatica file issue", "I can not process file on Acumatica, please support", 49),
    ("Ethernet LAN", "Help me connect my desktop ethernet to local lan network", 61),
    ("Laptop full disk", "My laptop is full disk, please help me upgrade it.", 91),
    ("Virus", "Virus attached at one of student laptops", 108),
    ("TV issue", "The TV at 1st floor is screening at midnight, please help me check", 98),
    ("Student login", "Student account can't login", 74),
    ("Superset account", "Please arrange the Superset account.", 57),
    ("HubSpot login", "Unable to proceed with HubSpot Login.", 164),
    ("Laptop freezing", "Laptop stopped responding and freezing on the screen.", 66),
    ("SSD upgrade", "Help me upgrade SSD of my Desktop PC from 500GB to 1TB", 91),
    ("Printer installation", "Help me install printer of CHP", 70),
    ("TV zoom", "TV Screen Sharing Displayed as Zoomed Out / Reduced Scale", 68),
    ("Team ownership", "Make me the owner of Team V05_Le Van Viet", 31),
    ("Finance app", "Install Finance app for tax related", 115),
    ("Record export", "XUẤT RECORD EC03-19H08-PVT", 111),
    ("Mouses and HDMI cables", "I want to mouse and HDMI cables.", 80),
    ("3CX account", "Support to create 3CX account", 3),
    ("PC time", "Support me to adjust the time on my PC", 66),
    ("Outlook calendar", "Kindly share Outlook calendar.", 24),
    ("Outlook recall", "Please support me recall an email on Outlook.", 23),
    ("Chrome password", "Check save Password Chrome", M),
    # --- các câu bạn từng hỏi
    ("My laptop is stucking, can not do anything", "", 66),
    ("laptop của tôi bị đơ và không thể điều khiển chuột phím", "", 66),
    ("I can not connect to wifi guest", "", 61),
    ("I need to install Teams on my laptop", "", 69),
    ("phan mem QGIS 4.2.3", "please install", 69),
    ("Help me to unzip file .rar", "", 69),
    # --- bổ sung
    ("Please reset my password", "", 21),
    ("Teams cannot sign in", "", 33),
    ("Cannot open file on OneDrive", "", 55),
    ("Power Automate flow failed with error", "", 56),
    ("Request Office license for new teacher", "", 15),
    ("Printer cannot scan to email", "", 66),
    ("Need a second monitor", "", 90),
    ("Monitor is flickering", "", 75),
    ("PC cannot turn on", "", 71),
    ("Laptop is very slow", "", 79),
    ("My account was hacked", "", 113),
    ("Please whitelist website abc.com", "", 92),
    ("FPT line outage at HO", "", 60),
    ("Need wifi password for guest", "", 94),
    ("3CX cannot make outbound call", "", 6),
    ("HubSpot: please cancel contract with incorrect information", "", 133),
    ("Hubspot amend close date", "", 150),
    ("HubSpot something else", "", M),
    ("Creatio login issue", "", 171),
    ("NSE keep loading at center", "", 76),
    ("Bubble cannot access camera", "", 44),
    ("Move my desktop to 3rd floor", "", 85),
    ("Copy data from old laptop to new laptop", "", 84),
    ("Windows password forgot on my laptop", "", 65),
    ("Shared folder permission for Finance", "", 97),
    ("Create AD account for new user", "", 62),
    ("New VM server for GLPI", "", 109),
    ("Handover laptop of resigned staff", "", 129),
    ("New center opening V20 IT setup", "", 132),
    ("My laptop camera is not working", "", 66),
    ("My team needs help with a report", "", M),
    ("Hi", "", M),
    ("Cái máy in bị kẹt giấy", "", 66),
    ("Không vào được wifi", "", 61),
    ("Xin cấp tài khoản email cho nhân viên mới", "", 26),
    ("Máy tính không lên nguồn", "", 71),
    ("Máy tính mở không lên", "", 71),
    ("SPC máy 31, 25 mở ko lên", "", 71),
    ("Laptop không mở được", "", 71),
    ("Cài đặt phần mềm kế toán MISA", "", 115),
    # --- mẫu rút từ file Tickets.csv (11/2026)
    ("Create 3CX account for new EC", "", 3),
    ("Request to Relocate Hotline Phone", "", 7),
    ("Grant A3 license for BrandD users", "", 15),
    ("Colors print limitation", "", 66),
    ("Printer Ink Refill – Center V03", "", 123),
    ("Setup laptop for 2 teacher", "", 83),
    ("Laptop storage is full", "", 91),
    ("Create alias email", "", 26),
    ("Need a new laptop for new staff", "", 83),
    ("Please create email for new teacher", "", 26),
    ("Create new mailbox for marketing team", "", 26),
    ("New employees onboarding preparation - 09-Nov-2026", "", 26),
    ("OpenVAS - Scanning | learning.contoso.com | 2026-01-17T16:00:45+00:00", "", 112),
    ("Backup-Success-Backup job: 01:00AM LQD-HO-BACKUP FAST01 (Retry 1)", "", 110),
    ("DNS-SPC-VN 150.10 #10.0.150.10#Problem: Unavailable by ICMP ping", "", 99),
    ("FTTH-TLC-VNPT #14.241.233.210#Problem: Unavailable by ICMP ping", "", 60),
    ("[Defender] 9363 Credential attack - user", "", 113),
    ("[Defender] 9362 Phishing email removed after delivery - user", "", SEC),
    ("[Defender] 9364 Email reported as not junk - user (Low)", "", SEC),
    ("[10-2026] UPDATE DANH SÁCH THÀNH VIÊN CÔNG ĐOÀN BRAND-A THÁNG 10/2026", "", 20),
    ("Please help me change my display name on Microsoft 365", "", PROFILE),
    ("Support Request – Presentation Screen Issue at PVT", "", 87),
    ("Replace the laminator - Cannot use at PVT Center", "", M),
    ("Help connect G Safe (Fire Alarm Transmission Device) to the internet", "", CONNECT),
    ("Please help me to access: investing.com, vn.investing.com, I can not access", "", 93),
    ("Promotion update", "Please help me update promotion for this PC. Thank you.", 77),
    ("[Bitdefender] Cloud Virus on BRAND-A-FN-L032 - user", "", 108),
    ("Claude AI account", "", M),
    ("Request for Camera Survey and Installation", "", M),
]

FIELDS = {
    "Service name": "service_name",
    "Application name": "application_name",
    "Request Type": "request_type",
    "Ticket Type": "ticket_type",
    "SLA": "sla",
    "Main responsible": "main_responsible",
}
CLASSIFICATIONS = {c.D01, c.D02, c.D03, c.D04, c.D05, c.D06, c.D07, c.D08, "Manual Review"}
CATEGORIES = set(c.CATEGORY_LABELS.values()) | {"Manual Review"}

# (title, description, Classification mong đợi)
DOMAIN_CASES = [
    ("Cannot connect to WiFi", "I cannot connect my laptop to the office WiFi.", c.D05),
    ("Need VPN access", "Please grant me VPN access.", c.D05),
    ("Printer toner low", "Black toner is 5%. Please replace the toner.", c.D07),
    ("New employee onboarding", "Please create Microsoft 365 account and add the employee to group mail.", c.D03),
    ("Laptop screen is cracked", "", c.D04),
    ("Help me to unzip file .rar", "", c.D01),
    ("Phishing email", "I received a suspicious email asking for my password.", c.D06),
    ("Virus", "Virus attached at one of student laptops", c.D06),
    ("Superset account", "Please arrange the Superset account.", c.D02),
    ("New center opening V20 IT setup", "", c.D08),
    ("HubSpot login", "Unable to proceed with HubSpot Login.", c.D03),
    ("Hubspot amend close date", "", c.D01),
    ("My laptop is stucking, can not do anything", "", c.D04),
    ("3CX cannot make outbound call", "", c.D05),
]


class ClassifierTest(unittest.TestCase):
    def test_rules_reference_existing_rows(self):
        self.assertEqual(c.validate_rules(), [])

    def test_cases(self):
        for title, description, expected in CASES:
            with self.subTest(title=title, description=description):
                result = c.classify_ticket(title, description)
                if isinstance(expected, str):
                    self.assertIsNone(result["Catalogue No"])
                    self.assertFalse(result["Manual Review"])
                    self.assertEqual(result["Classification"], c.DOMAIN_ONLY[expected]["Classification"])
                else:
                    self.assertEqual(result["Catalogue No"], expected)
                    self.assertEqual(result["Manual Review"], expected is None)

    def test_catalogue_fields_are_verbatim(self):
        for title, description, _expected in CASES:
            result = c.classify_ticket(title, description)
            self.assertIn(result["Classification"], CLASSIFICATIONS)
            self.assertIn(result["Category"], CATEGORIES)
            if result["Catalogue No"] is not None:
                entry = c.CATALOGUE[result["Catalogue No"]]
                for field, key in FIELDS.items():
                    self.assertEqual(result[field], entry[key])

    def test_domains(self):
        for title, description, expected in DOMAIN_CASES:
            with self.subTest(title=title):
                self.assertEqual(c.classify_ticket(title, description)["Classification"], expected)

    def test_every_row_has_valid_domain_and_category(self):
        for entry in c.CATALOGUE.values():
            self.assertIn(c.service_domain(entry), CLASSIFICATIONS)
            self.assertIn(entry["ticket_type"], c.CATEGORY_LABELS)

    def test_security_goes_to_default_pic(self):
        for title in ("Phishing email", "[Bitdefender] Cloud Virus on BRAND-A-FN-L032",
                      "OpenVAS - Scanning | learning.contoso.com"):
            result = c.classify_ticket(title, "")
            self.assertEqual(result["Classification"], c.D06)
            self.assertEqual(result["Suggested PIC"], "security.lead@contoso.com")
        self.assertIsNone(c.classify_ticket("Laptop is very slow", "")["Suggested PIC"])

    def test_country_parameter(self):
        self.assertEqual(c.classify_ticket("PC cannot turn on", "", country="VN")["Catalogue No"], 71)
        self.assertTrue(c.classify_ticket("PC cannot turn on", "", country="MM")["Manual Review"])

    def test_system_related(self):
        cases = [
            ("HubSpot login", "Unable to proceed with HubSpot Login.", "Hubspot"),
            ("Creatio login issue", "", "Creatio"),
            ("Acumatica file issue", "I can not process file on Acumatica", "Acumatica"),
            ("Superset account", "Please arrange the Superset account.", "Superset"),
            ("NSE keep loading at center", "", "NSE"),
            ("Scoolcode cannot access", "", "Scoolcode"),
            ("Bubble cannot access camera", "", "Bubble Commercial"),
            ("Cannot send email to customer", "", "M365"),
            ("Teams cannot sign in", "", "M365"),
            ("Please add me to SharePoint site Finance", "", "M365"),
            ("Request Office license for new teacher", "", "M365"),
            ("New employees onboarding preparation - 09-Nov-2026", "", "M365"),
            ("[Defender] 9362 Phishing email removed after delivery - user", "", "M365"),
            ("Create AD account for new user", "", "Microsoft system (AD, DHCP)"),
            ("DHCP scope is full at V03", "", "Microsoft system (AD, DHCP)"),
            ("Claude AI account", "", "Other"),
            ("ClickUp account", "Please create ClickUp account", "ClickUp"),
            ("Need AWS IAM role", "", "AWS"),
            ("BetterHR cannot login", "", "BetterHR"),
            ("Zapier zap failed", "", "Zapier"),
            ("Boldsign document not sent", "", "Boldsign"),
            ("Cloudflare tunnel down", "", "Cloudflare"),
            ("Vanguard report", "", "Vanguard"),
            ("Laptop is very slow", "", "Other"),
            ("3CX cannot make outbound call", "", "Other"),
            ("Hi", "", "Other"),
            ("DNS-SPC-VN 150.10 #10.0.150.10#Problem: Unavailable by ICMP ping", "", "Other"),
            ("[Bitdefender] New agent installed on BRAND-A-LEGAL-L012 - user X.YZ (1)", "", "Other"),
            ("[Defender] 9364 Email reported as not junk", "Link: https://dash.cloudflare.com/report", "M365"),
        ]
        for title, description, expected in cases:
            with self.subTest(title=title):
                self.assertEqual(c.classify_ticket(title, description)["System Related"], expected)

    def test_system_related_always_valid(self):
        for title, description, _ in CASES:
            self.assertIn(c.classify_ticket(title, description)["System Related"], c.SYSTEM_INVENTORY)
        for value in list(c.SYSTEM_BY_APPLICATION.values()) + [s for s, _ in c.SYSTEM_KEYWORDS]:
            self.assertIn(value, c.SYSTEM_INVENTORY)

    def test_empty_ticket(self):
        self.assertTrue(c.classify_ticket("", "")["Manual Review"])
        self.assertTrue(c.classify_ticket(None, None)["Manual Review"])


if __name__ == "__main__":
    for title, description, _ in CASES:
        r = c.classify_ticket(title, description)
        label = "MANUAL REVIEW" if r["Manual Review"] else f'{str(r["Catalogue No"]):>4} {r["Application name"]} / {r["Request Type"]}'
        print(f"{(title + ' | ' + description)[:70]:70} -> {label}")
    print()
    unittest.main(verbosity=1)
