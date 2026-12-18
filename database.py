"""
database.py  -  Back end of the Library Management System.

All database work (MySQL) is done here. The GUI (main.py) and the
chatbot (chatbot.py) only call the methods of the LibraryDB class.

If MySQL is not installed / not running, the program automatically
switches to a local SQLite file (library.db) so that it still works.
"""

import csv
import datetime
import sqlite3

try:
    import mysql.connector
    HAVE_MYSQL = True
except ImportError:
    HAVE_MYSQL = False

# ---------------- CONFIGURATION ----------------
DB_HOST = "localhost"
DB_USER = "root"
DB_PASSWORD = "root"          # <-- change to your MySQL password
DB_NAME = "library_db"
SQLITE_FILE = "library.db"    # used only if MySQL is not available

ISSUE_DAYS = 14               # a book can be kept for 14 days
FINE_PER_DAY = 2              # Rs. fine per late day
MAX_BOOKS_PER_MEMBER = 3      # a member can hold at most 3 books

sqlite3.register_adapter(datetime.date, lambda d: d.isoformat())

TABLES = [
    """CREATE TABLE IF NOT EXISTS books(
           book_id INT PRIMARY KEY,
           title VARCHAR(100) NOT NULL,
           author VARCHAR(60),
           publisher VARCHAR(60),
           category VARCHAR(30),
           price DECIMAL(8,2),
           total_qty INT,
           available_qty INT)""",
    """CREATE TABLE IF NOT EXISTS members(
           member_id INT PRIMARY KEY,
           name VARCHAR(50) NOT NULL,
           class_sec VARCHAR(10),
           phone VARCHAR(15),
           join_date DATE)""",
    """CREATE TABLE IF NOT EXISTS issues(
           issue_id INT PRIMARY KEY,
           book_id INT,
           member_id INT,
           issue_date DATE,
           due_date DATE,
           return_date DATE,
           fine INT DEFAULT 0,
           FOREIGN KEY (book_id) REFERENCES books(book_id),
           FOREIGN KEY (member_id) REFERENCES members(member_id))""",
]


def to_date(value):
    """MySQL gives datetime.date, SQLite gives text - return a date."""
    if value is None or isinstance(value, datetime.date):
        return value
    return datetime.datetime.strptime(str(value)[:10], "%Y-%m-%d").date()


class LibraryDB:
    def __init__(self, host=DB_HOST, user=DB_USER, password=DB_PASSWORD,
                 database=DB_NAME, port=3306):
        """The arguments let the web version (streamlit_app.py) pass in
        MySQL settings from Streamlit secrets; the desktop app uses the
        defaults from the CONFIGURATION section above."""
        self.mode = None
        self.error = ""
        if HAVE_MYSQL:
            try:
                self.con = mysql.connector.connect(
                    host=host, user=user, password=password, port=int(port))
                cur = self.con.cursor()
                cur.execute("CREATE DATABASE IF NOT EXISTS " + database)
                cur.execute("USE " + database)
                self.mode = "MySQL"
            except mysql.connector.Error as e:
                self.error = str(e)
        else:
            self.error = "mysql-connector-python is not installed"
        if self.mode is None:
            # check_same_thread=False: Streamlit may use the connection
            # from different threads (the desktop app is unaffected)
            self.con = sqlite3.connect(SQLITE_FILE, check_same_thread=False)
            self.mode = "SQLite"
        self.cur = self.con.cursor()
        for sql in TABLES:
            self.cur.execute(sql)
        self.con.commit()

    # ---------- low level helper ----------
    def run(self, sql, params=(), fetch=None, commit=False):
        """Run a query. %s placeholders are converted for SQLite."""
        if self.mode == "SQLite":
            sql = sql.replace("%s", "?")
        self.cur.execute(sql, params)
        if commit:
            self.con.commit()
        if fetch == "one":
            return self.cur.fetchone()
        if fetch == "all":
            return self.cur.fetchall()
        return None

    def next_id(self, table, column):
        row = self.run("SELECT MAX(" + column + ") FROM " + table,
                       fetch="one")
        return 1 if row[0] is None else int(row[0]) + 1

    def close(self):
        self.con.close()

    # ================= BOOKS =================
    def get_books(self, search=""):
        like = "%" + search + "%"
        return self.run("""SELECT * FROM books
                           WHERE title LIKE %s OR author LIKE %s
                           OR category LIKE %s OR publisher LIKE %s
                           ORDER BY book_id""",
                        (like, like, like, like), fetch="all")

    def get_book(self, book_id):
        return self.run("SELECT * FROM books WHERE book_id=%s",
                        (book_id,), fetch="one")

    def find_book(self, text):
        """Find a book by ID or by (part of) its title."""
        text = str(text).strip()
        if text.isdigit():
            return self.get_book(int(text))
        return self.run("""SELECT * FROM books WHERE title LIKE %s
                           ORDER BY book_id""", ("%" + text + "%",),
                        fetch="one")

    def add_book(self, title, author, publisher, category, price, qty):
        if not title.strip():
            return False, "Title cannot be empty."
        if qty < 1:
            return False, "Quantity must be at least 1."
        book_id = self.next_id("books", "book_id")
        self.run("INSERT INTO books VALUES(%s,%s,%s,%s,%s,%s,%s,%s)",
                 (book_id, title.strip(), author.strip(), publisher.strip(),
                  category.strip() or "General", price, qty, qty),
                 commit=True)
        return True, "Book #%d '%s' added." % (book_id, title.strip())

    def update_book(self, book_id, title, author, publisher, category,
                    price, total_qty):
        book = self.get_book(book_id)
        if book is None:
            return False, "Book not found."
        issued = book[6] - book[7]
        if total_qty < issued:
            return False, "%d copies are issued; total cannot be less." % issued
        self.run("""UPDATE books SET title=%s, author=%s, publisher=%s,
                    category=%s, price=%s, total_qty=%s, available_qty=%s
                    WHERE book_id=%s""",
                 (title, author, publisher, category, price, total_qty,
                  total_qty - issued, book_id), commit=True)
        return True, "Book #%d updated." % book_id

    def delete_book(self, book_id):
        if self.get_book(book_id) is None:
            return False, "Book not found."
        n = self.run("SELECT COUNT(*) FROM issues WHERE book_id=%s",
                     (book_id,), fetch="one")[0]
        if n > 0:
            return False, "This book has issue records, so it can't be deleted."
        self.run("DELETE FROM books WHERE book_id=%s", (book_id,),
                 commit=True)
        return True, "Book #%d deleted." % book_id

    # ================= MEMBERS =================
    def get_members(self, search=""):
        like = "%" + search + "%"
        return self.run("""SELECT * FROM members WHERE name LIKE %s
                           OR class_sec LIKE %s OR phone LIKE %s
                           ORDER BY member_id""", (like, like, like),
                        fetch="all")

    def get_member(self, member_id):
        return self.run("SELECT * FROM members WHERE member_id=%s",
                        (member_id,), fetch="one")

    def find_member(self, text):
        """Find a member by ID or by (part of) the name."""
        text = str(text).strip()
        if text.isdigit():
            return self.get_member(int(text))
        return self.run("""SELECT * FROM members WHERE name LIKE %s
                           ORDER BY member_id""", ("%" + text + "%",),
                        fetch="one")

    def add_member(self, name, class_sec, phone):
        if not name.strip():
            return False, "Name cannot be empty."
        member_id = self.next_id("members", "member_id")
        self.run("INSERT INTO members VALUES(%s,%s,%s,%s,%s)",
                 (member_id, name.strip(), class_sec.strip(), phone.strip(),
                  datetime.date.today()), commit=True)
        return True, "Member #%d '%s' added." % (member_id, name.strip())

    def update_member(self, member_id, name, class_sec, phone):
        if self.get_member(member_id) is None:
            return False, "Member not found."
        self.run("""UPDATE members SET name=%s, class_sec=%s, phone=%s
                    WHERE member_id=%s""",
                 (name, class_sec, phone, member_id), commit=True)
        return True, "Member #%d updated." % member_id

    def delete_member(self, member_id):
        if self.get_member(member_id) is None:
            return False, "Member not found."
        n = self.run("SELECT COUNT(*) FROM issues WHERE member_id=%s",
                     (member_id,), fetch="one")[0]
        if n > 0:
            return False, "This member has issue records, so they can't be deleted."
        self.run("DELETE FROM members WHERE member_id=%s", (member_id,),
                 commit=True)
        return True, "Member #%d deleted." % member_id

    # ================= ISSUE / RETURN =================
    def books_with(self, member_id):
        return self.run("""SELECT COUNT(*) FROM issues WHERE member_id=%s
                           AND return_date IS NULL""", (member_id,),
                        fetch="one")[0]

    def issue_book(self, member_id, book_id):
        member = self.get_member(member_id)
        if member is None:
            return False, "Member not found."
        book = self.get_book(book_id)
        if book is None:
            return False, "Book not found."
        if self.books_with(member_id) >= MAX_BOOKS_PER_MEMBER:
            return False, "%s already has %d books. Return one first." % (
                member[1], MAX_BOOKS_PER_MEMBER)
        if book[7] <= 0:
            return False, "No copy of '%s' is available right now." % book[1]
        today = datetime.date.today()
        due = today + datetime.timedelta(days=ISSUE_DAYS)
        issue_id = self.next_id("issues", "issue_id")
        self.run("INSERT INTO issues VALUES(%s,%s,%s,%s,%s,NULL,0)",
                 (issue_id, book_id, member_id, today, due))
        self.run("""UPDATE books SET available_qty=available_qty-1
                    WHERE book_id=%s""", (book_id,), commit=True)
        return True, "'%s' issued to %s.\nIssue ID: %d   Due: %s" % (
            book[1], member[1], issue_id, due.strftime("%d %b %Y"))

    def pending_fine(self, issue_id):
        row = self.run("SELECT due_date FROM issues WHERE issue_id=%s",
                       (issue_id,), fetch="one")
        if row is None:
            return 0, 0
        late = (datetime.date.today() - to_date(row[0])).days
        late = max(late, 0)
        return late, late * FINE_PER_DAY

    def return_book(self, issue_id):
        row = self.run("""SELECT i.book_id, b.title, m.name FROM issues i,
                          books b, members m WHERE i.book_id=b.book_id
                          AND i.member_id=m.member_id AND i.issue_id=%s
                          AND i.return_date IS NULL""", (issue_id,),
                       fetch="one")
        if row is None:
            return False, "No pending issue with ID %s." % issue_id, 0
        late, fine = self.pending_fine(issue_id)
        self.run("UPDATE issues SET return_date=%s, fine=%s WHERE issue_id=%s",
                 (datetime.date.today(), fine, issue_id))
        self.run("""UPDATE books SET available_qty=available_qty+1
                    WHERE book_id=%s""", (row[0],), commit=True)
        msg = "'%s' returned by %s." % (row[1], row[2])
        if fine:
            receipt = self.save_receipt(issue_id)
            msg += "\n%d day(s) late - Fine: Rs. %d\nReceipt saved: %s" % (
                late, fine, receipt)
        else:
            msg += "\nReturned on time - no fine."
        return True, msg, fine

    def save_receipt(self, issue_id):
        """Write a fine receipt into a text file (file handling)."""
        r = self.run("""SELECT i.issue_id, m.name, b.title, i.issue_date,
                        i.due_date, i.return_date, i.fine
                        FROM issues i, members m, books b
                        WHERE i.member_id=m.member_id AND i.book_id=b.book_id
                        AND i.issue_id=%s""", (issue_id,), fetch="one")
        filename = "fine_receipt_%d.txt" % issue_id
        with open(filename, "w") as f:
            f.write("=" * 40 + "\n")
            f.write("      SCHOOL LIBRARY - FINE RECEIPT\n")
            f.write("=" * 40 + "\n")
            labels = ["Issue ID", "Member", "Book", "Issued on", "Due on",
                      "Returned on", "Fine paid (Rs.)"]
            for label, value in zip(labels, r):
                f.write("%-16s: %s\n" % (label, value))
            f.write("=" * 40 + "\n")
        return filename

    # ================= REPORTS =================
    def issued_list(self):
        """All books not yet returned: (issue, title, member, issued, due, late_days)."""
        rows = self.run("""SELECT i.issue_id, b.title, m.name, i.issue_date,
                           i.due_date FROM issues i, books b, members m
                           WHERE i.book_id=b.book_id
                           AND i.member_id=m.member_id
                           AND i.return_date IS NULL ORDER BY i.due_date""",
                        fetch="all")
        today = datetime.date.today()
        result = []
        for r in rows:
            late = (today - to_date(r[4])).days
            result.append((r[0], r[1], r[2], to_date(r[3]), to_date(r[4]),
                           max(late, 0)))
        return result

    def overdue_list(self):
        return [r for r in self.issued_list() if r[5] > 0]

    def member_history(self, member_id):
        rows = self.run("""SELECT i.issue_id, b.title, i.issue_date,
                           i.return_date, i.fine FROM issues i, books b
                           WHERE i.book_id=b.book_id AND i.member_id=%s
                           ORDER BY i.issue_date""", (member_id,),
                        fetch="all")
        return [(r[0], r[1], to_date(r[2]), to_date(r[3]), r[4])
                for r in rows]

    def stats(self):
        b = self.run("""SELECT COUNT(*), SUM(total_qty), SUM(available_qty)
                        FROM books""", fetch="one")
        members = self.run("SELECT COUNT(*) FROM members", fetch="one")[0]
        fine = self.run("SELECT SUM(fine) FROM issues", fetch="one")[0]
        total, avail = int(b[1] or 0), int(b[2] or 0)
        return {"titles": b[0], "copies": total, "available": avail,
                "issued": total - avail, "members": members,
                "overdue": len(self.overdue_list()), "fine": int(fine or 0)}

    def category_counts(self):
        return self.run("""SELECT category, SUM(total_qty) FROM books
                           GROUP BY category ORDER BY SUM(total_qty) DESC""",
                        fetch="all")

    def export_books_csv(self, filename="books_report.csv"):
        """Export the books table into a CSV file (file handling)."""
        rows = self.get_books()
        with open(filename, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["Book ID", "Title", "Author", "Publisher",
                        "Category", "Price", "Total", "Available"])
            w.writerows(rows)
        return len(rows), filename

    # ================= SAMPLE DATA =================
    def load_sample_data(self):
        if self.run("SELECT COUNT(*) FROM books", fetch="one")[0] > 0:
            return False, "Data already present - sample data not loaded."
        today = datetime.date.today()
        books = [
            (1, "Computer Science with Python", "Sumita Arora",
             "Dhanpat Rai", "Textbook", 650, 5, 5),
            (2, "Concepts of Physics Vol 1", "H.C. Verma", "Bharati Bhawan",
             "Textbook", 420, 4, 4),
            (3, "Wings of Fire", "A.P.J. Abdul Kalam", "Universities Press",
             "Biography", 299, 3, 3),
            (4, "The Alchemist", "Paulo Coelho", "HarperCollins",
             "Fiction", 350, 2, 2),
            (5, "Godan", "Munshi Premchand", "Rajkamal", "Hindi", 250, 2, 2),
            (6, "NCERT Mathematics XII Part 1", "NCERT", "NCERT",
             "Textbook", 180, 6, 6),
            (7, "A Brief History of Time", "Stephen Hawking", "Bantam",
             "Science", 399, 2, 2),
            (8, "Malgudi Days", "R.K. Narayan", "Penguin", "Fiction",
             275, 3, 3),
            (9, "Ignited Minds", "A.P.J. Abdul Kalam", "Penguin",
             "Biography", 225, 2, 2),
            (10, "Sapiens", "Yuval Noah Harari", "Vintage", "Science",
             499, 2, 2),
        ]
        members = [
            (1, "Aarav Sharma", "XII-A", "9876543210"),
            (2, "Diya Patel", "XII-B", "9876501234"),
            (3, "Kabir Singh", "XI-A", "9812345678"),
            (4, "Ananya Gupta", "XII-A", "9898989898"),
            (5, "Riya Verma", "XII-C", "9000011111"),
        ]
        for b in books:
            self.run("INSERT INTO books VALUES(%s,%s,%s,%s,%s,%s,%s,%s)", b)
        for m in members:
            self.run("INSERT INTO members VALUES(%s,%s,%s,%s,%s)",
                     m + (today - datetime.timedelta(days=60),))
        # a few issues (two of them overdue) so the dashboard has data
        issues = [(1, 1, 1, 20), (2, 3, 2, 17), (3, 4, 3, 5),
                  (4, 7, 4, 2), (5, 2, 5, 9)]
        for issue_id, book_id, member_id, days_ago in issues:
            d = today - datetime.timedelta(days=days_ago)
            self.run("INSERT INTO issues VALUES(%s,%s,%s,%s,%s,NULL,0)",
                     (issue_id, book_id, member_id, d,
                      d + datetime.timedelta(days=ISSUE_DAYS)))
            self.run("""UPDATE books SET available_qty=available_qty-1
                        WHERE book_id=%s""", (book_id,))
        self.con.commit()
        return True, "Loaded %d books, %d members and %d issues." % (
            len(books), len(members), len(issues))
