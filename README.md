# 📚 Library Management System with LibBot

A desktop app for running a school library, made as a **Class XII Computer Science (083)** project.
It is written in **Python + Tkinter** and stores its data in **MySQL**. It also has **LibBot**, a chatbot
that lets the librarian manage the library by typing plain-English commands.

![Dashboard](screenshots/02_dashboard.jpg)

---

## ✨ Features

- **Login screen** protected by an admin password
- **Dashboard** with summary cards, a books-by-category chart and a list of due dates
- **Books:** add, search, edit and delete books, and export the list to CSV
- **Members:** add, search, edit and delete members, and see each member's issue history
- **Issue & Return:** due date set to 14 days ahead, at most 3 books per member, and the fine shown before return
- **Automatic fines:** ₹2 per late day, with a receipt saved as a `.txt` file
- **Reports:** overdue (defaulters) list, every issue record, and library totals
- **LibBot chatbot:** manage the library by typing commands, with quick suggestion buttons
- **Safe deletes:** books and members that have issue records cannot be deleted
- **Works without MySQL:** if MySQL isn't available, the app saves its data in a local SQLite file instead

---

## 🖥️ Screenshots

| Login | Books |
|---|---|
| ![Login](screenshots/01_login.jpg) | ![Books](screenshots/03_books.jpg) |
| **Issue & Return** | **Reports** |
| ![Issue & Return](screenshots/05_issue_return.jpg) | ![Reports](screenshots/06_reports.jpg) |

**LibBot Chatbot**

![LibBot](screenshots/07_chat.jpg)

---

## 🚀 How to Run

### 1. Requirements
- Python **3.8 or newer**. Tkinter comes with Python.
- MySQL Server 8 is **optional**. Without it, the app uses SQLite.

### 2. Download the project
```bash
git clone https://github.com/priyanshisoni14/Library-Management-System.git
cd Library-Management-System
```

### 3. Start the app

**macOS / Linux**
```bash
python3 main.py
```

**Windows**
```bash
python main.py
```

### 4. Log in
| Username | Password |
|---|---|
| `admin` | `admin123` |

Then click **Load Sample Data** on the dashboard to add 10 books, 5 members and a few borrowed books for a demo.

---

## 🌐 Web Version (Streamlit)

`streamlit_app.py` is a web version of the same app. It uses the same `database.py` and `chatbot.py`,
so the database and LibBot work the same way. It has a dashboard, books, members, issue/return, reports
and the LibBot chat.

### Run it on your computer
```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```
The app opens at http://localhost:8501. Log in with `admin123`.

### Put it online for free (Streamlit Community Cloud)
1. Push this repository to GitHub, including `requirements.txt` and the `.streamlit/` folder.
2. Go to **https://share.streamlit.io**, sign in with GitHub and click **Create app**.
3. Choose the repository `Library-Management-System`, branch `main` and main file `streamlit_app.py`.
4. Open **Advanced settings → Secrets** and paste:
   ```toml
   ADMIN_PASSWORD = "choose-your-own-password"
   ```
5. Click **Deploy**. You get a public link like `https://<your-app>.streamlit.app`.

> ⚠️ **About saving data online:** without MySQL, the online app keeps its data in a SQLite file.
> Streamlit Cloud **wipes that file whenever the app restarts or goes to sleep**, so the data is only
> good for a demo. Click *Load Sample Data* to fill it again.
> To keep data permanently, connect a free hosted MySQL database (for example Aiven or TiDB Cloud)
> by adding this to the Secrets (see `.streamlit/secrets.toml.example`):
> ```toml
> [mysql]
> host = "your-mysql-host"
> port = 3306
> user = "your_user"
> password = "your_password"
> database = "library_db"
> ```
> Anyone who knows the admin password can change the data, so set your own `ADMIN_PASSWORD`.

---

## 🐬 Using MySQL (recommended for the school submission)

1. Install and start **MySQL Server**.
2. Install the connector:
   ```bash
   pip install mysql-connector-python
   ```
3. Open `database.py` and set your MySQL password:
   ```python
   DB_PASSWORD = "your_mysql_password"
   ```
4. Run `python main.py`. The database `library_db` and its tables are created automatically.

The sidebar shows **DB: MySQL** when the app is connected to MySQL, or **DB: SQLite** when it is using the local file.

---

## 🤖 LibBot Commands

| What you type | What it does |
|---|---|
| `help` | Shows all commands |
| `search Kalam` / `do you have Kalam` | Searches books by title, author or category |
| `is Godan available?` | Checks how many copies are available |
| `issue Wings of Fire to Diya` | Issues a book (IDs work too: `issue 3 to 2`) |
| `return 2` | Returns a book by its issue ID and works out the fine |
| `issued` | Lists all books currently issued |
| `overdue` | Lists late books and their fines |
| `who has Sapiens` | Shows who has a book |
| `history Aarav` | Shows a member's issue history |
| `fine Aarav` | Shows a member's pending fine and fine paid so far |
| `add book Clean Code by Robert Martin, 2 copies` | Adds a book |
| `add member Neha Joshi class XII-B` | Adds a member |
| `stats` | Shows the library summary |
| `list books` / `list members` | Shows all records |

LibBot is **rule-based**: it uses Python's `re` (regular expression) module to work out what each command means.
It does not need the internet or an API key.

---

## 📁 Project Structure

```
Library-Management-System/
├── main.py                  # Desktop GUI (Tkinter): login, dashboard, books, members, issue/return, reports, chat
├── streamlit_app.py         # Web version (Streamlit), same features in the browser
├── database.py              # All database work (MySQL, with SQLite fallback)
├── chatbot.py               # LibBot – understands commands and calls database.py
├── library_management.py    # Older text-menu version of the project (optional)
├── requirements.txt         # Python packages for the web version
├── .streamlit/
│   ├── config.toml          # Web app colour theme
│   └── secrets.toml.example # Example secrets (admin password, MySQL)
├── screenshots/             # Images used in this README
└── README.md
```

Files created while the app runs:
- `library.db` holds the data when the app uses SQLite instead of MySQL
- `fine_receipt_<id>.txt` is the receipt for a late return
- `books_report.csv` is the exported list of books

---

## 🗄️ Database Design (`library_db`)

| Table | Columns |
|---|---|
| **books** | book_id (PK), title, author, publisher, category, price, total_qty, available_qty |
| **members** | member_id (PK), name, class_sec, phone, join_date |
| **issues** | issue_id (PK), book_id (FK), member_id (FK), issue_date, due_date, return_date, fine |

---

## ⚙️ Settings (in `database.py`)

| Setting | Default | Meaning |
|---|---|---|
| `ISSUE_DAYS` | 14 | Number of days a book can be kept |
| `FINE_PER_DAY` | 2 | Fine (₹) for each late day |
| `MAX_BOOKS_PER_MEMBER` | 3 | Most books a member can hold at once |

The login password is `ADMIN_PASSWORD` in `main.py`.

---

## 📘 Concepts Used (CBSE Class XII)

Python–MySQL connectivity · SQL (CREATE, INSERT, SELECT, UPDATE, DELETE, JOIN, GROUP BY, LIKE) ·
user-defined functions · classes · text and CSV file handling · exception handling ·
`datetime` · `re` (regular expressions) · Tkinter GUI

---

## 🔮 Future Scope

- A student login on the web version so students can search for and reserve books
- Barcode or QR scanning for faster issue and return
- SMS or e-mail reminders before the due date
- An AI language model for LibBot, with Hindi support

---

## 👩‍🎓 Author

**Rakshita Soni**, Class XII-A, Queens' College, Indore
Guided by **Ms. Preeti Vyas**, HOD of Computer Science
Session 2026–27
