"""
=====================================================================
            LIBRARY MANAGEMENT SYSTEM  (with LibBot chatbot)
            Class XII Computer Science Project
            Front End : Python 3 + Tkinter (GUI)
            Back End  : MySQL  (SQLite fallback)
=====================================================================
Run:   python main.py          (Windows)
       python3 main.py         (macOS / Linux)
Login password: admin123
=====================================================================
"""

import datetime
import platform
import re
import tkinter as tk
from tkinter import ttk, messagebox

from database import LibraryDB, ISSUE_DAYS, FINE_PER_DAY
from chatbot import LibBot

ADMIN_PASSWORD = "admin123"

# ---------------- THEME ----------------
C = {
    "bg": "#F4F6FB", "card": "#FFFFFF", "text": "#111827",
    "muted": "#6B7280", "border": "#E5E7EB", "soft": "#EEF2FF",
    "side": "#1E1B4B", "side_hover": "#312E81", "side_active": "#4F46E5",
    "accent": "#4F46E5", "accent_dark": "#4338CA",
    "green": "#10B981", "orange": "#F59E0B", "red": "#EF4444",
    "pink": "#EC4899", "sky": "#0EA5E9", "grey": "#9CA3AF",
}
CHART_COLORS = ["#4F46E5", "#EC4899", "#10B981", "#F59E0B", "#0EA5E9",
                "#8B5CF6", "#EF4444"]

SYSTEM = platform.system()
FAMILY = {"Windows": "Segoe UI", "Darwin": "Helvetica Neue"}.get(
    SYSTEM, "DejaVu Sans")


def F(size, weight="normal"):
    return (FAMILY, size, weight)


# ---------------- SMALL REUSABLE WIDGETS ----------------
class FlatButton(tk.Label):
    """A coloured button made from a Label (works the same on all OS)."""

    def __init__(self, parent, text, command, bg=None, fg="white",
                 hover=None, font=None, padx=16, pady=8):
        bg = bg or C["accent"]
        super().__init__(parent, text=text, bg=bg, fg=fg, cursor="hand2",
                         font=font or F(11, "bold"), padx=padx, pady=pady)
        self.normal, self.hover = bg, hover or shade(bg)
        self.command = command
        self.bind("<Button-1>", lambda e: self.command())
        self.bind("<Enter>", lambda e: self.config(bg=self.hover))
        self.bind("<Leave>", lambda e: self.config(bg=self.normal))


def shade(hex_color, factor=0.85):
    """Return a slightly darker version of a colour (for hover)."""
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % (int(r * factor), int(g * factor),
                              int(b * factor))


def card(parent, **kw):
    return tk.Frame(parent, bg=C["card"], highlightthickness=1,
                    highlightbackground=C["border"], **kw)


def entry(parent, width=28):
    return tk.Entry(parent, font=F(11), relief="flat", bg="#F9FAFB",
                    fg=C["text"], width=width, insertbackground=C["text"],
                    highlightthickness=1, highlightbackground=C["border"],
                    highlightcolor=C["accent"])


def label(parent, text, size=11, weight="normal", fg=None, bg=None, **kw):
    return tk.Label(parent, text=text, font=F(size, weight),
                    fg=fg or C["text"], bg=bg or C["card"], **kw)


def make_tree(parent, columns, height=12):
    """columns = list of (heading, width, anchor). Returns the Treeview."""
    frame = tk.Frame(parent, bg=C["card"])
    frame.pack(fill="both", expand=True, padx=14, pady=(4, 14))
    ids = ["c%d" % i for i in range(len(columns))]
    tree = ttk.Treeview(frame, columns=ids, show="headings", height=height)
    for cid, (head, width, anchor) in zip(ids, columns):
        tree.heading(cid, text=head, anchor=anchor)
        tree.column(cid, width=width, anchor=anchor, minwidth=40)
    sb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=sb.set)
    tree.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")
    tree.tag_configure("odd", background="#F9FAFB")
    tree.tag_configure("late", foreground=C["red"])
    tree.tag_configure("ok", foreground="#047857")
    return tree


def fill_tree(tree, rows, tag_func=None):
    tree.delete(*tree.get_children())
    for i, row in enumerate(rows):
        tags = ["odd"] if i % 2 else []
        if tag_func:
            tags.append(tag_func(row))
        tree.insert("", "end", values=row, tags=tags)


# ======================================================================
class LibraryApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Library Management System")
        self.geometry("1240x760")
        self.minsize(1080, 680)
        self.configure(bg=C["bg"])
        self.db = LibraryDB()
        self.bot = LibBot(self.db)
        patch = str(self.tk.call("info", "patchlevel"))
        self.emoji_ok = tuple(int(x) for x in re.findall(r"\d+", patch)) >= (8, 6, 10)
        self.chat_log = []          # keeps the chat when switching pages
        self.setup_styles()
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.show_login()

    def safe(self, text):
        """Old Tk versions cannot draw emoji - remove them there."""
        if self.emoji_ok:
            return text
        return "".join(ch for ch in text if ord(ch) <= 0xFFFF)

    def setup_styles(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("Treeview", rowheight=30, font=F(11), borderwidth=0,
                    background=C["card"], fieldbackground=C["card"],
                    foreground=C["text"])
        s.configure("Treeview.Heading", font=F(11, "bold"), relief="flat",
                    background=C["soft"], foreground=C["accent_dark"],
                    padding=6)
        s.map("Treeview", background=[("selected", C["accent"])],
              foreground=[("selected", "white")])
        s.map("Treeview.Heading", background=[("active", "#E0E7FF")])
        s.configure("TCombobox", padding=5, arrowsize=14)
        s.configure("Vertical.TScrollbar", background=C["border"],
                    troughcolor=C["card"], borderwidth=0, arrowsize=12)

    def on_close(self):
        self.db.close()
        self.destroy()

    def clear(self):
        for w in self.winfo_children():
            w.destroy()

    def toast(self, message, ok=True):
        """Small pop-up message in the bottom-right corner."""
        t = tk.Label(self, text=self.safe(message), font=F(11, "bold"),
                     fg="white", bg=C["green"] if ok else C["red"],
                     padx=18, pady=10, justify="left")
        t.place(relx=1.0, rely=1.0, x=-24, y=-24, anchor="se")
        self.after(3200, t.destroy)

    # ================= LOGIN SCREEN =================
    def show_login(self):
        self.clear()
        bg = tk.Canvas(self, bg=C["side"], highlightthickness=0)
        bg.pack(fill="both", expand=True)
        # decorative circles
        for x, y, r, col in [(120, 120, 160, "#312E81"),
                             (1150, 650, 220, "#312E81"),
                             (1050, 120, 70, C["pink"]),
                             (180, 640, 50, C["sky"])]:
            bg.create_oval(x - r, y - r, x + r, y + r, fill=col, width=0)

        box = tk.Frame(bg, bg=C["card"], padx=44, pady=36)
        bg.create_window(0, 0, window=box, tags="box")
        bg.bind("<Configure>", lambda e: bg.coords("box", e.width / 2,
                                                   e.height / 2))

        logo = tk.Canvas(box, width=84, height=64, bg=C["card"],
                         highlightthickness=0)
        logo.pack()
        logo.create_polygon(6, 12, 40, 20, 40, 60, 6, 52, fill=C["accent"])
        logo.create_polygon(78, 12, 44, 20, 44, 60, 78, 52, fill=C["pink"])
        label(box, "Library Management System", 20, "bold").pack(pady=(10, 2))
        label(box, "Smart library with LibBot assistant", 11,
              fg=C["muted"]).pack(pady=(0, 22))

        label(box, "Username", 10, "bold", fg=C["muted"]).pack(anchor="w")
        user = entry(box, 32)
        user.insert(0, "admin")
        user.pack(ipady=7, pady=(2, 12), fill="x")
        label(box, "Password", 10, "bold", fg=C["muted"]).pack(anchor="w")
        pwd = entry(box, 32)
        pwd.config(show="●")
        pwd.pack(ipady=7, pady=(2, 6), fill="x")
        msg = label(box, "", 10, fg=C["red"])
        msg.pack(anchor="w")

        def try_login(event=None):
            if pwd.get() == ADMIN_PASSWORD:
                self.build_main()
            else:
                msg.config(text="Wrong password. Hint: admin123")
                pwd.delete(0, "end")

        FlatButton(box, "LOGIN  →", try_login, font=F(12, "bold"),
                   pady=10).pack(fill="x", pady=(10, 8))
        label(box, "Database: " + self.db.mode, 9, fg=C["muted"]).pack()
        pwd.bind("<Return>", try_login)
        pwd.focus_set()

    # ================= MAIN LAYOUT =================
    def build_main(self):
        self.clear()
        side = tk.Frame(self, bg=C["side"], width=230)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)

        top = tk.Frame(side, bg=C["side"])
        top.pack(fill="x", pady=(26, 30), padx=22)
        tk.Label(top, text="▣", font=F(26, "bold"), fg=C["pink"],
                 bg=C["side"]).pack(side="left")
        t = tk.Frame(top, bg=C["side"])
        t.pack(side="left", padx=10)
        tk.Label(t, text="LibraryPro", font=F(16, "bold"), fg="white",
                 bg=C["side"]).pack(anchor="w")
        tk.Label(t, text="School Library", font=F(9), fg="#A5B4FC",
                 bg=C["side"]).pack(anchor="w")

        self.nav = {}
        items = [("dashboard", "◉   Dashboard"), ("books", "▤   Books"),
                 ("members", "☺   Members"), ("issue", "⇄   Issue / Return"),
                 ("reports", "▦   Reports"), ("chat", "✦   LibBot Chat")]
        for key, text in items:
            b = tk.Label(side, text=text, font=F(12), fg="#C7D2FE",
                         bg=C["side"], anchor="w", padx=24, pady=11,
                         cursor="hand2")
            b.pack(fill="x", padx=12, pady=2)
            b.bind("<Button-1>", lambda e, k=key: self.show_page(k))
            b.bind("<Enter>", lambda e, k=key: self.nav_hover(k, True))
            b.bind("<Leave>", lambda e, k=key: self.nav_hover(k, False))
            self.nav[key] = b

        out = tk.Label(side, text="⏻   Logout", font=F(12), fg="#FCA5A5",
                       bg=C["side"], anchor="w", padx=24, pady=11,
                       cursor="hand2")
        out.pack(side="bottom", fill="x", padx=12, pady=18)
        out.bind("<Button-1>", lambda e: self.show_login())
        tk.Label(side, text="DB: " + self.db.mode, font=F(9),
                 fg="#818CF8", bg=C["side"]).pack(side="bottom")

        right = tk.Frame(self, bg=C["bg"])
        right.pack(side="left", fill="both", expand=True)
        header = tk.Frame(right, bg=C["bg"])
        header.pack(fill="x", padx=28, pady=(22, 6))
        self.page_title = tk.Label(header, text="", font=F(22, "bold"),
                                   fg=C["text"], bg=C["bg"])
        self.page_title.pack(side="left")
        tk.Label(header, text=datetime.date.today().strftime("%A, %d %B %Y"),
                 font=F(11), fg=C["muted"], bg=C["bg"]).pack(side="right")
        self.content = tk.Frame(right, bg=C["bg"])
        self.content.pack(fill="both", expand=True, padx=28, pady=(4, 22))
        self.current = None
        self.show_page("dashboard")

    def nav_hover(self, key, inside):
        if key != self.current:
            self.nav[key].config(bg=C["side_hover"] if inside else C["side"])

    def show_page(self, key):
        self.current = key
        for k, b in self.nav.items():
            b.config(bg=C["side_active"] if k == key else C["side"],
                     fg="white" if k == key else "#C7D2FE")
        for w in self.content.winfo_children():
            w.destroy()
        titles = {"dashboard": "Dashboard", "books": "Books",
                  "members": "Members", "issue": "Issue & Return",
                  "reports": "Reports", "chat": "LibBot Assistant"}
        self.page_title.config(text=titles[key])
        getattr(self, "page_" + key)()

    # ================= DASHBOARD =================
    def page_dashboard(self):
        s = self.db.stats()
        hour = datetime.datetime.now().hour
        greet = "Good morning" if hour < 12 else (
            "Good afternoon" if hour < 17 else "Good evening")
        tk.Label(self.content, text=self.safe(greet + ", Librarian! 👋"),
                 font=F(13), fg=C["muted"], bg=C["bg"]).pack(anchor="w")

        if s["titles"] == 0:
            ban = tk.Frame(self.content, bg=C["soft"], padx=16, pady=12)
            ban.pack(fill="x", pady=(10, 0))
            tk.Label(ban, text="Your library is empty. Load some sample "
                     "books and members to try the app.", font=F(11),
                     bg=C["soft"], fg=C["accent_dark"]).pack(side="left")
            FlatButton(ban, "Load Sample Data", self.load_sample,
                       pady=6).pack(side="right")

        row = tk.Frame(self.content, bg=C["bg"])
        row.pack(fill="x", pady=14)
        cards = [("Book Titles", s["titles"], C["accent"]),
                 ("Copies Available", "%d / %d" % (s["available"],
                                                    s["copies"]), C["green"]),
                 ("Books Issued", s["issued"], C["sky"]),
                 ("Overdue", s["overdue"], C["red"]),
                 ("Members", s["members"], C["pink"])]
        for i, (name, value, color) in enumerate(cards):
            row.columnconfigure(i, weight=1, uniform="cards")
            c = card(row)
            c.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 12, 0))
            tk.Frame(c, bg=color, height=5).pack(fill="x")
            label(c, str(value), 24, "bold", fg=color).pack(anchor="w",
                                                            padx=16, pady=(12, 0))
            label(c, name, 11, fg=C["muted"]).pack(anchor="w", padx=16,
                                                   pady=(0, 14))

        acts = tk.Frame(self.content, bg=C["bg"])
        acts.pack(fill="x", pady=(0, 14))
        FlatButton(acts, "⇄  Issue / Return", lambda: self.show_page("issue"),
                   bg=C["accent"]).pack(side="left")
        FlatButton(acts, "＋  Add Book", lambda: self.show_page("books"),
                   bg=C["green"]).pack(side="left", padx=10)
        FlatButton(acts, "✦  Ask LibBot", lambda: self.show_page("chat"),
                   bg=C["pink"]).pack(side="left")
        FlatButton(acts, "⤓  Export CSV", self.export_csv,
                   bg=C["sky"]).pack(side="left", padx=10)

        bottom = tk.Frame(self.content, bg=C["bg"])
        bottom.pack(fill="both", expand=True)
        bottom.columnconfigure(0, weight=2, uniform="b")
        bottom.columnconfigure(1, weight=3, uniform="b")
        bottom.rowconfigure(0, weight=1)

        left = card(bottom)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        label(left, "Copies by Category", 13, "bold").pack(anchor="w",
                                                           padx=16, pady=(14, 4))
        chart = tk.Canvas(left, bg=C["card"], highlightthickness=0)
        chart.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        data = self.db.category_counts()
        chart.bind("<Configure>", lambda e: self.draw_chart(chart, data))

        rgt = card(bottom)
        rgt.grid(row=0, column=1, sticky="nsew")
        label(rgt, "Books Out & Due Dates", 13, "bold").pack(anchor="w",
                                                             padx=16, pady=(14, 4))
        tree = make_tree(rgt, [("Issue", 60, "center"), ("Book", 220, "w"),
                               ("Member", 140, "w"), ("Due", 100, "center"),
                               ("Status", 110, "center")], height=8)
        rows = [(r[0], r[1], r[2], r[4].strftime("%d %b"),
                 "%d days late" % r[5] if r[5] else "On time")
                for r in self.db.issued_list()]
        fill_tree(tree, rows, lambda r: "late" if "late" in r[4] else "ok")

    def draw_chart(self, cv, data):
        cv.delete("all")
        w = cv.winfo_width()
        if not data:
            cv.create_text(w / 2, 60, text="No books yet", font=F(11),
                           fill=C["muted"])
            return
        top = max(int(n or 0) for _, n in data) or 1
        bar_w = w - 150
        for i, (cat, n) in enumerate(data):
            n = int(n or 0)
            y = 14 + i * 36
            color = CHART_COLORS[i % len(CHART_COLORS)]
            cv.create_text(0, y + 10, text=cat, anchor="w", font=F(10),
                           fill=C["text"])
            cv.create_rectangle(95, y, 95 + bar_w, y + 20, fill="#F3F4F6",
                                width=0)
            cv.create_rectangle(95, y, 95 + max(bar_w * n / top, 4), y + 20,
                                fill=color, width=0)
            cv.create_text(95 + bar_w + 10, y + 10, text=str(n), anchor="w",
                           font=F(10, "bold"), fill=color)

    def load_sample(self):
        ok, msg = self.db.load_sample_data()
        self.toast(msg, ok)
        self.show_page(self.current)

    def export_csv(self):
        n, name = self.db.export_books_csv()
        self.toast("%d books exported to %s" % (n, name))

    # ================= FORM HELPER =================
    def build_form(self, parent, fields):
        """Create labelled entries. Returns dict name -> widget."""
        widgets = {}
        for name, kind in fields:
            label(parent, name, 10, "bold", fg=C["muted"]).pack(
                anchor="w", padx=18, pady=(8, 2))
            if kind == "combo":
                w = ttk.Combobox(parent, font=F(11))
                w.pack(fill="x", padx=18)
            else:
                w = entry(parent)
                w.pack(fill="x", padx=18, ipady=6)
            widgets[name] = w
        return widgets

    def form_values(self, widgets):
        return {k: w.get().strip() for k, w in widgets.items()}

    def set_form(self, widgets, values):
        for (k, w), v in zip(widgets.items(), values):
            w.delete(0, "end")
            w.insert(0, "" if v is None else str(v))

    def search_bar(self, parent, on_change, hint):
        bar = card(parent)
        bar.pack(fill="x", pady=(0, 12))
        label(bar, "⌕", 16, fg=C["muted"]).pack(side="left", padx=(14, 4))
        e = tk.Entry(bar, font=F(12), relief="flat", bg=C["card"],
                     fg=C["text"], insertbackground=C["text"])
        e.pack(side="left", fill="x", expand=True, ipady=9)
        e.insert(0, hint)
        e.config(fg=C["grey"])

        def focus_in(_):
            if e.get() == hint:
                e.delete(0, "end")
                e.config(fg=C["text"])

        e.bind("<FocusIn>", focus_in)
        e.bind("<KeyRelease>", lambda _: on_change(e.get()))
        return bar

    # ================= BOOKS PAGE =================
    def page_books(self):
        self.sel_book = None
        body = tk.Frame(self.content, bg=C["bg"])
        body.pack(fill="both", expand=True)
        left = tk.Frame(body, bg=C["bg"])
        left.pack(side="left", fill="both", expand=True)
        bar = self.search_bar(left, lambda t: self.refresh_books(t),
                              "Search by title, author, category…")
        FlatButton(bar, "Export CSV", self.export_csv, bg=C["sky"],
                   pady=6).pack(side="right", padx=8, pady=6)

        tcard = card(left)
        tcard.pack(fill="both", expand=True)
        label(tcard, "All Books", 13, "bold").pack(anchor="w", padx=16,
                                                   pady=(12, 0))
        self.book_tree = make_tree(tcard, [
            ("ID", 50, "center"), ("Title", 230, "w"), ("Author", 150, "w"),
            ("Category", 100, "w"), ("Price", 70, "e"),
            ("Available", 90, "center")])
        self.book_tree.bind("<<TreeviewSelect>>", self.on_book_select)

        form = card(body, width=320)
        form.pack(side="right", fill="y", padx=(14, 0))
        form.pack_propagate(False)
        self.book_form_title = label(form, "Add New Book", 14, "bold")
        self.book_form_title.pack(anchor="w", padx=18, pady=(16, 4))
        self.book_fields = self.build_form(form, [
            ("Title", "e"), ("Author", "e"), ("Publisher", "e"),
            ("Category", "combo"), ("Price (Rs.)", "e"),
            ("Total Copies", "e")])
        cats = sorted({r[4] for r in self.db.get_books() if r[4]} |
                      {"Textbook", "Fiction", "Science", "Biography",
                       "Hindi", "Reference"})
        self.book_fields["Category"]["values"] = cats

        btns = tk.Frame(form, bg=C["card"])
        btns.pack(fill="x", padx=18, pady=18)
        btns.columnconfigure((0, 1), weight=1)
        FlatButton(btns, "＋ Add", self.book_add, bg=C["green"]).grid(
            row=0, column=0, sticky="ew", padx=(0, 4), pady=4)
        FlatButton(btns, "✎ Update", self.book_update).grid(
            row=0, column=1, sticky="ew", padx=(4, 0), pady=4)
        FlatButton(btns, "✕ Delete", self.book_delete, bg=C["red"]).grid(
            row=1, column=0, sticky="ew", padx=(0, 4), pady=4)
        FlatButton(btns, "Clear", self.book_clear, bg=C["grey"]).grid(
            row=1, column=1, sticky="ew", padx=(4, 0), pady=4)
        self.refresh_books()

    def refresh_books(self, search=""):
        if search.startswith("Search by"):
            search = ""
        rows = [(r[0], r[1], r[2], r[4], "%.2f" % float(r[5] or 0),
                 "%d / %d" % (r[7], r[6])) for r in self.db.get_books(search)]
        fill_tree(self.book_tree, rows,
                  lambda r: "late" if r[5].startswith("0 ") else "")

    def on_book_select(self, _):
        sel = self.book_tree.selection()
        if not sel:
            return
        book_id = int(self.book_tree.item(sel[0], "values")[0])
        b = self.db.get_book(book_id)
        self.sel_book = book_id
        self.book_form_title.config(text="Edit Book #%d" % book_id)
        self.set_form(self.book_fields, [b[1], b[2], b[3], b[4],
                                         "%.2f" % float(b[5] or 0), b[6]])

    def read_book_form(self):
        v = self.form_values(self.book_fields)
        try:
            price = float(v["Price (Rs.)"] or 0)
            qty = int(v["Total Copies"] or 1)
        except ValueError:
            self.toast("Price and copies must be numbers.", False)
            return None
        return v, price, qty

    def book_add(self):
        data = self.read_book_form()
        if data:
            v, price, qty = data
            ok, msg = self.db.add_book(v["Title"], v["Author"],
                                       v["Publisher"], v["Category"],
                                       price, qty)
            self.toast(msg, ok)
            if ok:
                self.book_clear()

    def book_update(self):
        if self.sel_book is None:
            self.toast("Select a book in the table first.", False)
            return
        data = self.read_book_form()
        if data:
            v, price, qty = data
            ok, msg = self.db.update_book(self.sel_book, v["Title"],
                                          v["Author"], v["Publisher"],
                                          v["Category"], price, qty)
            self.toast(msg, ok)
            self.refresh_books()

    def book_delete(self):
        if self.sel_book is None:
            self.toast("Select a book in the table first.", False)
            return
        if messagebox.askyesno("Delete", "Delete book #%d?" % self.sel_book):
            ok, msg = self.db.delete_book(self.sel_book)
            self.toast(msg, ok)
            if ok:
                self.book_clear()

    def book_clear(self):
        self.sel_book = None
        self.book_form_title.config(text="Add New Book")
        self.set_form(self.book_fields, [""] * 6)
        self.refresh_books()

    # ================= MEMBERS PAGE =================
    def page_members(self):
        self.sel_member = None
        body = tk.Frame(self.content, bg=C["bg"])
        body.pack(fill="both", expand=True)
        left = tk.Frame(body, bg=C["bg"])
        left.pack(side="left", fill="both", expand=True)
        self.search_bar(left, lambda t: self.refresh_members(t),
                        "Search by name, class or phone…")
        tcard = card(left)
        tcard.pack(fill="both", expand=True)
        label(tcard, "All Members", 13, "bold").pack(anchor="w", padx=16,
                                                     pady=(12, 0))
        self.member_tree = make_tree(tcard, [
            ("ID", 50, "center"), ("Name", 200, "w"), ("Class", 90, "center"),
            ("Phone", 130, "w"), ("Books Held", 100, "center")], height=9)
        self.member_tree.bind("<<TreeviewSelect>>", self.on_member_select)

        hcard = card(left)
        hcard.pack(fill="both", expand=True, pady=(12, 0))
        self.hist_title = label(hcard, "Issue History (select a member)",
                                13, "bold")
        self.hist_title.pack(anchor="w", padx=16, pady=(12, 0))
        self.hist_tree = make_tree(hcard, [
            ("Issue", 60, "center"), ("Book", 240, "w"),
            ("Issued", 100, "center"), ("Returned", 100, "center"),
            ("Fine", 70, "e")], height=4)

        form = card(body, width=320)
        form.pack(side="right", fill="y", padx=(14, 0))
        form.pack_propagate(False)
        self.member_form_title = label(form, "Add New Member", 14, "bold")
        self.member_form_title.pack(anchor="w", padx=18, pady=(16, 4))
        self.member_fields = self.build_form(form, [
            ("Name", "e"), ("Class-Section", "e"), ("Phone", "e")])
        btns = tk.Frame(form, bg=C["card"])
        btns.pack(fill="x", padx=18, pady=18)
        btns.columnconfigure((0, 1), weight=1)
        FlatButton(btns, "＋ Add", self.member_add, bg=C["green"]).grid(
            row=0, column=0, sticky="ew", padx=(0, 4), pady=4)
        FlatButton(btns, "✎ Update", self.member_update).grid(
            row=0, column=1, sticky="ew", padx=(4, 0), pady=4)
        FlatButton(btns, "✕ Delete", self.member_delete, bg=C["red"]).grid(
            row=1, column=0, sticky="ew", padx=(0, 4), pady=4)
        FlatButton(btns, "Clear", self.member_clear, bg=C["grey"]).grid(
            row=1, column=1, sticky="ew", padx=(4, 0), pady=4)
        self.refresh_members()

    def refresh_members(self, search=""):
        if search.startswith("Search by"):
            search = ""
        rows = [(r[0], r[1], r[2], r[3], self.db.books_with(r[0]))
                for r in self.db.get_members(search)]
        fill_tree(self.member_tree, rows)

    def on_member_select(self, _):
        sel = self.member_tree.selection()
        if not sel:
            return
        mid = int(self.member_tree.item(sel[0], "values")[0])
        m = self.db.get_member(mid)
        self.sel_member = mid
        self.member_form_title.config(text="Edit Member #%d" % mid)
        self.set_form(self.member_fields, [m[1], m[2], m[3]])
        self.hist_title.config(text="Issue History – " + m[1])
        rows = [(r[0], r[1], r[2].strftime("%d %b %Y"),
                 r[3].strftime("%d %b %Y") if r[3] else "Not yet",
                 "Rs. %d" % r[4]) for r in self.db.member_history(mid)]
        fill_tree(self.hist_tree, rows,
                  lambda r: "late" if r[3] == "Not yet" else "")

    def member_add(self):
        v = self.form_values(self.member_fields)
        ok, msg = self.db.add_member(v["Name"], v["Class-Section"], v["Phone"])
        self.toast(msg, ok)
        if ok:
            self.member_clear()

    def member_update(self):
        if self.sel_member is None:
            self.toast("Select a member in the table first.", False)
            return
        v = self.form_values(self.member_fields)
        ok, msg = self.db.update_member(self.sel_member, v["Name"],
                                        v["Class-Section"], v["Phone"])
        self.toast(msg, ok)
        self.refresh_members()

    def member_delete(self):
        if self.sel_member is None:
            self.toast("Select a member in the table first.", False)
            return
        if messagebox.askyesno("Delete",
                               "Delete member #%d?" % self.sel_member):
            ok, msg = self.db.delete_member(self.sel_member)
            self.toast(msg, ok)
            if ok:
                self.member_clear()

    def member_clear(self):
        self.sel_member = None
        self.member_form_title.config(text="Add New Member")
        self.set_form(self.member_fields, [""] * 3)
        fill_tree(self.hist_tree, [])
        self.refresh_members()

    # ================= ISSUE / RETURN PAGE =================
    def page_issue(self):
        top = tk.Frame(self.content, bg=C["bg"])
        top.pack(fill="x")
        top.columnconfigure((0, 1), weight=1, uniform="ir")

        # ---- issue card ----
        ic = card(top)
        ic.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        tk.Frame(ic, bg=C["accent"], height=5).pack(fill="x")
        label(ic, "Issue a Book", 15, "bold").pack(anchor="w", padx=18,
                                                   pady=(14, 0))
        label(ic, "Due in %d days · max 3 books per member" % ISSUE_DAYS, 10,
              fg=C["muted"]).pack(anchor="w", padx=18)
        label(ic, "Member", 10, "bold", fg=C["muted"]).pack(
            anchor="w", padx=18, pady=(12, 2))
        self.issue_member = ttk.Combobox(ic, state="readonly", font=F(11),
                                         values=["%d - %s (%s)" % (m[0], m[1], m[2])
                                                 for m in self.db.get_members()])
        self.issue_member.pack(fill="x", padx=18)
        label(ic, "Book (available only)", 10, "bold", fg=C["muted"]).pack(
            anchor="w", padx=18, pady=(10, 2))
        self.issue_book_cb = ttk.Combobox(
            ic, state="readonly", font=F(11),
            values=["%d - %s  [%d left]" % (b[0], b[1], b[7])
                    for b in self.db.get_books() if b[7] > 0])
        self.issue_book_cb.pack(fill="x", padx=18)
        FlatButton(ic, "Issue Book  →", self.do_issue).pack(
            anchor="e", padx=18, pady=16)

        # ---- return card ----
        rc = card(top)
        rc.grid(row=0, column=1, sticky="nsew")
        tk.Frame(rc, bg=C["green"], height=5).pack(fill="x")
        label(rc, "Return a Book", 15, "bold").pack(anchor="w", padx=18,
                                                    pady=(14, 0))
        label(rc, "Fine: Rs. %d per late day" % FINE_PER_DAY, 10,
              fg=C["muted"]).pack(anchor="w", padx=18)
        label(rc, "Issued book", 10, "bold", fg=C["muted"]).pack(
            anchor="w", padx=18, pady=(12, 2))
        self.return_cb = ttk.Combobox(
            rc, state="readonly", font=F(11),
            values=["#%d - %s  (%s)" % (r[0], r[1], r[2])
                    for r in self.db.issued_list()])
        self.return_cb.pack(fill="x", padx=18)
        self.fine_label = label(rc, "Select a book to see the fine.", 12,
                                "bold", fg=C["muted"])
        self.fine_label.pack(anchor="w", padx=18, pady=(14, 0))
        self.return_cb.bind("<<ComboboxSelected>>", self.preview_fine)
        FlatButton(rc, "Return Book  ✓", self.do_return,
                   bg=C["green"]).pack(anchor="e", padx=18, pady=16)

        # ---- issued table ----
        tc = card(self.content)
        tc.pack(fill="both", expand=True, pady=(14, 0))
        label(tc, "Currently Issued Books", 13, "bold").pack(
            anchor="w", padx=16, pady=(12, 0))
        tree = make_tree(tc, [("Issue", 60, "center"), ("Book", 240, "w"),
                              ("Member", 160, "w"), ("Issued", 110, "center"),
                              ("Due", 110, "center"), ("Status", 160, "center")],
                         height=7)
        rows = [(r[0], r[1], r[2], r[3].strftime("%d %b %Y"),
                 r[4].strftime("%d %b %Y"),
                 "Late %d days · Rs. %d" % (r[5], r[5] * FINE_PER_DAY)
                 if r[5] else "On time") for r in self.db.issued_list()]
        fill_tree(tree, rows, lambda r: "late" if r[5] != "On time" else "ok")

    @staticmethod
    def first_number(text):
        return int(text.split(" - ")[0].lstrip("#"))

    def do_issue(self):
        if not self.issue_member.get() or not self.issue_book_cb.get():
            self.toast("Choose both a member and a book.", False)
            return
        ok, msg = self.db.issue_book(self.first_number(self.issue_member.get()),
                                     self.first_number(self.issue_book_cb.get()))
        self.toast(msg, ok)
        self.show_page("issue")

    def preview_fine(self, _):
        late, fine = self.db.pending_fine(self.first_number(self.return_cb.get()))
        if fine:
            self.fine_label.config(text="%d days late → Fine Rs. %d" % (late, fine),
                                   fg=C["red"])
        else:
            self.fine_label.config(text="On time → No fine", fg=C["green"])

    def do_return(self):
        if not self.return_cb.get():
            self.toast("Choose the book to return.", False)
            return
        ok, msg, fine = self.db.return_book(self.first_number(self.return_cb.get()))
        self.toast(msg, ok)
        self.show_page("issue")

    # ================= REPORTS PAGE =================
    def page_reports(self):
        s = self.db.stats()
        row = tk.Frame(self.content, bg=C["bg"])
        row.pack(fill="x")
        items = [("Total Copies", s["copies"], C["accent"]),
                 ("Issued Now", s["issued"], C["sky"]),
                 ("Overdue", s["overdue"], C["red"]),
                 ("Fine Collected", "Rs. %d" % s["fine"], C["green"])]
        for i, (name, val, col) in enumerate(items):
            row.columnconfigure(i, weight=1, uniform="r")
            c = card(row)
            c.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 12, 0))
            label(c, name, 10, "bold", fg=C["muted"]).pack(anchor="w",
                                                           padx=16, pady=(12, 0))
            label(c, str(val), 20, "bold", fg=col).pack(anchor="w", padx=16,
                                                        pady=(0, 12))

        acts = tk.Frame(self.content, bg=C["bg"])
        acts.pack(fill="x", pady=12)
        FlatButton(acts, "⤓ Export Books to CSV", self.export_csv,
                   bg=C["sky"]).pack(side="left")
        FlatButton(acts, "Load Sample Data", self.load_sample,
                   bg=C["grey"]).pack(side="left", padx=10)

        oc = card(self.content)
        oc.pack(fill="both", expand=True)
        label(oc, "Overdue Books (Defaulters List)", 13, "bold",
              fg=C["red"]).pack(anchor="w", padx=16, pady=(12, 0))
        tree = make_tree(oc, [("Issue", 60, "center"), ("Book", 230, "w"),
                              ("Member", 160, "w"), ("Due Date", 110, "center"),
                              ("Days Late", 90, "center"),
                              ("Fine (Rs.)", 90, "e")], height=5)
        fill_tree(tree, [(r[0], r[1], r[2], r[4].strftime("%d %b %Y"), r[5],
                          r[5] * FINE_PER_DAY)
                         for r in self.db.overdue_list()],
                  lambda r: "late")

        ac = card(self.content)
        ac.pack(fill="both", expand=True, pady=(12, 0))
        label(ac, "All Issue Records", 13, "bold").pack(anchor="w", padx=16,
                                                        pady=(12, 0))
        tree2 = make_tree(ac, [("Issue", 60, "center"), ("Book", 230, "w"),
                               ("Member", 160, "w"), ("Issued", 110, "center"),
                               ("Returned", 110, "center"),
                               ("Fine", 80, "e")], height=5)
        rows = self.db.run("""SELECT i.issue_id, b.title, m.name, i.issue_date,
                              i.return_date, i.fine FROM issues i, books b,
                              members m WHERE i.book_id=b.book_id AND
                              i.member_id=m.member_id ORDER BY i.issue_id DESC""",
                           fetch="all")
        fill_tree(tree2, [(r[0], r[1], r[2], r[3], r[4] or "Not returned",
                           r[5]) for r in rows])

    # ================= CHATBOT PAGE =================
    def page_chat(self):
        wrap = card(self.content)
        wrap.pack(fill="both", expand=True)

        head = tk.Frame(wrap, bg=C["accent"])
        head.pack(fill="x")
        av = tk.Canvas(head, width=44, height=44, bg=C["accent"],
                       highlightthickness=0)
        av.pack(side="left", padx=(16, 10), pady=10)
        av.create_oval(2, 2, 42, 42, fill="white", width=0)
        av.create_text(22, 22, text="LB", font=F(13, "bold"),
                       fill=C["accent"])
        t = tk.Frame(head, bg=C["accent"])
        t.pack(side="left")
        tk.Label(t, text="LibBot", font=F(14, "bold"), fg="white",
                 bg=C["accent"]).pack(anchor="w")
        tk.Label(t, text="● online – type commands in plain English",
                 font=F(10), fg="#C7D2FE", bg=C["accent"]).pack(anchor="w")

        # scrollable message area
        area = tk.Frame(wrap, bg=C["bg"])
        area.pack(fill="both", expand=True)
        self.chat_canvas = tk.Canvas(area, bg="#F8FAFC", highlightthickness=0)
        sb = ttk.Scrollbar(area, orient="vertical",
                           command=self.chat_canvas.yview)
        self.chat_canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.chat_canvas.pack(side="left", fill="both", expand=True)
        self.chat_inner = tk.Frame(self.chat_canvas, bg="#F8FAFC")
        win = self.chat_canvas.create_window(0, 0, window=self.chat_inner,
                                             anchor="nw")
        self.chat_inner.bind("<Configure>", lambda e: self.chat_canvas.configure(
            scrollregion=self.chat_canvas.bbox("all")))
        self.chat_canvas.bind("<Configure>", lambda e: self.chat_canvas.itemconfig(
            win, width=e.width))
        self.chat_canvas.bind("<Enter>", lambda e: self.bind_all(
            "<MouseWheel>", self.on_wheel))
        self.chat_canvas.bind("<Leave>", lambda e: self.unbind_all("<MouseWheel>"))

        # suggestion chips
        chips = tk.Frame(wrap, bg=C["card"])
        chips.pack(fill="x", padx=12, pady=(10, 0))
        for s in ["help", "overdue", "stats", "do you have Kalam",
                  "who has Wings of Fire", "issued"]:
            FlatButton(chips, s, lambda q=s: self.send_chat(q),
                       bg=C["soft"], fg=C["accent_dark"], hover="#E0E7FF",
                       font=F(10), padx=10, pady=4).pack(side="left", padx=3)

        # input row
        inp = tk.Frame(wrap, bg=C["card"])
        inp.pack(fill="x", padx=12, pady=12)
        self.chat_entry = entry(inp)
        self.chat_entry.pack(side="left", fill="x", expand=True, ipady=9)
        self.chat_entry.bind("<Return>", lambda e: self.send_chat())
        FlatButton(inp, "Send  ➤", self.send_chat).pack(side="left", padx=(8, 0))
        self.chat_entry.focus_set()

        if not self.chat_log:
            self.chat_log.append(("bot", "Hi! I'm LibBot 🤖\nI can issue and "
                                  "return books, find books and show "
                                  "reports.\nType 'help' to see all "
                                  "commands."))
        for who, text in self.chat_log:
            self.add_bubble(who, text)

    def on_wheel(self, event):
        if SYSTEM == "Darwin":
            self.chat_canvas.yview_scroll(-event.delta, "units")
        else:
            self.chat_canvas.yview_scroll(int(-event.delta / 120), "units")

    def add_bubble(self, who, text):
        row = tk.Frame(self.chat_inner, bg="#F8FAFC")
        row.pack(fill="x", padx=14, pady=5)
        if who == "user":
            b = tk.Label(row, text=self.safe(text), font=F(11), bg=C["accent"],
                         fg="white", padx=14, pady=9, wraplength=420,
                         justify="left")
            b.pack(side="right")
        else:
            tk.Label(row, text="LB", font=F(9, "bold"), bg=C["pink"],
                     fg="white", width=3, pady=4).pack(side="left",
                                                       anchor="n", padx=(0, 8))
            b = tk.Label(row, text=self.safe(text), font=F(11), bg="white",
                         fg=C["text"], padx=14, pady=9, wraplength=560,
                         justify="left", highlightthickness=1,
                         highlightbackground=C["border"])
            b.pack(side="left")
        self.chat_canvas.update_idletasks()
        self.chat_canvas.yview_moveto(1.0)
        return row

    def send_chat(self, text=None):
        text = (text if text is not None else self.chat_entry.get()).strip()
        if not text:
            return
        self.chat_entry.delete(0, "end")
        self.chat_log.append(("user", text))
        self.add_bubble("user", text)
        typing = self.add_bubble("bot", "typing…")

        def answer():
            typing.destroy()
            reply = self.bot.reply(text)
            self.chat_log.append(("bot", reply))
            self.add_bubble("bot", reply)

        self.after(450, answer)


if __name__ == "__main__":
    app = LibraryApp()
    app.mainloop()
