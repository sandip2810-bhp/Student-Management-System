#!/usr/bin/env python3
"""
=============================================================
  STUDENT MANAGEMENT SYSTEM
  Built with Python 3 | Tkinter GUI | SQLite Database
  Author  : Sandip Mandal
  Institution : Arka Jain University, Jharkhand
  Internship  : Ardent Computech Pvt. Ltd.
=============================================================
  Features:
    ✔ Add / View / Search / Update / Delete students
    ✔ SQLite persistent database (auto-created on first run)
    ✔ Input validation (email, phone, semester)
    ✔ CSV Export
    ✔ Dashboard with live student count
    ✔ Clean, professional Tkinter UI with themed widgets
    ✔ Double-click a row to load data into the form
    ✔ Confirmation dialogs before destructive actions
=============================================================
  Requirements: Python 3.x  (standard library only – no pip needed)
=============================================================
"""

import sqlite3
import re
import csv
import os
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

# ──────────────────────────────────────────────────────────────
# CONSTANTS
# ──────────────────────────────────────────────────────────────
DB_NAME = "students.db"

EMAIL_REGEX  = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
PHONE_REGEX  = re.compile(r"^\d{10}$")

BRANCHES = [
    "", "Computer Science", "Information Technology",
    "Electronics", "Mechanical", "Civil",
    "Electrical", "Chemical", "Other"
]

COLUMNS = ("student_id", "name", "branch", "semester",
           "email", "phone", "created_at")

COL_HEADERS = {
    "student_id" : "Student ID",
    "name"       : "Full Name",
    "branch"     : "Branch",
    "semester"   : "Semester",
    "email"      : "Email",
    "phone"      : "Phone",
    "created_at" : "Enrolled On",
}

COL_WIDTHS = {
    "student_id" : 110,
    "name"       : 180,
    "branch"     : 130,
    "semester"   : 75,
    "email"      : 210,
    "phone"      : 110,
    "created_at" : 145,
}

# Colour palette
CLR_PRIMARY   = "#1a73e8"   # Google-blue
CLR_DANGER    = "#d93025"   # red
CLR_SUCCESS   = "#1e8e3e"   # green
CLR_BG        = "#f8f9fa"   # light grey background
CLR_CARD      = "#ffffff"   # white card
CLR_BORDER    = "#dadce0"
CLR_TXT       = "#202124"
CLR_SUBTEXT   = "#5f6368"
CLR_HEADER_BG = "#1a73e8"
CLR_HEADER_FG = "#ffffff"
CLR_ROW_ODD   = "#ffffff"
CLR_ROW_EVEN  = "#f1f3f4"
CLR_SELECT    = "#d2e3fc"


# ──────────────────────────────────────────────────────────────
# DATABASE LAYER
# ──────────────────────────────────────────────────────────────
def _get_connection() -> sqlite3.Connection:
    """Return a SQLite connection with the students table guaranteed."""
    conn = sqlite3.connect(DB_NAME)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS students (
            student_id  TEXT PRIMARY KEY,
            name        TEXT NOT NULL,
            branch      TEXT,
            semester    INTEGER,
            email       TEXT,
            phone       TEXT,
            created_at  TEXT NOT NULL
        );
    """)
    conn.commit()
    return conn


class StudentDB:
    """Simple data-access object wrapping SQLite operations."""

    def __init__(self):
        self.conn = _get_connection()

    # ── CREATE ──────────────────────────────────────────────
    def add(self, data: dict):
        with self.conn:
            self.conn.execute("""
                INSERT INTO students
                    (student_id, name, branch, semester, email, phone, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                data["student_id"],
                data["name"],
                data.get("branch"),
                data.get("semester"),
                data.get("email"),
                data.get("phone"),
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            ))

    # ── READ ─────────────────────────────────────────────────
    def get_all(self) -> list:
        cur = self.conn.cursor()
        cur.execute("""
            SELECT student_id, name, branch, semester, email, phone, created_at
            FROM   students
            ORDER  BY created_at DESC;
        """)
        return cur.fetchall()

    def search(self, query: str) -> list:
        q = f"%{query.strip()}%"
        cur = self.conn.cursor()
        cur.execute("""
            SELECT student_id, name, branch, semester, email, phone, created_at
            FROM   students
            WHERE  student_id LIKE ? OR name LIKE ? OR branch LIKE ?
            ORDER  BY created_at DESC;
        """, (q, q, q))
        return cur.fetchall()

    def exists(self, student_id: str) -> bool:
        cur = self.conn.cursor()
        cur.execute("SELECT 1 FROM students WHERE student_id = ?;", (student_id,))
        return cur.fetchone() is not None

    def count(self) -> int:
        cur = self.conn.cursor()
        cur.execute("SELECT COUNT(*) FROM students;")
        return cur.fetchone()[0]

    # ── UPDATE ───────────────────────────────────────────────
    def update(self, student_id: str, data: dict):
        with self.conn:
            self.conn.execute("""
                UPDATE students
                SET    name=?, branch=?, semester=?, email=?, phone=?
                WHERE  student_id=?;
            """, (
                data["name"],
                data.get("branch"),
                data.get("semester"),
                data.get("email"),
                data.get("phone"),
                student_id,
            ))

    # ── DELETE ───────────────────────────────────────────────
    def delete(self, student_id: str):
        with self.conn:
            self.conn.execute(
                "DELETE FROM students WHERE student_id=?;", (student_id,)
            )

    def delete_all(self):
        with self.conn:
            self.conn.execute("DELETE FROM students;")


# ──────────────────────────────────────────────────────────────
# MAIN APPLICATION
# ──────────────────────────────────────────────────────────────
class SMSApp(tk.Tk):

    def __init__(self):
        super().__init__()
        self.db = StudentDB()

        # Window setup
        self.title("Student Management System  |  Arka Jain University")
        self.geometry("1200x700")
        self.minsize(1000, 600)
        self.configure(bg=CLR_BG)

        # State
        self._editing = False   # True when a row is selected for editing
        self._search_active = False

        self._setup_styles()
        self._build_ui()
        self._refresh_table()
        self._refresh_stats()

    # ──────────────────────────────────────────────────────────
    # STYLE
    # ──────────────────────────────────────────────────────────
    def _setup_styles(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure("TFrame",  background=CLR_BG)
        style.configure("Card.TFrame", background=CLR_CARD,
                        relief="flat", borderwidth=1)

        style.configure("TLabel",  background=CLR_BG,
                        foreground=CLR_TXT, font=("Segoe UI", 10))
        style.configure("Title.TLabel", background=CLR_PRIMARY,
                        foreground=CLR_HEADER_FG,
                        font=("Segoe UI", 16, "bold"))
        style.configure("Sub.TLabel", background=CLR_BG,
                        foreground=CLR_SUBTEXT, font=("Segoe UI", 9))
        style.configure("Stat.TLabel", background=CLR_CARD,
                        foreground=CLR_PRIMARY,
                        font=("Segoe UI", 22, "bold"))
        style.configure("StatSub.TLabel", background=CLR_CARD,
                        foreground=CLR_SUBTEXT, font=("Segoe UI", 9))
        style.configure("Card.TLabel", background=CLR_CARD,
                        foreground=CLR_TXT, font=("Segoe UI", 10))
        style.configure("CardBold.TLabel", background=CLR_CARD,
                        foreground=CLR_TXT, font=("Segoe UI", 10, "bold"))
        style.configure("Req.TLabel", background=CLR_CARD,
                        foreground=CLR_DANGER, font=("Segoe UI", 10))

        # Buttons
        style.configure("Primary.TButton",
                        background=CLR_PRIMARY, foreground="white",
                        font=("Segoe UI", 10, "bold"),
                        padding=(12, 6), relief="flat")
        style.map("Primary.TButton",
                  background=[("active", "#1558b0"), ("pressed", "#0d47a1")])

        style.configure("Danger.TButton",
                        background=CLR_DANGER, foreground="white",
                        font=("Segoe UI", 10, "bold"),
                        padding=(12, 6), relief="flat")
        style.map("Danger.TButton",
                  background=[("active", "#a50e0e"), ("pressed", "#7f0000")])

        style.configure("Success.TButton",
                        background=CLR_SUCCESS, foreground="white",
                        font=("Segoe UI", 10, "bold"),
                        padding=(12, 6), relief="flat")
        style.map("Success.TButton",
                  background=[("active", "#155724"), ("pressed", "#0b3d20")])

        style.configure("Neutral.TButton",
                        background="#5f6368", foreground="white",
                        font=("Segoe UI", 10),
                        padding=(10, 6), relief="flat")
        style.map("Neutral.TButton",
                  background=[("active", "#3c4043")])

        # Entry
        style.configure("TEntry",
                        fieldbackground="white",
                        font=("Segoe UI", 10))
        style.configure("TCombobox",
                        fieldbackground="white",
                        font=("Segoe UI", 10))

        # Treeview
        style.configure("Treeview",
                        background=CLR_ROW_ODD,
                        fieldbackground=CLR_ROW_ODD,
                        foreground=CLR_TXT,
                        rowheight=26,
                        font=("Segoe UI", 10))
        style.configure("Treeview.Heading",
                        background=CLR_HEADER_BG,
                        foreground=CLR_HEADER_FG,
                        font=("Segoe UI", 10, "bold"),
                        relief="flat")
        style.map("Treeview",
                  background=[("selected", CLR_SELECT)],
                  foreground=[("selected", CLR_TXT)])
        style.map("Treeview.Heading",
                  background=[("active", "#1558b0")])

    # ──────────────────────────────────────────────────────────
    # UI CONSTRUCTION
    # ──────────────────────────────────────────────────────────
    def _build_ui(self):
        # ── Top Header Bar ──────────────────────────────────
        header = tk.Frame(self, bg=CLR_PRIMARY, pady=12)
        header.pack(fill="x")

        tk.Label(header, text="🎓  Student Management System",
                 bg=CLR_PRIMARY, fg="white",
                 font=("Segoe UI", 17, "bold")).pack(side="left", padx=20)
        tk.Label(header, text="Arka Jain University  •  Ardent Computech Pvt. Ltd.",
                 bg=CLR_PRIMARY, fg="#d2e3fc",
                 font=("Segoe UI", 10)).pack(side="left", padx=6)

        # ── Main body ───────────────────────────────────────
        body = ttk.Frame(self, padding=(14, 10, 14, 10))
        body.pack(fill="both", expand=True)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(1, weight=1)

        # ── Stats row ───────────────────────────────────────
        self._build_stats(body)

        # ── Left panel : form ────────────────────────────────
        self._build_form(body)

        # ── Right panel : table ──────────────────────────────
        self._build_table(body)

        # ── Status bar ──────────────────────────────────────
        self._build_statusbar()

    # ── Stats Cards ─────────────────────────────────────────
    def _build_stats(self, parent):
        stats_frame = ttk.Frame(parent)
        stats_frame.grid(row=0, column=0, columnspan=2,
                         sticky="ew", pady=(0, 10))

        def stat_card(parent, title, var):
            card = tk.Frame(parent, bg=CLR_CARD,
                            highlightbackground=CLR_BORDER,
                            highlightthickness=1, padx=20, pady=10)
            card.pack(side="left", padx=(0, 10))
            tk.Label(card, textvariable=var, bg=CLR_CARD,
                     fg=CLR_PRIMARY, font=("Segoe UI", 24, "bold")).pack()
            tk.Label(card, text=title, bg=CLR_CARD,
                     fg=CLR_SUBTEXT, font=("Segoe UI", 9)).pack()

        self._stat_total   = tk.StringVar(value="0")
        self._stat_status  = tk.StringVar(value="Ready")

        stat_card(stats_frame, "Total Students",   self._stat_total)

        lbl = tk.Label(stats_frame, textvariable=self._stat_status,
                       bg=CLR_BG, fg=CLR_SUBTEXT,
                       font=("Segoe UI", 10, "italic"))
        lbl.pack(side="right", padx=4)

    # ── Form Panel ──────────────────────────────────────────
    def _build_form(self, parent):
        form_outer = tk.Frame(parent, bg=CLR_CARD,
                              highlightbackground=CLR_BORDER,
                              highlightthickness=1)
        form_outer.grid(row=1, column=0, sticky="ns", padx=(0, 12))

        # Form header
        tk.Label(form_outer, text="  Student Details",
                 bg=CLR_PRIMARY, fg="white",
                 font=("Segoe UI", 11, "bold"),
                 anchor="w").pack(fill="x", ipady=6)

        form = tk.Frame(form_outer, bg=CLR_CARD, padx=16, pady=12)
        form.pack(fill="both", expand=True)

        # StringVars
        self.v_id     = tk.StringVar()
        self.v_name   = tk.StringVar()
        self.v_branch = tk.StringVar()
        self.v_sem    = tk.StringVar()
        self.v_email  = tk.StringVar()
        self.v_phone  = tk.StringVar()

        def field(row, label, var, widget_type="entry",
                  required=False, values=None):
            lbl_text = label + (" *" if required else "")
            tk.Label(form, text=lbl_text, bg=CLR_CARD,
                     fg=CLR_TXT if not required else CLR_TXT,
                     font=("Segoe UI", 10)).grid(
                         row=row, column=0, sticky="w", pady=5)
            if required:
                tk.Label(form, text=" *", bg=CLR_CARD,
                         fg=CLR_DANGER,
                         font=("Segoe UI", 10, "bold")).grid(
                             row=row, column=0, sticky="e", pady=5)

            if widget_type == "combo":
                w = ttk.Combobox(form, textvariable=var,
                                 values=values or [], width=26,
                                 state="readonly")
            else:
                w = ttk.Entry(form, textvariable=var, width=28)
            w.grid(row=row, column=1, pady=5, padx=(8, 0))
            return w

        self.entry_id   = field(0,  "Student ID",       self.v_id,     required=True)
        self.entry_name = field(1,  "Full Name",         self.v_name,   required=True)
        self.entry_branch = field(2,"Branch",            self.v_branch,
                                  widget_type="combo", values=BRANCHES)
        field(3, "Semester  (1-12)", self.v_sem)
        field(4, "Email",            self.v_email)
        field(5, "Phone (10 digits)",self.v_phone)

        tk.Label(form, text="* Required fields", bg=CLR_CARD,
                 fg=CLR_SUBTEXT, font=("Segoe UI", 8)).grid(
                     row=6, column=0, columnspan=2, sticky="w", pady=(4, 0))

        # Action buttons
        btn_frame = tk.Frame(form, bg=CLR_CARD)
        btn_frame.grid(row=7, column=0, columnspan=2, pady=(14, 0))

        ttk.Button(btn_frame, text="➕  Add",
                   style="Primary.TButton",
                   command=self._add_student).grid(
                       row=0, column=0, padx=3, pady=3)
        ttk.Button(btn_frame, text="✏️  Update",
                   style="Success.TButton",
                   command=self._update_student).grid(
                       row=0, column=1, padx=3, pady=3)
        ttk.Button(btn_frame, text="🗑️  Delete",
                   style="Danger.TButton",
                   command=self._delete_student).grid(
                       row=0, column=2, padx=3, pady=3)
        ttk.Button(btn_frame, text="🧹  Clear",
                   style="Neutral.TButton",
                   command=self._clear_form).grid(
                       row=1, column=0, padx=3, pady=3, columnspan=3, sticky="ew")

        # Search section
        sep = tk.Frame(form_outer, bg=CLR_BORDER, height=1)
        sep.pack(fill="x", padx=0)

        search_frm = tk.Frame(form_outer, bg=CLR_CARD, padx=16, pady=10)
        search_frm.pack(fill="x")

        tk.Label(search_frm, text="🔍  Search",
                 bg=CLR_CARD, fg=CLR_TXT,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w")

        self.v_search = tk.StringVar()
        search_entry = ttk.Entry(search_frm, textvariable=self.v_search, width=22)
        search_entry.pack(side="left", pady=(6, 0))
        search_entry.bind("<Return>", lambda e: self._search())

        ttk.Button(search_frm, text="Go",
                   style="Primary.TButton",
                   command=self._search).pack(
                       side="left", padx=(6, 0), pady=(6, 0))
        ttk.Button(search_frm, text="Reset",
                   style="Neutral.TButton",
                   command=self._reset_search).pack(
                       side="left", padx=(4, 0), pady=(6, 0))

        tk.Label(search_frm, text="Search by ID, Name, or Branch",
                 bg=CLR_CARD, fg=CLR_SUBTEXT,
                 font=("Segoe UI", 8)).pack(anchor="w", pady=(2, 0))

    # ── Table Panel ─────────────────────────────────────────
    def _build_table(self, parent):
        right = tk.Frame(parent, bg=CLR_BG)
        right.grid(row=1, column=1, sticky="nsew")
        right.rowconfigure(1, weight=1)
        right.columnconfigure(0, weight=1)

        # Toolbar
        toolbar = tk.Frame(right, bg=CLR_BG)
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 6))

        tk.Label(toolbar, text="All Students",
                 bg=CLR_BG, fg=CLR_TXT,
                 font=("Segoe UI", 12, "bold")).pack(side="left")

        ttk.Button(toolbar, text="📤  Export CSV",
                   style="Neutral.TButton",
                   command=self._export_csv).pack(side="right", padx=3)
        ttk.Button(toolbar, text="🔄  Refresh",
                   style="Neutral.TButton",
                   command=self._refresh_table).pack(side="right", padx=3)

        # Treeview
        tree_frame = tk.Frame(right, bg=CLR_CARD,
                              highlightbackground=CLR_BORDER,
                              highlightthickness=1)
        tree_frame.grid(row=1, column=0, sticky="nsew")
        tree_frame.rowconfigure(0, weight=1)
        tree_frame.columnconfigure(0, weight=1)

        self.tree = ttk.Treeview(
            tree_frame,
            columns=COLUMNS,
            show="headings",
            selectmode="browse",
        )

        for col in COLUMNS:
            self.tree.heading(col, text=COL_HEADERS[col],
                              command=lambda c=col: self._sort_by(c))
            self.tree.column(col, width=COL_WIDTHS[col],
                             anchor="center" if col in ("semester",) else "w",
                             minwidth=60)

        vsb = ttk.Scrollbar(tree_frame, orient="vertical",
                            command=self.tree.yview)
        hsb = ttk.Scrollbar(tree_frame, orient="horizontal",
                            command=self.tree.xview)
        self.tree.configure(yscroll=vsb.set, xscroll=hsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        self.tree.tag_configure("odd",  background=CLR_ROW_ODD)
        self.tree.tag_configure("even", background=CLR_ROW_EVEN)

        self.tree.bind("<<TreeviewSelect>>", self._on_select)
        self.tree.bind("<Double-1>",         self._on_select)
        self.tree.bind("<Delete>",           lambda e: self._delete_student())

        # Row count label
        self.v_rowcount = tk.StringVar(value="0 records")
        tk.Label(right, textvariable=self.v_rowcount,
                 bg=CLR_BG, fg=CLR_SUBTEXT,
                 font=("Segoe UI", 9)).grid(row=2, column=0,
                                             sticky="e", pady=(4, 0))

    # ── Status Bar ──────────────────────────────────────────
    def _build_statusbar(self):
        bar = tk.Frame(self, bg=CLR_BORDER, height=1)
        bar.pack(fill="x")
        status = tk.Frame(self, bg="#e8eaed", pady=4)
        status.pack(fill="x")
        self.v_status = tk.StringVar(
            value="💡 Tip: Double-click a row to load it into the form for editing.")
        tk.Label(status, textvariable=self.v_status,
                 bg="#e8eaed", fg=CLR_SUBTEXT,
                 font=("Segoe UI", 9)).pack(side="left", padx=10)
        tk.Label(status,
                 text=f"DB: {os.path.abspath(DB_NAME)}",
                 bg="#e8eaed", fg=CLR_SUBTEXT,
                 font=("Segoe UI", 8)).pack(side="right", padx=10)

    # ──────────────────────────────────────────────────────────
    # HELPERS
    # ──────────────────────────────────────────────────────────
    def _set_status(self, msg: str):
        self.v_status.set(f"  {msg}")

    def _refresh_table(self, rows=None):
        for item in self.tree.get_children():
            self.tree.delete(item)
        data = rows if rows is not None else self.db.get_all()
        for i, row in enumerate(data):
            tag = "even" if i % 2 == 0 else "odd"
            self.tree.insert("", "end", values=row, tags=(tag,))
        self.v_rowcount.set(f"{len(data)} record{'s' if len(data)!=1 else ''}")

    def _refresh_stats(self):
        self._stat_total.set(str(self.db.count()))

    def _clear_form(self):
        self.v_id.set("")
        self.v_name.set("")
        self.v_branch.set("")
        self.v_sem.set("")
        self.v_email.set("")
        self.v_phone.set("")
        self.entry_id.configure(state="normal")
        self._editing = False
        self.tree.selection_remove(*self.tree.selection())
        self._set_status("Form cleared – ready to add a new student.")

    def _on_select(self, _event=None):
        sel = self.tree.selection()
        if not sel:
            return
        vals = self.tree.item(sel[0], "values")
        self.v_id.set(vals[0])
        self.v_name.set(vals[1])
        self.v_branch.set(vals[2] if vals[2] != "None" else "")
        self.v_sem.set("" if vals[3] in (None, "", "None") else vals[3])
        self.v_email.set(vals[4] if vals[4] != "None" else "")
        self.v_phone.set(vals[5] if vals[5] != "None" else "")
        self.entry_id.configure(state="disabled")
        self._editing = True
        self._set_status(f"Loaded student '{vals[0]}' – make changes and click Update.")

    # ── Sort ─────────────────────────────────────────────────
    _sort_reverse = {}

    def _sort_by(self, col):
        rev = self._sort_reverse.get(col, False)
        data = [(self.tree.set(k, col), k) for k in self.tree.get_children("")]
        data.sort(reverse=rev,
                  key=lambda t: (t[0].lower() if isinstance(t[0], str) else t[0]))
        for i, (_, k) in enumerate(data):
            self.tree.move(k, "", i)
            tag = "even" if i % 2 == 0 else "odd"
            self.tree.item(k, tags=(tag,))
        self._sort_reverse[col] = not rev

    # ── Validation ──────────────────────────────────────────
    def _validate(self, is_update=False) -> dict | None:
        sid    = self.v_id.get().strip()
        name   = self.v_name.get().strip()
        branch = self.v_branch.get().strip() or None
        sem_r  = self.v_sem.get().strip()
        email  = self.v_email.get().strip() or None
        phone  = self.v_phone.get().strip() or None

        if not sid or not name:
            messagebox.showerror("Validation Error",
                                 "Student ID and Full Name are required.")
            return None

        if not is_update and self.db.exists(sid):
            messagebox.showerror("Validation Error",
                                 f"Student ID '{sid}' already exists.\n"
                                 "Use a different ID or select the existing record to update.")
            return None

        semester = None
        if sem_r:
            if not sem_r.isdigit():
                messagebox.showerror("Validation Error",
                                     "Semester must be a whole number (1-12).")
                return None
            semester = int(sem_r)
            if not 1 <= semester <= 12:
                messagebox.showerror("Validation Error",
                                     "Semester must be between 1 and 12.")
                return None

        if email and not EMAIL_REGEX.match(email):
            messagebox.showerror("Validation Error",
                                 f"'{email}' is not a valid email address.")
            return None

        if phone and not PHONE_REGEX.match(phone):
            messagebox.showerror("Validation Error",
                                 "Phone number must be exactly 10 digits.")
            return None

        return {
            "student_id": sid, "name": name, "branch": branch,
            "semester": semester, "email": email, "phone": phone,
        }

    # ──────────────────────────────────────────────────────────
    # CRUD ACTIONS
    # ──────────────────────────────────────────────────────────
    def _add_student(self):
        data = self._validate(is_update=False)
        if not data:
            return
        try:
            self.db.add(data)
            self._refresh_table()
            self._refresh_stats()
            self._clear_form()
            self._set_status(
                f"✅ Student '{data['student_id']}' added successfully.")
        except sqlite3.IntegrityError as e:
            messagebox.showerror("Database Error", str(e))
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _update_student(self):
        if not self._editing:
            messagebox.showwarning("No Selection",
                                   "Please select a student from the table to update.")
            return
        sid  = self.v_id.get().strip()
        data = self._validate(is_update=True)
        if not data:
            return
        if not messagebox.askyesno("Confirm Update",
                                   f"Update details for student '{sid}'?"):
            return
        try:
            self.db.update(sid, data)
            self._refresh_table()
            self._clear_form()
            self._set_status(f"✅ Student '{sid}' updated successfully.")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _delete_student(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("No Selection",
                                   "Please select a student from the table to delete.")
            return
        sid = self.tree.item(sel[0], "values")[0]
        if not messagebox.askyesno("Confirm Delete",
                                   f"Permanently delete student '{sid}'?\n"
                                   "This action cannot be undone."):
            return
        try:
            self.db.delete(sid)
            self._refresh_table()
            self._refresh_stats()
            self._clear_form()
            self._set_status(f"🗑️ Student '{sid}' deleted.")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    # ── Search ──────────────────────────────────────────────
    def _search(self):
        q = self.v_search.get().strip()
        if not q:
            messagebox.showinfo("Search", "Please enter a keyword to search.")
            return
        rows = self.db.search(q)
        self._refresh_table(rows=rows)
        self._search_active = True
        count = len(rows)
        self._set_status(
            f"🔍 Found {count} record{'s' if count!=1 else ''} "
            f"matching '{q}'. Click Reset to show all.")

    def _reset_search(self):
        self.v_search.set("")
        self._search_active = False
        self._refresh_table()
        self._set_status("Search reset – showing all students.")

    # ── CSV Export ──────────────────────────────────────────
    def _export_csv(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            initialfile=(
                f"students_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            ),
        )
        if not path:
            return
        rows = self.db.get_all()
        try:
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([COL_HEADERS[c] for c in COLUMNS])
                for r in rows:
                    writer.writerow(r)
            messagebox.showinfo("Export Successful",
                                f"Exported {len(rows)} records to:\n{path}")
            self._set_status(f"📤 Exported {len(rows)} records to CSV.")
        except Exception as e:
            messagebox.showerror("Export Error", str(e))


# ──────────────────────────────────────────────────────────────
# ENTRY POINT
# ──────────────────────────────────────────────────────────────
def main():
    app = SMSApp()
    app.mainloop()


if __name__ == "__main__":
    main()