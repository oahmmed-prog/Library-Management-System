"""
Library Management System (LMS)
Implementation using Python, Tkinter (GUI), and SQLite3 (Database)
Architecture: Boundary - Control - Entity (BCE) without external frameworks.
"""

import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk


# ==========================================
# 1. ENTITY CLASSES (Database Models)
# ==========================================
class User:
    """Represents a system user (Librarian or Member)."""

    def __init__(self, user_id: int, username: str, password: str, role: str):
        self.userId = user_id
        self.username = username
        self.password = password
        self.role = role

    def validateCredentials(self, input_password: str) -> bool:
        """Checks whether the provided password matches the stored password."""
        return self.password == input_password

    def getUserDetails(self) -> str:
        """Returns formatted user information."""
        return f"ID: {self.userId} | User: {self.username} ({self.role})"


class Book:
    """Represents a book record in the library catalog."""

    def __init__(self, book_id: int, isbn: str, title: str, author: str, category: str, available_copies: int):
        self.bookId = book_id
        self.isbn = isbn
        self.title = title
        self.author = author
        self.category = category
        self.availableCopies = available_copies

    def updateAvailability(self, count: int) -> None:
        """Updates the available copy count."""
        self.availableCopies += count

    def getBookInfo(self) -> str:
        """Returns a summary string of the book."""
        return f"[{self.isbn}] {self.title} by {self.author} - Copies: {self.availableCopies}"


# ==========================================
# 2. CONTROL CLASSES (Business Logic & DB)
# ==========================================
class AuthController:
    """Manages user authentication and database verification."""

    def __init__(self, db_connection: sqlite3.Connection):
        self.dbConnection = db_connection
        self.currentUser = None

    def login(self, username: str, password: str) -> bool:
        """Queries the database to verify user login credentials."""
        cursor = self.dbConnection.cursor()
        cursor.execute("SELECT user_id, username, password, role FROM users WHERE username = ?", (username,))
        row = cursor.fetchone()

        if row:
            user = User(row[0], row[1], row[2], row[3])
            if user.validateCredentials(password):
                self.currentUser = user
                return True
        return False

    def logout(self) -> None:
        """Clears the active user session."""
        self.currentUser = None


class BookController:
    """Handles adding, retrieving, and searching books in the database."""

    def __init__(self, db_connection: sqlite3.Connection):
        self.dbConnection = db_connection

    def addBook(self, isbn: str, title: str, author: str, category: str, copies: int) -> bool:
        """Inserts a new book into the database. Returns False if ISBN exists."""
        try:
            cursor = self.dbConnection.cursor()
            cursor.execute(
                "INSERT INTO books (isbn, title, author, category, available_copies) VALUES (?, ?, ?, ?, ?)",
                (isbn, title, author, category, copies)
            )
            self.dbConnection.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def searchBook(self, keyword: str) -> list:
        """Searches books by title, author, or ISBN."""
        cursor = self.dbConnection.cursor()
        pattern = f"%{keyword}%"
        cursor.execute(
            "SELECT book_id, isbn, title, author, category, available_copies FROM books "
            "WHERE title LIKE ? OR author LIKE ? OR isbn LIKE ?",
            (pattern, pattern, pattern)
        )
        return cursor.fetchall()

    def getAllBooks(self) -> list:
        """Retrieves all books from the catalog."""
        cursor = self.dbConnection.cursor()
        cursor.execute("SELECT book_id, isbn, title, author, category, available_copies FROM books")
        return cursor.fetchall()


# ==========================================
# 3. BOUNDARY CLASSES (Graphical Interfaces)
# ==========================================
class LoginUI:
    """Graphical interface for user authentication (Use Case 1: Login)."""

    def __init__(self, root: tk.Tk, auth_controller: AuthController, on_login_success):
        self.root = root
        self.authController = auth_controller
        self.onLoginSuccess = on_login_success
        self.frame = tk.Frame(self.root, padx=30, pady=30)
        self.usernameField = None
        self.passwordField = None
        self.displayLoginForm()

    def displayLoginForm(self) -> None:
        """Builds and displays the login widgets."""
        self.root.title("Library Management System - Login")
        self.root.geometry("420x280")
        self.frame.pack(expand=True)

        tk.Label(self.frame, text="Library Management System", font=("Arial", 14, "bold")).grid(row=0, column=0, columnspan=2, pady=(0, 15))

        tk.Label(self.frame, text="Username:", font=("Arial", 10)).grid(row=1, column=0, sticky="e", pady=5, padx=5)
        self.usernameField = tk.Entry(self.frame, width=25, font=("Arial", 10))
        self.usernameField.grid(row=1, column=1, pady=5)

        tk.Label(self.frame, text="Password:", font=("Arial", 10)).grid(row=2, column=0, sticky="e", pady=5, padx=5)
        self.passwordField = tk.Entry(self.frame, width=25, show="*", font=("Arial", 10))
        self.passwordField.grid(row=2, column=1, pady=5)

        login_btn = tk.Button(self.frame, text="Login", width=18, bg="#2c3e50", fg="white", font=("Arial", 10, "bold"), command=self.submitLogin)
        login_btn.grid(row=3, column=0, columnspan=2, pady=15)

    def submitLogin(self) -> None:
        """Validates input fields and triggers authentication."""
        username = self.usernameField.get().strip()
        password = self.passwordField.get().strip()

        if not username or not password:
            self.showMessage("Please enter both username and password.", is_error=True)
            return

        if self.authController.login(username, password):
            self.showMessage(f"Welcome, {self.authController.currentUser.username}!")
            self.frame.destroy()
            self.onLoginSuccess(self.authController.currentUser)
        else:
            self.showMessage("Invalid username or password.", is_error=True)

    def showMessage(self, msg: str, is_error: bool = False) -> None:
        """Displays feedback message boxes to the user."""
        if is_error:
            messagebox.showerror("Authentication Error", msg)
        else:
            messagebox.showinfo("Success", msg)


class BookUI:
    """Graphical interface for adding and viewing books (Use Case 2: Add Book)."""

    def __init__(self, root: tk.Tk, book_controller: BookController, current_user: User, on_logout):
        self.root = root
        self.bookController = book_controller
        self.currentUser = current_user
        self.onLogout = on_logout
        self.frame = tk.Frame(self.root, padx=20, pady=15)

        self.isbnField = None
        self.titleField = None
        self.authorField = None
        self.categoryField = None
        self.copiesField = None
        self.searchField = None
        self.tree = None

        self.displayAddBookForm()
        self.refreshBookList()

    def displayAddBookForm(self) -> None:
        """Builds the main dashboard for adding and searching books."""
        self.root.title("Library Management System - Catalog Management")
        self.root.geometry("760x520")
        self.frame.pack(fill="both", expand=True)

        # Header bar
        header = tk.Frame(self.frame)
        header.pack(fill="x", pady=(0, 10))
        tk.Label(header, text=f"Logged in as: {self.currentUser.username} ({self.currentUser.role})", font=("Arial", 10, "bold")).pack(side="left")
        tk.Button(header, text="Logout", bg="#c0392b", fg="white", command=self.handleLogout).pack(side="right")

        # Add Book Form Frame
        form_frame = tk.LabelFrame(self.frame, text="Add New Book", padx=10, pady=10, font=("Arial", 10, "bold"))
        form_frame.pack(fill="x", pady=5)

        tk.Label(form_frame, text="ISBN:").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        self.isbnField = tk.Entry(form_frame, width=20)
        self.isbnField.grid(row=0, column=1, padx=5, pady=5)

        tk.Label(form_frame, text="Title:").grid(row=0, column=2, padx=5, pady=5, sticky="e")
        self.titleField = tk.Entry(form_frame, width=25)
        self.titleField.grid(row=0, column=3, padx=5, pady=5)

        tk.Label(form_frame, text="Author:").grid(row=1, column=0, padx=5, pady=5, sticky="e")
        self.authorField = tk.Entry(form_frame, width=20)
        self.authorField.grid(row=1, column=1, padx=5, pady=5)

        tk.Label(form_frame, text="Category:").grid(row=1, column=2, padx=5, pady=5, sticky="e")
        self.categoryField = tk.Entry(form_frame, width=25)
        self.categoryField.grid(row=1, column=3, padx=5, pady=5)

        tk.Label(form_frame, text="Copies:").grid(row=2, column=0, padx=5, pady=5, sticky="e")
        self.copiesField = tk.Entry(form_frame, width=20)
        self.copiesField.grid(row=2, column=1, padx=5, pady=5)

        add_btn = tk.Button(form_frame, text="Add Book", bg="#27ae60", fg="white", font=("Arial", 10, "bold"), width=18, command=self.submitBookData)
        add_btn.grid(row=2, column=2, columnspan=2, pady=5)

        # Search Bar
        search_frame = tk.Frame(self.frame)
        search_frame.pack(fill="x", pady=8)
        tk.Label(search_frame, text="Search Book:").pack(side="left", padx=(0, 5))
        self.searchField = tk.Entry(search_frame, width=30)
        self.searchField.pack(side="left", padx=5)
        tk.Button(search_frame, text="Search", command=self.searchBooks).pack(side="left", padx=3)
        tk.Button(search_frame, text="Show All", command=self.refreshBookList).pack(side="left", padx=3)

        # Book Catalog Table
        columns = ("ID", "ISBN", "Title", "Author", "Category", "Copies")
        self.tree = ttk.Treeview(self.frame, columns=columns, show="headings", height=10)
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=110 if col != "Title" else 180, anchor="center")
        self.tree.pack(fill="both", expand=True)

    def submitBookData(self) -> None:
        """Validates form inputs and calls BookController to save the book."""
        isbn = self.isbnField.get().strip()
        title = self.titleField.get().strip()
        author = self.authorField.get().strip()
        category = self.categoryField.get().strip()
        copies_str = self.copiesField.get().strip()

        if not all([isbn, title, author, category, copies_str]):
            messagebox.showerror("Input Error", "All fields are required.")
            return

        if not copies_str.isdigit() or int(copies_str) <= 0:
            messagebox.showerror("Input Error", "Copies must be a positive number.")
            return

        if self.bookController.addBook(isbn, title, author, category, int(copies_str)):
            messagebox.showinfo("Success", "Book added successfully!")
            for field in (self.isbnField, self.titleField, self.authorField, self.categoryField, self.copiesField):
                field.delete(0, tk.END)
            self.refreshBookList()
        else:
            messagebox.showerror("Database Error", "A book with this ISBN already exists.")

    def searchBooks(self) -> None:
        """Filters the catalog table based on the search keyword."""
        keyword = self.searchField.get().strip()
        records = self.bookController.searchBook(keyword)
        self._populateTable(records)

    def refreshBookList(self) -> None:
        """Reloads all books from the database into the table."""
        records = self.bookController.getAllBooks()
        self._populateTable(records)

    def _populateTable(self, records: list) -> None:
        for row in self.tree.get_children():
            self.tree.delete(row)
        for book in records:
            self.tree.insert("", tk.END, values=book)

    def handleLogout(self) -> None:
        self.frame.destroy()
        self.onLogout()


# ==========================================
# 4. DATABASE INITIALIZATION & MAIN ENTRY
# ==========================================
def initialize_database() -> sqlite3.Connection:
    """Creates SQLite database tables and seeds default user/book records."""
    conn = sqlite3.connect("library.db")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS books (
            book_id INTEGER PRIMARY KEY AUTOINCREMENT,
            isbn TEXT UNIQUE NOT NULL,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            category TEXT NOT NULL,
            available_copies INTEGER NOT NULL
        )
    """)

    # Insert default librarian account and sample book if empty
    cursor.execute("INSERT OR IGNORE INTO users (username, password, role) VALUES (?, ?, ?)", ("admin", "1234", "Librarian"))
    cursor.execute(
        "INSERT OR IGNORE INTO books (isbn, title, author, category, available_copies) VALUES (?, ?, ?, ?, ?)",
        ("978-0133943030", "Software Engineering", "Ian Sommerville", "Computer Science", 5)
    )
    conn.commit()
    return conn


def main():
    db_conn = initialize_database()
    auth_ctrl = AuthController(db_conn)
    book_ctrl = BookController(db_conn)

    root = tk.Tk()

    def start_login():
        LoginUI(root, auth_ctrl, on_login_success=start_dashboard)

    def start_dashboard(user: User):
        BookUI(root, book_ctrl, user, on_logout=lambda: (auth_ctrl.logout(), start_login()))

    start_login()
    root.mainloop()
    db_conn.close()


if __name__ == "__main__":
    main()