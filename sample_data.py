"""Random data generators for the Files/Projects/Reports/Settings tabs."""

import random
from datetime import datetime, timedelta


PEOPLE = ["Alice", "Budi", "Citra", "Dewi", "Eko", "Farah",
          "Gita", "Hendra", "Indra", "Joko", "Kiki", "Lina"]


def random_date(days_back=90):
    return datetime.now() - timedelta(
        days=random.randint(0, days_back), minutes=random.randint(0, 1440)
    )


def files_row(i):
    ext, ftype = random.choice([
        (".docx", "Word Document"), (".xlsx", "Spreadsheet"),
        (".pdf", "PDF"), (".png", "Image"), (".txt", "Text"),
        (".zip", "Archive"), (".py", "Python Script"), (".csv", "CSV"),
    ])
    word = random.choice(["report", "invoice", "backup", "photo",
                          "notes", "data", "draft", "budget"])
    kb = random.randint(1, 20000)
    size = f"{kb / 1024:.1f} MB" if kb >= 1024 else f"{kb} KB"
    return (
        f"{word}_{random.randint(1, 99):02d}{ext}",
        size,
        ftype,
        random_date().strftime("%Y-%m-%d %H:%M"),
    )


def projects_row(i):
    status = random.choice(["Planning", "In Progress", "In Progress",
                            "On Hold", "Completed"])
    progress = {
        "Planning": random.randint(0, 15),
        "Completed": 100,
        "On Hold": random.randint(10, 70),
    }.get(status, random.randint(10, 95))
    return (
        f"PRJ-{1000 + i}",
        f"Project {random.choice(['Alpha', 'Beta', 'Gamma', 'Delta', 'Epsilon', 'Zeta', 'Omega', 'Sigma'])}",
        random.choice(PEOPLE),
        status,
        f"{progress}%",
        (datetime.now() + timedelta(days=random.randint(-30, 120))).strftime("%Y-%m-%d"),
    )


def reports_row(i):
    return (
        f"RPT-{2000 + i}",
        f"{random.choice(['Sales', 'Inventory', 'Usage', 'Billing', 'Audit', 'Security', 'Performance'])} Report",
        random.choice(["Finance", "Operations", "IT", "Management"]),
        random_date(60).strftime("%Y-%m-%d"),
        f"{random.randint(50, 50000):,}",
        random.choice(["Ready", "Ready", "Processing", "Failed", "Scheduled"]),
    )


SETTING_OPTIONS = {
    "Theme": ("Appearance", ["Dark", "Light", "System"]),
    "Language": ("General", ["English", "Indonesian", "Japanese"]),
    "Auto Save": ("General", ["On", "Off"]),
    "Notifications": ("General", ["All", "Mentions only", "None"]),
    "Update Channel": ("System", ["Stable", "Beta", "Nightly"]),
    "Font Size": ("Appearance", ["9", "10", "11", "12", "14"]),
    "Proxy": ("Network", ["None", "System", "Manual"]),
    "Timeout (s)": ("Network", ["15", "30", "60", "120"]),
    "Log Level": ("System", ["Error", "Warning", "Info", "Debug"]),
    "Backup Interval": ("System", ["Daily", "Weekly", "Monthly"]),
    "Two-Factor Auth": ("Security", ["Enabled", "Disabled"]),
    "Session Lock": ("Security", ["5 min", "15 min", "30 min", "Never"]),
}


def settings_rows():
    rows = []
    for name, (category, options) in SETTING_OPTIONS.items():
        rows.append((name, random.choice(options), category,
                     random_date(120).strftime("%Y-%m-%d %H:%M")))
    random.shuffle(rows)
    return rows
