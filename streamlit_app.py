"""
=====================================================================
        LIBRARY MANAGEMENT SYSTEM  -  Web version (Streamlit)
=====================================================================
Uses the same back end (database.py) and chatbot (chatbot.py) as the
desktop app (main.py); only the user interface is different.

Run locally:   streamlit run streamlit_app.py
Login password: admin123  (or ADMIN_PASSWORD in Streamlit secrets)
=====================================================================
"""

import datetime

import pandas as pd
import streamlit as st

from chatbot import LibBot
from database import LibraryDB, ISSUE_DAYS, FINE_PER_DAY, MAX_BOOKS_PER_MEMBER

st.set_page_config(page_title="LibraryPro – Library Management System",
                   page_icon="📚", layout="wide")


def secret(key, default=None):
    """Read a value from Streamlit secrets; works even with no secrets file."""
    try:
        return st.secrets[key]
    except Exception:
        return default


ADMIN_PASSWORD = secret("ADMIN_PASSWORD", "admin123")

# ---------------- STYLE ----------------
st.markdown("""
<style>
[data-testid="stSidebar"] {background: linear-gradient(180deg,#1E1B4B 0%,#312E81 100%);}
[data-testid="stSidebar"] * {color:#E0E7FF !important;}
[data-testid="stSidebar"] .stButton button {background:#4F46E5;border:none;}
.card {background:#fff;border-radius:14px;padding:16px 18px;border:1px solid #E5E7EB;
       box-shadow:0 1px 3px rgba(0,0,0,.05);}
.card .num {font-size:30px;font-weight:800;line-height:1.1;}
.card .lbl {color:#6B7280;font-size:14px;}
.brand {font-size:24px;font-weight:800;color:#fff !important;}
.sub {color:#A5B4FC !important;font-size:13px;}
.hero {background:linear-gradient(120deg,#4F46E5,#EC4899);color:#fff;border-radius:16px;
       padding:22px 26px;margin-bottom:18px;}
.hero h2 {color:#fff;margin:0;} .hero p {margin:4px 0 0 0;opacity:.9;}
</style>
""", unsafe_allow_html=True)

COLORS = {"indigo": "#4F46E5", "green": "#10B981", "sky": "#0EA5E9",
          "red": "#EF4444", "pink": "#EC4899"}


# ---------------- STATE ----------------
def get_db():
    if "db" not in st.session_state:
        cfg = secret("mysql")
        st.session_state.db = LibraryDB(**dict(cfg)) if cfg else LibraryDB()
        st.session_state.bot = LibBot(st.session_state.db)
    return st.session_state.db


def flash(msg, ok=True):
    """Show a message after the next rerun."""
    st.session_state.flash = (msg, ok)


def show_flash():
    if "flash" in st.session_state:
        msg, ok = st.session_state.pop("flash")
        (st.success if ok else st.error)(msg, icon="✅" if ok else "⚠️")


def card(col, label, value, color):
    col.markdown(f"""<div class="card" style="border-top:5px solid {color}">
        <div class="num" style="color:{color}">{value}</div>
        <div class="lbl">{label}</div></div>""", unsafe_allow_html=True)


def late_style(df, column):
    """Colour late rows red and on-time rows green."""
    def color(row):
        late = "late" in str(row[column]).lower() or "not" in str(row[column]).lower()
        return ["color:#DC2626" if late else "color:#047857"] * len(row)
    return df.style.apply(color, axis=1)


def books_df(rows):
    return pd.DataFrame([(r[0], r[1], r[2], r[3], r[4], float(r[5] or 0), r[7], r[6])
                         for r in rows],
                        columns=["ID", "Title", "Author", "Publisher", "Category",
                                 "Price (Rs.)", "Available", "Total"])


# ================= LOGIN =================
def login_page():
    st.write("")
    _, mid, _ = st.columns([1, 1.2, 1])
    with mid:
        st.markdown("""<div class="hero" style="text-align:center">
            <h2>📚 Library Management System</h2>
            <p>Smart school library with the LibBot assistant</p></div>""",
                    unsafe_allow_html=True)
        with st.form("login"):
            st.text_input("Username", value="admin")
            pwd = st.text_input("Password", type="password",
                                placeholder="Hint: admin123")
            if st.form_submit_button("Login →", width="stretch",
                                     type="primary"):
                if pwd == ADMIN_PASSWORD:
                    st.session_state.logged_in = True
                    st.rerun()
                else:
                    st.error("Wrong password.")
        st.caption("Database: " + get_db().mode)


# ================= DASHBOARD =================
def page_dashboard(db):
    s = db.stats()
    hour = datetime.datetime.now().hour
    greet = "Good morning" if hour < 12 else "Good afternoon" if hour < 17 else "Good evening"
    st.markdown(f"""<div class="hero"><h2>{greet}, Librarian! 👋</h2>
        <p>{datetime.date.today().strftime('%A, %d %B %Y')} · Here's your library today.</p>
        </div>""", unsafe_allow_html=True)

    if s["titles"] == 0:
        c1, c2 = st.columns([4, 1])
        c1.info("Your library is empty. Load some sample books and members to try the app.")
        if c2.button("Load Sample Data", type="primary", width="stretch"):
            ok, msg = db.load_sample_data()
            flash(msg, ok)
            st.rerun()

    cols = st.columns(5)
    card(cols[0], "Book Titles", s["titles"], COLORS["indigo"])
    card(cols[1], "Copies Available", f'{s["available"]} / {s["copies"]}', COLORS["green"])
    card(cols[2], "Books Issued", s["issued"], COLORS["sky"])
    card(cols[3], "Overdue", s["overdue"], COLORS["red"])
    card(cols[4], "Members", s["members"], COLORS["pink"])
    st.write("")

    left, right = st.columns([2, 3])
    with left:
        st.subheader("Copies by Category")
        data = db.category_counts()
        if data:
            st.bar_chart(pd.DataFrame(data, columns=["Category", "Copies"])
                         .set_index("Category"), color=COLORS["indigo"])
        else:
            st.caption("No books yet.")
    with right:
        st.subheader("Books Out & Due Dates")
        rows = [(r[0], r[1], r[2], r[4].strftime("%d %b"),
                 f"{r[5]} days late" if r[5] else "On time") for r in db.issued_list()]
        if rows:
            df = pd.DataFrame(rows, columns=["Issue", "Book", "Member", "Due", "Status"])
            st.dataframe(late_style(df, "Status"), hide_index=True,
                         width="stretch")
        else:
            st.caption("No books are issued right now.")


# ================= BOOKS =================
def page_books(db):
    tab_all, tab_add, tab_edit = st.tabs(["📚 All Books", "➕ Add Book", "✏️ Edit / Delete"])
    with tab_all:
        q = st.text_input("Search", placeholder="Search by title, author, category…",
                          label_visibility="collapsed")
        df = books_df(db.get_books(q))
        st.dataframe(df, hide_index=True, width="stretch")
        st.download_button("⬇️ Export to CSV", df.to_csv(index=False),
                           "books_report.csv", "text/csv")
    with tab_add:
        cats = sorted({r[4] for r in db.get_books() if r[4]} |
                      {"Textbook", "Fiction", "Science", "Biography", "Hindi", "Reference"})
        with st.form("add_book", clear_on_submit=True):
            c1, c2 = st.columns(2)
            title = c1.text_input("Title *")
            author = c2.text_input("Author")
            publisher = c1.text_input("Publisher")
            category = c2.selectbox("Category", cats)
            price = c1.number_input("Price (Rs.)", min_value=0.0, step=10.0)
            qty = c2.number_input("Copies", min_value=1, step=1, value=1)
            if st.form_submit_button("Add Book", type="primary"):
                ok, msg = db.add_book(title, author, publisher, category, price, int(qty))
                flash(msg, ok)
                st.rerun()
    with tab_edit:
        books = db.get_books()
        if not books:
            st.caption("No books yet.")
            return
        by_id = {b[0]: b for b in books}
        pick = by_id[st.selectbox("Choose a book", list(by_id),
                                  format_func=lambda i: f"#{i} – {by_id[i][1]}")]
        with st.form("edit_book"):
            c1, c2 = st.columns(2)
            title = c1.text_input("Title", pick[1])
            author = c2.text_input("Author", pick[2] or "")
            publisher = c1.text_input("Publisher", pick[3] or "")
            category = c2.text_input("Category", pick[4] or "")
            price = c1.number_input("Price (Rs.)", min_value=0.0,
                                    value=float(pick[5] or 0), step=10.0)
            total = c2.number_input("Total copies", min_value=0, value=int(pick[6]))
            b1, b2, _ = st.columns([1, 1, 4])
            if b1.form_submit_button("Update", type="primary"):
                ok, msg = db.update_book(pick[0], title, author, publisher, category,
                                         price, int(total))
                flash(msg, ok)
                st.rerun()
            if b2.form_submit_button("Delete"):
                ok, msg = db.delete_book(pick[0])
                flash(msg, ok)
                st.rerun()


# ================= MEMBERS =================
def page_members(db):
    tab_all, tab_add, tab_edit = st.tabs(["🙋 All Members", "➕ Add Member",
                                          "✏️ Edit / History"])
    with tab_all:
        q = st.text_input("Search members", placeholder="Search by name, class or phone…",
                          label_visibility="collapsed")
        rows = [(r[0], r[1], r[2], r[3], db.books_with(r[0])) for r in db.get_members(q)]
        st.dataframe(pd.DataFrame(rows, columns=["ID", "Name", "Class", "Phone",
                                                 "Books Held"]),
                     hide_index=True, width="stretch")
    with tab_add:
        with st.form("add_member", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            name = c1.text_input("Name *")
            cls = c2.text_input("Class-Section", placeholder="XII-A")
            phone = c3.text_input("Phone")
            if st.form_submit_button("Add Member", type="primary"):
                ok, msg = db.add_member(name, cls, phone)
                flash(msg, ok)
                st.rerun()
    with tab_edit:
        members = db.get_members()
        if not members:
            st.caption("No members yet.")
            return
        by_id = {m[0]: m for m in members}
        m = by_id[st.selectbox("Choose a member", list(by_id),
                               format_func=lambda i: f"#{i} – {by_id[i][1]} ({by_id[i][2]})")]
        with st.form("edit_member"):
            c1, c2, c3 = st.columns(3)
            name = c1.text_input("Name", m[1])
            cls = c2.text_input("Class-Section", m[2] or "")
            phone = c3.text_input("Phone", m[3] or "")
            b1, b2, _ = st.columns([1, 1, 4])
            if b1.form_submit_button("Update", type="primary"):
                ok, msg = db.update_member(m[0], name, cls, phone)
                flash(msg, ok)
                st.rerun()
            if b2.form_submit_button("Delete"):
                ok, msg = db.delete_member(m[0])
                flash(msg, ok)
                st.rerun()
        st.subheader(f"Issue history – {m[1]}")
        hist = [(r[0], r[1], r[2].strftime("%d %b %Y"),
                 r[3].strftime("%d %b %Y") if r[3] else "Not yet", r[4])
                for r in db.member_history(m[0])]
        if hist:
            df = pd.DataFrame(hist, columns=["Issue", "Book", "Issued", "Returned",
                                             "Fine (Rs.)"])
            st.dataframe(late_style(df, "Returned"), hide_index=True,
                         width="stretch")
        else:
            st.caption("No books borrowed yet.")


# ================= ISSUE / RETURN =================
def page_issue(db):
    left, right = st.columns(2)
    with left:
        with st.container(border=True):
            st.subheader("📤 Issue a Book")
            st.caption(f"Due in {ISSUE_DAYS} days · max {MAX_BOOKS_PER_MEMBER} "
                       "books per member")
            members = db.get_members()
            books = [b for b in db.get_books() if b[7] > 0]
            mem = {m[0]: m for m in members}
            bks = {b[0]: b for b in books}
            m = st.selectbox("Member", list(mem), index=None, placeholder="Choose a member",
                             format_func=lambda i: f"{i} – {mem[i][1]} ({mem[i][2]})")
            b = st.selectbox("Book (available only)", list(bks), index=None,
                             placeholder="Choose a book",
                             format_func=lambda i: f"{i} – {bks[i][1]}  [{bks[i][7]} left]")
            if st.button("Issue Book →", type="primary", disabled=m is None or b is None):
                ok, msg = db.issue_book(m, b)
                flash(msg, ok)
                st.rerun()
    with right:
        with st.container(border=True):
            st.subheader("📥 Return a Book")
            st.caption(f"Fine: Rs. {FINE_PER_DAY} per late day")
            iss = {r[0]: r for r in db.issued_list()}
            r = st.selectbox("Issued book", list(iss), index=None,
                             placeholder="Choose the book being returned",
                             format_func=lambda i: f"#{i} – {iss[i][1]} ({iss[i][2]})")
            if r is not None:
                late, fine = db.pending_fine(r)
                if fine:
                    st.error(f"{late} days late → Fine Rs. {fine}")
                else:
                    st.success("On time → No fine")
            if st.button("Return Book ✓", type="primary", disabled=r is None):
                ok, msg, fine = db.return_book(r)
                if ok and fine:
                    with open(f"fine_receipt_{r}.txt") as f:
                        st.session_state.receipt = (f"fine_receipt_{r}.txt", f.read())
                flash(msg, ok)
                st.rerun()
            if "receipt" in st.session_state:
                name, text = st.session_state.receipt
                st.download_button("⬇️ Download fine receipt", text, name)

    st.subheader("Currently Issued Books")
    rows = [(r[0], r[1], r[2], r[3].strftime("%d %b %Y"), r[4].strftime("%d %b %Y"),
             f"Late {r[5]} days · Rs. {r[5] * FINE_PER_DAY}" if r[5] else "On time")
            for r in db.issued_list()]
    if rows:
        df = pd.DataFrame(rows, columns=["Issue", "Book", "Member", "Issued", "Due",
                                         "Status"])
        st.dataframe(late_style(df, "Status"), hide_index=True, width="stretch")
    else:
        st.caption("No books are issued right now.")


# ================= REPORTS =================
def page_reports(db):
    s = db.stats()
    cols = st.columns(4)
    card(cols[0], "Total Copies", s["copies"], COLORS["indigo"])
    card(cols[1], "Issued Now", s["issued"], COLORS["sky"])
    card(cols[2], "Overdue", s["overdue"], COLORS["red"])
    card(cols[3], "Fine Collected", f'Rs. {s["fine"]}', COLORS["green"])
    st.write("")

    st.subheader("🔴 Overdue Books (Defaulters List)")
    od = [(r[0], r[1], r[2], r[4].strftime("%d %b %Y"), r[5], r[5] * FINE_PER_DAY)
          for r in db.overdue_list()]
    if od:
        st.dataframe(pd.DataFrame(od, columns=["Issue", "Book", "Member", "Due Date",
                                               "Days Late", "Fine (Rs.)"]),
                     hide_index=True, width="stretch")
    else:
        st.success("No overdue books. 🎉")

    st.subheader("All Issue Records")
    rows = db.run("""SELECT i.issue_id, b.title, m.name, i.issue_date, i.return_date,
                     i.fine FROM issues i, books b, members m
                     WHERE i.book_id=b.book_id AND i.member_id=m.member_id
                     ORDER BY i.issue_id DESC""", fetch="all")
    df = pd.DataFrame([(r[0], r[1], r[2], str(r[3]), str(r[4]) if r[4] else "Not returned",
                        r[5]) for r in rows],
                      columns=["Issue", "Book", "Member", "Issued", "Returned", "Fine"])
    st.dataframe(late_style(df, "Returned"), hide_index=True, width="stretch")
    c1, c2 = st.columns([1, 5])
    c1.download_button("⬇️ Export Books CSV",
                       books_df(db.get_books()).to_csv(index=False),
                       "books_report.csv", "text/csv")
    if c2.button("Load Sample Data"):
        ok, msg = db.load_sample_data()
        flash(msg, ok)
        st.rerun()


# ================= LIBBOT CHAT =================
def page_chat(db):
    bot = st.session_state.bot
    if "chat" not in st.session_state:
        st.session_state.chat = [("assistant", "Hi! I'm **LibBot** 🤖 – I can issue and "
                                  "return books, find books and show reports. "
                                  "Type **help** to see all commands.")]
    st.caption("Type commands in plain English, e.g. *issue Wings of Fire to Diya* "
               "or *is Godan available?*")

    chips = ["help", "overdue", "stats", "do you have Kalam", "who has Wings of Fire",
             "issued"]
    prompt = None
    for col, chip in zip(st.columns(len(chips)), chips):
        if col.button(chip, width="stretch"):
            prompt = chip

    typed = st.chat_input("Ask LibBot…")
    prompt = typed or prompt
    if prompt:
        st.session_state.chat.append(("user", prompt))
        st.session_state.chat.append(("assistant", bot.reply(prompt)))

    for role, text in st.session_state.chat:
        with st.chat_message(role, avatar="🤖" if role == "assistant" else "🧑‍💼"):
            # keep LibBot's line breaks
            st.markdown(text.replace("\n", "  \n"))


# ================= MAIN =================
def main():
    db = get_db()
    if not st.session_state.get("logged_in"):
        login_page()
        return

    with st.sidebar:
        st.markdown('<div class="brand">▣ LibraryPro</div>'
                    '<div class="sub">School Library</div>', unsafe_allow_html=True)
        st.write("")
        page = st.radio("Menu", ["🏠 Dashboard", "📚 Books", "🙋 Members",
                                 "🔄 Issue / Return", "📊 Reports", "🤖 LibBot Chat"],
                        label_visibility="collapsed")
        st.write("")
        st.caption("Database: " + db.mode)
        if st.button("⏻ Logout", width="stretch"):
            st.session_state.logged_in = False
            st.rerun()

    st.title(page.split(" ", 1)[1])
    show_flash()
    {"Dashboard": page_dashboard, "Books": page_books, "Members": page_members,
     "Issue / Return": page_issue, "Reports": page_reports,
     "LibBot Chat": page_chat}[page.split(" ", 1)[1]](db)


main()
