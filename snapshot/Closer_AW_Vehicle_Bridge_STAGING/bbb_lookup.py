"""BBB company lookup UI. Opens the official site; does not fetch or store complaints."""
import tkinter as tk
from tkinter import ttk, messagebox
from urllib.parse import urlencode
import webbrowser

BBB_DIRECTORY = "https://www.bbb.org/search"
PROVIDERS = ("Endurance", "CarShield", "CARCHEX", "American Auto Shield", "Protect My Car", "Omega Auto Care", "EasyCare", "Olive", "Fidelity Warranty Services", "Warranty Solutions")
REPAIR_TOPICS = (
    "All repair / claim-denial complaints",
    "Engine",
    "Transmission",
    "Air conditioning",
    "Electrical",
    "Coverage exclusion",
    "Claim authorization",
    "Out-of-pocket repair bills",
    "Cancellation",
    "Refunds",
    "Customer service",
)

def company_search_url(company):
    """Build a browser-only BBB business-directory search; never request complaint data."""
    raw = str(company)
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in raw):
        raise ValueError("Company name cannot contain control characters.")
    name = " ".join(raw.split())
    if not 2 <= len(name) <= 120:
        raise ValueError("Enter a warranty company name (2-120 characters).")
    return BBB_DIRECTORY + "?" + urlencode({"find_country": "USA", "find_text": name})

def review_guidance(topic):
    if topic not in REPAIR_TOPICS:
        raise ValueError("Invalid complaint category")
    if topic == REPAIR_TOPICS[0]:
        return "Look for denied claims, repairs not covered, exclusions, and company replies."
    return f"Look for complaints mentioning {topic.lower()} and whether a repair claim was denied."

class BBBLookupWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Closer AW - Third-Party Warranty Lookup")
        self.window.geometry("680x420")
        self.window.transient(parent)
        self.window.attributes("-topmost", True)

        frame = ttk.Frame(self.window, padding=16)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Third-Party Warranty Lookup", font=("Segoe UI", 15, "bold")).pack(anchor="w")
        ttk.Label(frame, text="Source: Better Business Bureau (BBB.org) only. Manual review; no API integration.",
                  wraplength=630).pack(anchor="w", pady=(2, 12))

        row = ttk.Frame(frame)
        row.pack(fill="x", pady=4)
        ttk.Label(row, text="Warranty company:").pack(side="left")
        self.company = ttk.Combobox(row, width=31, values=PROVIDERS, state="normal")
        self.company.current(0)
        self.company.pack(side="left", padx=(8, 0), fill="x", expand=True)
        self.company.focus_set()

        topic_row = ttk.Frame(frame)
        topic_row.pack(fill="x", pady=(6, 10))
        ttk.Label(topic_row, text="Complaint topic:").pack(side="left")
        self.topic = ttk.Combobox(topic_row, state="readonly", values=REPAIR_TOPICS, width=36)
        self.topic.current(0)
        self.topic.pack(side="left", padx=(14, 0))
        ttk.Button(topic_row, text="Load Complaints & Reviews", command=self.search).pack(side="right")

        ttk.Separator(frame).pack(fill="x", pady=10)
        ttk.Label(frame, text="Customer Complaints - Repair Claims and Coverage Denials",
                  font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 6))
        self.guidance = ttk.Label(frame, text=review_guidance(self.topic.get()), wraplength=625, justify="left")
        self.guidance.pack(anchor="w", pady=(0, 8))
        self.topic.bind("<<ComboboxSelected>>", lambda e: self.guidance.config(text=review_guidance(self.topic.get())))
        ttk.Label(
            frame,
            text="BBB results open in your browser. Select the correct business profile, then its "
                 "Complaints or Customer Reviews page. Review the customer's account, the company's response, and the date. "
                 "This popup does not automatically filter BBB records or import complaint text.",
            wraplength=625, justify="left"
        ).pack(anchor="w", pady=6)
        ttk.Label(
            frame,
            text="No BBB complaints loaded in Closer AW. API access and embedding require BBB approval. "
                 "An allegation is not a verified claim denial; never represent it as proven.",
            wraplength=625, justify="left", foreground="#7b2828"
        ).pack(anchor="w", pady=7)
        self.status = ttk.Label(frame, text="Select or type a warranty provider, then load complaints and reviews.", wraplength=625)
        self.status.pack(anchor="w", pady=(12, 0))
        self.company.bind("<Return>", lambda e: self.search())

    def search(self):
        try:
            name = " ".join(self.company.get().split())
            url = company_search_url(name)
        except ValueError as error:
            messagebox.showwarning("Company required", str(error), parent=self.window)
            return
        try:
            opened = webbrowser.open_new_tab(url)
        except Exception as error:
            messagebox.showerror("Browser unavailable", str(error), parent=self.window)
            return
        if not opened:
            messagebox.showwarning("Browser unavailable",
                                   "Could not confirm a browser opened. Visit https://www.bbb.org/search manually.",
                                   parent=self.window)
            return
        self.status.config(text=f"BBB search opened for {name}. Review {self.topic.get().lower()} on BBB.org.")
