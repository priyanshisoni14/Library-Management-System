"""
chatbot.py  -  "LibBot", a rule-based chatbot for the library.

The librarian can type commands in simple English, e.g.
    issue Wings of Fire to Aarav
    return 3
    do you have Kalam?
    who has The Alchemist
    show overdue books
The bot understands the sentence using regular expressions (re module)
and then calls the LibraryDB methods to do the actual work.
"""

import random
import re

from database import FINE_PER_DAY

HELP_TEXT = """Here's what I can do:

📚  search <title/author>       e.g. search Kalam
✅  is <title> available        e.g. is Godan available
📤  issue <book> to <member>    e.g. issue Wings of Fire to Diya
📥  return <issue id>           e.g. return 2
⏰  overdue                     list late books & fines
🙋  who has <book>              e.g. who has Sapiens
🧾  history <member>            e.g. history Aarav
💰  fine <member>               fine due for a member
➕  add book <title> by <author>
➕  add member <name> class <class>
📊  stats                       library summary
📋  list books / list members

You can use IDs or names - e.g. "issue 3 to 2" works too!"""

GREETINGS = ["Hello! 👋 I'm LibBot. How can I help you today?",
             "Hi there! 📚 Ask me to issue, return or find a book.",
             "Hey! Type 'help' to see everything I can do."]


class LibBot:
    def __init__(self, db):
        self.db = db

    def reply(self, message):
        """Return the bot's answer for one message."""
        text = message.strip()
        low = text.lower().rstrip("?!. ")
        if not low:
            return "Please type something 🙂"
        try:
            return self.understand(text, low)
        except Exception as e:      # never crash the GUI
            return "Oops, something went wrong: " + str(e)

    # ---------------- intent matching ----------------
    def understand(self, text, low):
        if re.fullmatch(r"(hi|hello|hey|namaste|good (morning|afternoon|evening))\b.*", low):
            return random.choice(GREETINGS)
        if low in ("help", "commands", "what can you do", "menu", "?"):
            return HELP_TEXT
        if re.search(r"\b(thanks|thank you|thx)\b", low):
            return "You're welcome! 😊"
        if re.search(r"\b(bye|exit|quit)\b", low):
            return "Goodbye! Happy reading 📖"

        m = re.match(r"add book (.+?) by (.+?)(?:,?\s*(\d+)\s*cop(?:y|ies))?$",
                     text, re.I)
        if m:
            qty = int(m.group(3)) if m.group(3) else 1
            ok, msg = self.db.add_book(m.group(1), m.group(2), "",
                                       "General", 0, qty)
            return ("✅ " if ok else "⚠️ ") + msg

        m = re.match(r"add member (.+?)(?:\s+(?:of\s+)?class\s+(\S+))?$",
                     text, re.I)
        if m:
            ok, msg = self.db.add_member(m.group(1), m.group(2) or "", "")
            return ("✅ " if ok else "⚠️ ") + msg

        m = re.match(r"issue (?:book\s+)?(.+?) to (?:member\s+)?(.+)$",
                     text, re.I)
        if m:
            return self.issue(m.group(1), m.group(2).rstrip("?!. "))

        m = re.match(r"return (?:issue\s+)?(?:id\s+)?#?(\d+)$", low)
        if m:
            ok, msg, fine = self.db.return_book(int(m.group(1)))
            return ("📥 " if ok else "⚠️ ") + msg
        if low.startswith("return"):
            return ("Please tell me the Issue ID, e.g. 'return 3'.\n"
                    "Type 'issued' to see all issue IDs.")

        if re.search(r"\b(overdue|late|defaulters?)\b", low):
            return self.overdue()
        if low in ("issued", "issued books", "show issued",
                   "list issued", "books issued"):
            return self.issued()

        m = re.match(r"who (?:has|took|borrowed) (.+)$", low)
        if m:
            return self.who_has(m.group(1))

        m = re.match(r"(?:history|books of|history of) (.+)$", low)
        if m:
            return self.history(m.group(1))

        m = re.match(r"(?:fine|fine of|fine for|dues?) (.+)$", low)
        if m:
            return self.fine(m.group(1))

        m = re.match(r"(?:is|are) (.+?) available$", low) or \
            re.match(r"(?:available|availability of) (.+)$", low)
        if m:
            return self.available(m.group(1))

        m = re.match(r"(?:search|find|do you have|look for|any book on) (.+)$",
                     low)
        if m:
            return self.search(m.group(1))

        if re.search(r"\b(stats|summary|report|how many|total)\b", low):
            return self.stats()
        if re.search(r"\b(list|show|all)\b.*\bbooks?\b", low):
            return self.list_books()
        if re.search(r"\b(list|show|all)\b.*\bmembers?\b", low):
            return self.list_members()

        # last try: maybe the user just typed a book name
        rows = self.db.get_books(low)
        if rows:
            return "I found these books for '%s':\n%s" % (
                text, self.format_books(rows[:5]))
        return ("🤔 Sorry, I didn't understand that.\n"
                "Try: 'search Kalam', 'issue 3 to 2', 'overdue' or 'help'.")

    # ---------------- actions ----------------
    def format_books(self, rows):
        out = []
        for r in rows:
            status = "✅ %d available" % r[7] if r[7] > 0 else "❌ all issued"
            out.append("#%d  %s - %s  (%s)" % (r[0], r[1], r[2], status))
        return "\n".join(out)

    def issue(self, book_text, member_text):
        book = self.db.find_book(book_text)
        if book is None:
            return "⚠️ I couldn't find a book matching '%s'." % book_text
        member = self.db.find_member(member_text)
        if member is None:
            return "⚠️ I couldn't find a member matching '%s'." % member_text
        ok, msg = self.db.issue_book(member[0], book[0])
        return ("📤 " if ok else "⚠️ ") + msg

    def overdue(self):
        rows = self.db.overdue_list()
        if not rows:
            return "🎉 No overdue books right now!"
        lines = ["⏰ %d overdue book(s):" % len(rows)]
        for r in rows:
            lines.append("Issue #%d  %s → %s  (%d days late, fine Rs. %d)"
                         % (r[0], r[1], r[2], r[5], r[5] * FINE_PER_DAY))
        return "\n".join(lines)

    def issued(self):
        rows = self.db.issued_list()
        if not rows:
            return "No books are issued right now."
        lines = ["📤 %d book(s) issued:" % len(rows)]
        for r in rows:
            lines.append("Issue #%d  %s → %s  (due %s)" % (
                r[0], r[1], r[2], r[4].strftime("%d %b")))
        return "\n".join(lines)

    def who_has(self, book_text):
        book = self.db.find_book(book_text)
        if book is None:
            return "⚠️ No book matches '%s'." % book_text
        rows = [r for r in self.db.issued_list() if r[1] == book[1]]
        if not rows:
            return "Nobody has '%s' right now - %d copies on the shelf." % (
                book[1], book[7])
        lines = ["'%s' is with:" % book[1]]
        for r in rows:
            lines.append("• %s (Issue #%d, due %s)" % (
                r[2], r[0], r[4].strftime("%d %b")))
        return "\n".join(lines)

    def history(self, member_text):
        member = self.db.find_member(member_text)
        if member is None:
            return "⚠️ No member matches '%s'." % member_text
        rows = self.db.member_history(member[0])
        if not rows:
            return "%s hasn't borrowed any book yet." % member[1]
        lines = ["🧾 History of %s (%s):" % (member[1], member[2])]
        for r in rows:
            status = "returned %s" % r[3].strftime("%d %b") if r[3] \
                else "NOT returned"
            lines.append("#%d  %s - %s" % (r[0], r[1], status))
        return "\n".join(lines)

    def fine(self, member_text):
        member = self.db.find_member(member_text)
        if member is None:
            return "⚠️ No member matches '%s'." % member_text
        due = [r for r in self.db.overdue_list() if r[2] == member[1]]
        paid = sum(r[4] for r in self.db.member_history(member[0]))
        if not due:
            return "💰 %s has no pending fine. (Fine paid so far: Rs. %d)" % (
                member[1], paid)
        total = sum(r[5] * FINE_PER_DAY for r in due)
        return "💰 %s owes Rs. %d for %d late book(s). Fine paid so far: Rs. %d" % (
            member[1], total, len(due), paid)

    def available(self, book_text):
        book = self.db.find_book(book_text)
        if book is None:
            return "⚠️ We don't have '%s' in the library." % book_text
        if book[7] > 0:
            return "✅ Yes! '%s' has %d of %d copies available (Book #%d)." % (
                book[1], book[7], book[6], book[0])
        return "❌ All %d copies of '%s' are issued. Try 'who has %s'." % (
            book[6], book[1], book[1])

    def search(self, word):
        rows = self.db.get_books(word)
        if not rows:
            return "🔍 No books found for '%s'." % word
        return "🔍 Found %d book(s):\n%s" % (len(rows), self.format_books(rows))

    def stats(self):
        s = self.db.stats()
        return ("📊 Library summary\n"
                "Titles: %d   Copies: %d\n"
                "Available: %d   Issued: %d\n"
                "Members: %d   Overdue: %d\n"
                "Fine collected: Rs. %d" % (
                    s["titles"], s["copies"], s["available"], s["issued"],
                    s["members"], s["overdue"], s["fine"]))

    def list_books(self):
        rows = self.db.get_books()
        if not rows:
            return "The library has no books yet. Try 'add book <title> by <author>'."
        return "📚 All books:\n" + self.format_books(rows)

    def list_members(self):
        rows = self.db.get_members()
        if not rows:
            return "No members yet. Try 'add member <name> class <class>'."
        return "🙋 Members:\n" + "\n".join(
            "#%d  %s (%s)" % (r[0], r[1], r[2]) for r in rows)
