"""
=====================================================================
            LIBRARY MANAGEMENT SYSTEM
            Class XII Computer Science Project
            Front End : Python 3
            Back End  : MySQL (connected using mysql-connector-python)
=====================================================================
Before running:
    1. Install MySQL Server and start it.
    2. Install the connector:   pip install mysql-connector-python
    3. Change DB_PASSWORD below to your MySQL root password.
    4. Run:  python library_management.py
=====================================================================
"""

import csv
import datetime
import mysql.connector

# ---------------- CONFIGURATION ----------------
DB_HOST = "localhost"
DB_USER = "root"
DB_PASSWORD = "root"          # <-- change to your MySQL password
DB_NAME = "library_db"

ADMIN_PASSWORD = "admin123"   # password to open the software
ISSUE_DAYS = 14               # a book can be kept for 14 days
FINE_PER_DAY = 2              # fine (Rs.) for each late day
MAX_BOOKS_PER_MEMBER = 3      # a member can hold at most 3 books


# ---------------- DATABASE CONNECTION ----------------
def connect():
    """Connect to MySQL, create the database and tables if needed."""
    con = mysql.connector.connect(host=DB_HOST, user=DB_USER,
                                  password=DB_PASSWORD)
    cur = con.cursor()
    cur.execute("CREATE DATABASE IF NOT EXISTS " + DB_NAME)
    cur.execute("USE " + DB_NAME)

    cur.execute("""CREATE TABLE IF NOT EXISTS books(
                       book_id INT PRIMARY KEY,
                       title VARCHAR(100) NOT NULL,
                       author VARCHAR(60),
                       publisher VARCHAR(60),
                       category VARCHAR(30),
                       price DECIMAL(8,2),
                       total_qty INT,
                       available_qty INT)""")

    cur.execute("""CREATE TABLE IF NOT EXISTS members(
                       member_id INT PRIMARY KEY,
                       name VARCHAR(50) NOT NULL,
                       class_sec VARCHAR(10),
                       phone VARCHAR(15),
                       join_date DATE)""")

    cur.execute("""CREATE TABLE IF NOT EXISTS issues(
                       issue_id INT PRIMARY KEY,
                       book_id INT,
                       member_id INT,
                       issue_date DATE,
                       due_date DATE,
                       return_date DATE,
                       fine INT DEFAULT 0,
                       FOREIGN KEY (book_id) REFERENCES books(book_id),
                       FOREIGN KEY (member_id) REFERENCES members(member_id))""")
    con.commit()
    return con, cur


# ---------------- HELPER FUNCTIONS ----------------
def line(ch="-", n=78):
    print(ch * n)


def read_int(msg):
    """Keep asking until the user types a valid whole number."""
    while True:
        value = input(msg).strip()
        if value.isdigit():
            return int(value)
        print("  ! Please enter a valid number.")


def read_float(msg):
    while True:
        try:
            return float(input(msg).strip())
        except ValueError:
            print("  ! Please enter a valid amount.")


def to_date(value):
    """MySQL returns DATE columns as datetime.date; convert strings too."""
    if isinstance(value, datetime.date):
        return value
    return datetime.datetime.strptime(str(value), "%Y-%m-%d").date()


def next_id(cur, table, column):
    cur.execute("SELECT MAX(" + column + ") FROM " + table)
    row = cur.fetchone()
    return 1 if row[0] is None else row[0] + 1


def print_books(rows):
    if not rows:
        print("  No books found.")
        return
    line()
    print("%-5s %-28s %-18s %-12s %7s %5s" %
          ("ID", "TITLE", "AUTHOR", "CATEGORY", "PRICE", "AVL"))
    line()
    for r in rows:
        print("%-5s %-28s %-18s %-12s %7.2f %2s/%-2s" %
              (r[0], str(r[1])[:28], str(r[2])[:18], str(r[4])[:12],
               float(r[5]), r[7], r[6]))
    line()


def print_members(rows):
    if not rows:
        print("  No members found.")
        return
    line()
    print("%-6s %-25s %-10s %-14s %-12s" %
          ("ID", "NAME", "CLASS", "PHONE", "JOINED"))
    line()
    for r in rows:
        print("%-6s %-25s %-10s %-14s %-12s" % (r[0], r[1], r[2], r[3], r[4]))
    line()


# ================= BOOK MANAGEMENT =================
def add_book(con, cur):
    print("\n--- ADD NEW BOOK ---")
    book_id = next_id(cur, "books", "book_id")
    print("Book ID (auto) :", book_id)
    title = input("Title          : ").strip()
    if title == "":
        print("  ! Title cannot be empty.")
        return
    author = input("Author         : ").strip()
    publisher = input("Publisher      : ").strip()
    category = input("Category       : ").strip()
    price = read_float("Price (Rs.)    : ")
    qty = read_int("Quantity       : ")
    cur.execute("INSERT INTO books VALUES(%s,%s,%s,%s,%s,%s,%s,%s)",
                (book_id, title, author, publisher, category, price, qty, qty))
    con.commit()
    print("  Book added successfully.")


def view_books(cur):
    print("\n--- ALL BOOKS ---")
    cur.execute("SELECT * FROM books ORDER BY book_id")
    print_books(cur.fetchall())


def search_book(cur):
    print("\n--- SEARCH BOOK ---")
    print("1. By Title   2. By Author   3. By Category   4. By Book ID")
    ch = input("Choice: ").strip()
    if ch == "4":
        cur.execute("SELECT * FROM books WHERE book_id=%s",
                    (read_int("Book ID: "),))
    elif ch in ("1", "2", "3"):
        column = {"1": "title", "2": "author", "3": "category"}[ch]
        word = input("Enter text to search: ").strip()
        cur.execute("SELECT * FROM books WHERE " + column + " LIKE %s",
                    ("%" + word + "%",))
    else:
        print("  ! Invalid choice.")
        return
    print_books(cur.fetchall())


def update_book(con, cur):
    print("\n--- UPDATE BOOK ---")
    book_id = read_int("Book ID to update: ")
    cur.execute("SELECT * FROM books WHERE book_id=%s", (book_id,))
    row = cur.fetchone()
    if row is None:
        print("  ! Book not found.")
        return
    print_books([row])
    print("Press Enter to keep the old value.")
    title = input("New title     : ").strip() or row[1]
    author = input("New author    : ").strip() or row[2]
    price_txt = input("New price     : ").strip()
    price = float(price_txt) if price_txt else float(row[5])
    add_txt = input("Add copies    : ").strip()
    add = int(add_txt) if add_txt.isdigit() else 0
    cur.execute("""UPDATE books SET title=%s, author=%s, price=%s,
                   total_qty=total_qty+%s, available_qty=available_qty+%s
                   WHERE book_id=%s""",
                (title, author, price, add, add, book_id))
    con.commit()
    print("  Book updated successfully.")


def delete_book(con, cur):
    print("\n--- DELETE BOOK ---")
    book_id = read_int("Book ID to delete: ")
    cur.execute("SELECT COUNT(*) FROM issues WHERE book_id=%s "
                "AND return_date IS NULL", (book_id,))
    if cur.fetchone()[0] > 0:
        print("  ! This book is currently issued. Cannot delete.")
        return
    cur.execute("SELECT COUNT(*) FROM issues WHERE book_id=%s", (book_id,))
    if cur.fetchone()[0] > 0:
        print("  ! This book has issue history. Cannot delete.")
        return
    cur.execute("DELETE FROM books WHERE book_id=%s", (book_id,))
    con.commit()
    if cur.rowcount == 0:
        print("  ! Book not found.")
    else:
        print("  Book deleted successfully.")


def book_menu(con, cur):
    while True:
        print("\n========== BOOK MANAGEMENT ==========")
        print("1. Add Book\n2. View All Books\n3. Search Book")
        print("4. Update Book\n5. Delete Book\n0. Back")
        ch = input("Enter choice: ").strip()
        if ch == "1":
            add_book(con, cur)
        elif ch == "2":
            view_books(cur)
        elif ch == "3":
            search_book(cur)
        elif ch == "4":
            update_book(con, cur)
        elif ch == "5":
            delete_book(con, cur)
        elif ch == "0":
            break
        else:
            print("  ! Invalid choice.")


# ================= MEMBER MANAGEMENT =================
def add_member(con, cur):
    print("\n--- ADD NEW MEMBER ---")
    member_id = next_id(cur, "members", "member_id")
    print("Member ID (auto):", member_id)
    name = input("Name           : ").strip()
    if name == "":
        print("  ! Name cannot be empty.")
        return
    class_sec = input("Class-Section  : ").strip()
    phone = input("Phone          : ").strip()
    cur.execute("INSERT INTO members VALUES(%s,%s,%s,%s,%s)",
                (member_id, name, class_sec, phone, datetime.date.today()))
    con.commit()
    print("  Member added successfully.")


def view_members(cur):
    print("\n--- ALL MEMBERS ---")
    cur.execute("SELECT * FROM members ORDER BY member_id")
    print_members(cur.fetchall())


def search_member(cur):
    print("\n--- SEARCH MEMBER ---")
    word = input("Enter name (or part of name): ").strip()
    cur.execute("SELECT * FROM members WHERE name LIKE %s",
                ("%" + word + "%",))
    print_members(cur.fetchall())


def delete_member(con, cur):
    print("\n--- DELETE MEMBER ---")
    member_id = read_int("Member ID to delete: ")
    cur.execute("SELECT COUNT(*) FROM issues WHERE member_id=%s "
                "AND return_date IS NULL", (member_id,))
    if cur.fetchone()[0] > 0:
        print("  ! Member has not returned all books. Cannot delete.")
        return
    cur.execute("SELECT COUNT(*) FROM issues WHERE member_id=%s", (member_id,))
    if cur.fetchone()[0] > 0:
        print("  ! Member has issue history. Cannot delete.")
        return
    cur.execute("DELETE FROM members WHERE member_id=%s", (member_id,))
    con.commit()
    if cur.rowcount == 0:
        print("  ! Member not found.")
    else:
        print("  Member deleted successfully.")


def member_menu(con, cur):
    while True:
        print("\n========= MEMBER MANAGEMENT =========")
        print("1. Add Member\n2. View All Members\n3. Search Member")
        print("4. Delete Member\n0. Back")
        ch = input("Enter choice: ").strip()
        if ch == "1":
            add_member(con, cur)
        elif ch == "2":
            view_members(cur)
        elif ch == "3":
            search_member(cur)
        elif ch == "4":
            delete_member(con, cur)
        elif ch == "0":
            break
        else:
            print("  ! Invalid choice.")


# ================= ISSUE / RETURN =================
def issue_book(con, cur):
    print("\n--- ISSUE BOOK ---")
    member_id = read_int("Member ID : ")
    cur.execute("SELECT name FROM members WHERE member_id=%s", (member_id,))
    member = cur.fetchone()
    if member is None:
        print("  ! Member not found.")
        return

    cur.execute("SELECT COUNT(*) FROM issues WHERE member_id=%s "
                "AND return_date IS NULL", (member_id,))
    if cur.fetchone()[0] >= MAX_BOOKS_PER_MEMBER:
        print("  !", member[0], "already has", MAX_BOOKS_PER_MEMBER,
              "books. Return one first.")
        return

    book_id = read_int("Book ID   : ")
    cur.execute("SELECT title, available_qty FROM books WHERE book_id=%s",
                (book_id,))
    book = cur.fetchone()
    if book is None:
        print("  ! Book not found.")
        return
    if book[1] <= 0:
        print("  ! Sorry, no copy of '" + book[0] + "' is available now.")
        return

    today = datetime.date.today()
    due = today + datetime.timedelta(days=ISSUE_DAYS)
    issue_id = next_id(cur, "issues", "issue_id")
    cur.execute("INSERT INTO issues VALUES(%s,%s,%s,%s,%s,NULL,0)",
                (issue_id, book_id, member_id, today, due))
    cur.execute("UPDATE books SET available_qty=available_qty-1 "
                "WHERE book_id=%s", (book_id,))
    con.commit()
    print("  Book '" + book[0] + "' issued to " + member[0] + ".")
    print("  Issue ID:", issue_id, "| Due date:", due.strftime("%d-%m-%Y"))


def return_book(con, cur):
    print("\n--- RETURN BOOK ---")
    issue_id = read_int("Issue ID : ")
    cur.execute("SELECT book_id, member_id, due_date FROM issues "
                "WHERE issue_id=%s AND return_date IS NULL", (issue_id,))
    row = cur.fetchone()
    if row is None:
        print("  ! No pending issue with this ID.")
        return
    book_id, member_id, due = row[0], row[1], to_date(row[2])
    today = datetime.date.today()
    late_days = (today - due).days
    fine = late_days * FINE_PER_DAY if late_days > 0 else 0

    cur.execute("UPDATE issues SET return_date=%s, fine=%s WHERE issue_id=%s",
                (today, fine, issue_id))
    cur.execute("UPDATE books SET available_qty=available_qty+1 "
                "WHERE book_id=%s", (book_id,))
    con.commit()
    print("  Book returned successfully.")
    if fine > 0:
        print("  Returned", late_days, "day(s) late. FINE = Rs.", fine)
        print_receipt(cur, issue_id)
    else:
        print("  Returned on time. No fine.")


def print_receipt(cur, issue_id):
    """Write a fine receipt to a text file (file handling)."""
    cur.execute("""SELECT i.issue_id, m.name, b.title, i.issue_date,
                          i.due_date, i.return_date, i.fine
                   FROM issues i, members m, books b
                   WHERE i.member_id=m.member_id AND i.book_id=b.book_id
                   AND i.issue_id=%s""", (issue_id,))
    r = cur.fetchone()
    filename = "fine_receipt_" + str(issue_id) + ".txt"
    with open(filename, "w") as f:
        f.write("=" * 40 + "\n")
        f.write("      SCHOOL LIBRARY - FINE RECEIPT\n")
        f.write("=" * 40 + "\n")
        f.write("Issue ID    : " + str(r[0]) + "\n")
        f.write("Member      : " + str(r[1]) + "\n")
        f.write("Book        : " + str(r[2]) + "\n")
        f.write("Issued on   : " + str(r[3]) + "\n")
        f.write("Due on      : " + str(r[4]) + "\n")
        f.write("Returned on : " + str(r[5]) + "\n")
        f.write("Fine paid   : Rs. " + str(r[6]) + "\n")
        f.write("=" * 40 + "\n")
    print("  Receipt saved as", filename)


# ================= REPORTS =================
def issued_books_report(cur):
    print("\n--- BOOKS CURRENTLY ISSUED ---")
    cur.execute("""SELECT i.issue_id, b.title, m.name, i.issue_date, i.due_date
                   FROM issues i, books b, members m
                   WHERE i.book_id=b.book_id AND i.member_id=m.member_id
                   AND i.return_date IS NULL ORDER BY i.due_date""")
    rows = cur.fetchall()
    if not rows:
        print("  No book is issued at present.")
        return
    line()
    print("%-6s %-28s %-20s %-11s %-11s" %
          ("ISSUE", "BOOK", "MEMBER", "ISSUED", "DUE"))
    line()
    for r in rows:
        print("%-6s %-28s %-20s %-11s %-11s" %
              (r[0], str(r[1])[:28], str(r[2])[:20], r[3], r[4]))
    line()


def overdue_report(cur):
    print("\n--- OVERDUE BOOKS ---")
    cur.execute("""SELECT i.issue_id, b.title, m.name, m.phone, i.due_date
                   FROM issues i, books b, members m
                   WHERE i.book_id=b.book_id AND i.member_id=m.member_id
                   AND i.return_date IS NULL""")
    today = datetime.date.today()
    found = False
    for r in cur.fetchall():
        late = (today - to_date(r[4])).days
        if late > 0:
            if not found:
                line()
                print("%-6s %-25s %-18s %-12s %5s %6s" %
                      ("ISSUE", "BOOK", "MEMBER", "PHONE", "LATE", "FINE"))
                line()
                found = True
            print("%-6s %-25s %-18s %-12s %5s %6s" %
                  (r[0], str(r[1])[:25], str(r[2])[:18], r[3], late,
                   late * FINE_PER_DAY))
    if found:
        line()
    else:
        print("  No overdue books. Great!")


def member_history(cur):
    print("\n--- MEMBER ISSUE HISTORY ---")
    member_id = read_int("Member ID: ")
    cur.execute("""SELECT i.issue_id, b.title, i.issue_date, i.return_date,
                          i.fine
                   FROM issues i, books b
                   WHERE i.book_id=b.book_id AND i.member_id=%s
                   ORDER BY i.issue_date""", (member_id,))
    rows = cur.fetchall()
    if not rows:
        print("  No records found.")
        return
    line()
    print("%-6s %-30s %-11s %-11s %5s" %
          ("ISSUE", "BOOK", "ISSUED", "RETURNED", "FINE"))
    line()
    total = 0
    for r in rows:
        returned = r[3] if r[3] is not None else "Not yet"
        print("%-6s %-30s %-11s %-11s %5s" %
              (r[0], str(r[1])[:30], r[2], returned, r[4]))
        total += r[4]
    line()
    print("  Total fine paid: Rs.", total)


def library_summary(cur):
    print("\n--- LIBRARY SUMMARY ---")
    cur.execute("SELECT COUNT(*), SUM(total_qty), SUM(available_qty) FROM books")
    titles, total, available = cur.fetchone()
    cur.execute("SELECT COUNT(*) FROM members")
    members = cur.fetchone()[0]
    cur.execute("SELECT SUM(fine) FROM issues")
    fine = cur.fetchone()[0]
    print("  Book titles        :", titles)
    print("  Total copies       :", total or 0)
    print("  Copies available   :", available or 0)
    print("  Copies issued      :", (total or 0) - (available or 0))
    print("  Registered members :", members)
    print("  Total fine collected: Rs.", fine or 0)
    cur.execute("""SELECT category, COUNT(*) FROM books
                   GROUP BY category ORDER BY COUNT(*) DESC""")
    print("\n  Books by category:")
    for r in cur.fetchall():
        print("    %-15s %s" % (r[0], r[1]))


def export_csv(cur):
    """Export the books table to a CSV file (file handling)."""
    cur.execute("SELECT * FROM books ORDER BY book_id")
    rows = cur.fetchall()
    with open("books_report.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Book ID", "Title", "Author", "Publisher",
                         "Category", "Price", "Total", "Available"])
        for r in rows:
            writer.writerow(r)
    print("  ", len(rows), "records exported to books_report.csv")


def report_menu(cur):
    while True:
        print("\n============== REPORTS ==============")
        print("1. Books Currently Issued\n2. Overdue Books")
        print("3. Member Issue History\n4. Library Summary")
        print("5. Export Books to CSV\n0. Back")
        ch = input("Enter choice: ").strip()
        if ch == "1":
            issued_books_report(cur)
        elif ch == "2":
            overdue_report(cur)
        elif ch == "3":
            member_history(cur)
        elif ch == "4":
            library_summary(cur)
        elif ch == "5":
            export_csv(cur)
        elif ch == "0":
            break
        else:
            print("  ! Invalid choice.")


# ================= SAMPLE DATA =================
def load_sample_data(con, cur):
    cur.execute("SELECT COUNT(*) FROM books")
    if cur.fetchone()[0] > 0:
        print("  Data already present. Sample data not loaded.")
        return
    books = [
        (1, "Computer Science with Python", "Sumita Arora", "Dhanpat Rai",
         "Textbook", 650, 5, 5),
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
        (8, "Malgudi Days", "R.K. Narayan", "Penguin", "Fiction", 275, 3, 3),
    ]
    members = [
        (1, "Aarav Sharma", "XII-A", "9876543210", datetime.date.today()),
        (2, "Diya Patel", "XII-B", "9876501234", datetime.date.today()),
        (3, "Kabir Singh", "XI-A", "9812345678", datetime.date.today()),
        (4, "Ananya Gupta", "XII-A", "9898989898", datetime.date.today()),
    ]
    for b in books:
        cur.execute("INSERT INTO books VALUES(%s,%s,%s,%s,%s,%s,%s,%s)", b)
    for m in members:
        cur.execute("INSERT INTO members VALUES(%s,%s,%s,%s,%s)", m)
    con.commit()
    print("  Sample data loaded:", len(books), "books and",
          len(members), "members.")


# ================= MAIN PROGRAM =================
def login():
    for attempt in range(3):
        pwd = input("Enter admin password: ")
        if pwd == ADMIN_PASSWORD:
            return True
        print("  ! Wrong password.", 2 - attempt, "attempt(s) left.")
    return False


def main():
    line("=")
    print("                    LIBRARY MANAGEMENT SYSTEM")
    line("=")
    if not login():
        print("Access denied.")
        return
    try:
        con, cur = connect()
    except mysql.connector.Error as e:
        print("Could not connect to MySQL:", e)
        print("Check that MySQL is running and DB_PASSWORD is correct.")
        return

    while True:
        print("\n=============== MAIN MENU ===============")
        print("1. Book Management")
        print("2. Member Management")
        print("3. Issue Book")
        print("4. Return Book")
        print("5. Reports")
        print("6. Load Sample Data")
        print("0. Exit")
        ch = input("Enter choice: ").strip()
        if ch == "1":
            book_menu(con, cur)
        elif ch == "2":
            member_menu(con, cur)
        elif ch == "3":
            issue_book(con, cur)
        elif ch == "4":
            return_book(con, cur)
        elif ch == "5":
            report_menu(cur)
        elif ch == "6":
            load_sample_data(con, cur)
        elif ch == "0":
            con.close()
            print("Thank you for using the Library Management System!")
            break
        else:
            print("  ! Invalid choice.")


if __name__ == "__main__":
    main()
