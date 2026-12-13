"""FiveTabApplication: main window with five tabs."""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from theme import COLORS
from commander import Commander
from sample_data import (files_row, projects_row, reports_row,
                         settings_rows)


class FiveTabApplication:

    def __init__(self, root):
        self.root = root
        self.root.title("Five Tab Application")
        self.root.geometry("1200x780")
        self.root.minsize(900, 600)

        # Theme colors
        self.bg_color = COLORS["background"]
        self.panel_color = COLORS["panel"]
        self.tab_color = COLORS["tab"]
        self.active_color = COLORS["active"]
        self.text_color = COLORS["text"]

        self.root.configure(bg=self.bg_color)

        self.configure_styles()
        self.create_menu()
        self.create_statusbar()   # before the notebook so it is never clipped
        self.create_tabs()

    # ---------------- STYLES ----------------

    def configure_styles(self):

        style = ttk.Style(self.root)
        style.theme_use("clam")

        bg = self.bg_color
        panel = self.panel_color
        tab = self.tab_color
        active = self.active_color
        text = self.text_color

        # Notebook with tabs at the bottom
        style.configure(
            "Bottom.TNotebook",
            background=bg,
            borderwidth=0,
            tabposition="sw",
            lightcolor=bg,
            darkcolor=bg,
            bordercolor=bg,
        )
        style.configure(
            "Bottom.TNotebook.Tab",
            background=tab,
            foreground=text,
            padding=(15, 5),
            font=("Segoe UI", 8),
            borderwidth=0,
            lightcolor=tab,
            darkcolor=tab,
            bordercolor=bg,
        )
        style.map(
            "Bottom.TNotebook.Tab",
            background=[("selected", active)],
            foreground=[("selected", "white")],
        )

        # Frames / labels
        style.configure("TFrame", background=bg)
        style.configure("Panel.TFrame", background=panel)
        style.configure("TLabel", background=bg, foreground=text,
                        font=("Segoe UI", 10))
        style.configure("Panel.TLabel", background=panel, foreground=text,
                        font=("Segoe UI", 10))
        style.configure(
            "PanelTitle.TLabel",
            background=tab,
            foreground=COLORS["title"],
            font=("Segoe UI", 11, "bold"),
            padding=9,
        )

        # Inputs
        style.configure(
            "TEntry",
            fieldbackground=tab,
            foreground=text,
            insertcolor="white",
            bordercolor=tab,
            lightcolor=tab,
            darkcolor=tab,
            padding=6,
        )
        style.configure(
            "TCombobox",
            fieldbackground=tab,
            background=tab,
            foreground=text,
            arrowcolor="white",
            bordercolor=tab,
            lightcolor=tab,
            darkcolor=tab,
            padding=5,
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", tab)],
            foreground=[("readonly", text)],
        )
        self.root.option_add("*TCombobox*Listbox.background", tab)
        self.root.option_add("*TCombobox*Listbox.foreground", text)
        self.root.option_add("*TCombobox*Listbox.selectBackground", active)
        self.root.option_add("*TCombobox*Listbox.selectForeground", "white")

        # Buttons
        style.configure(
            "TButton",
            background=tab,
            foreground=text,
            borderwidth=0,
            focusthickness=0,
            padding=(10, 4),
            font=("Segoe UI", 9),
        )
        style.map(
            "TButton",
            background=[("pressed", "#005a99"), ("active", active)],
            foreground=[("active", "white")],
        )

        # Tables
        style.configure(
            "Treeview",
            background=panel,
            foreground=text,
            fieldbackground=panel,
            rowheight=26,
            font=("Segoe UI", 10),
            borderwidth=0,
        )
        style.map(
            "Treeview",
            background=[("selected", active)],
            foreground=[("selected", "white")],
        )
        style.configure(
            "Treeview.Heading",
            background=tab,
            foreground=text,
            font=("Segoe UI", 9, "bold"),
            padding=8,
            relief="flat",
            borderwidth=0,
        )
        style.map("Treeview.Heading", background=[("active", active)])

        style.configure(
            "TScrollbar",
            background=tab,
            troughcolor=bg,
            arrowcolor="white",
            bordercolor=bg,
            lightcolor=tab,
            darkcolor=tab,
        )
        style.map("TScrollbar", background=[("active", active)])

    # ---------------- MENU BAR ----------------

    def create_menu(self):

        menubar = tk.Menu(
            self.root,
            bg=self.panel_color,
            fg=self.text_color,
            activebackground=self.active_color,
            activeforeground="white",
        )

        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="New", command=self.new_file)
        file_menu.add_command(label="Open", command=self.open_file)
        file_menu.add_command(label="Save", command=self.save_file)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        menubar.add_cascade(label="File", menu=file_menu)

        # Edit menu
        edit_menu = tk.Menu(menubar, tearoff=0)
        edit_menu.add_command(label="Cut")
        edit_menu.add_command(label="Copy")
        edit_menu.add_command(label="Paste")
        edit_menu.add_separator()
        edit_menu.add_command(label="Select All")
        menubar.add_cascade(label="Edit", menu=edit_menu)

        # View menu
        view_menu = tk.Menu(menubar, tearoff=0)
        view_menu.add_command(label="Refresh")
        view_menu.add_command(label="Full Screen",
                              command=self.toggle_fullscreen)
        menubar.add_cascade(label="View", menu=view_menu)

        # Tools menu
        tools_menu = tk.Menu(menubar, tearoff=0)
        tools_menu.add_command(label="Settings")
        tools_menu.add_command(label="Options")
        menubar.add_cascade(label="Tools", menu=tools_menu)

        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(
            label="About",
            command=lambda: messagebox.showinfo(
                "About",
                "Five Tab Application\nCreated with Python Tkinter"
            ),
        )
        menubar.add_cascade(label="Help", menu=help_menu)

        self.root.config(menu=menubar)

    # ---------------- TAB CONTROL ----------------

    def create_tabs(self):

        self.notebook = ttk.Notebook(self.root, style="Bottom.TNotebook")
        self.notebook.pack(fill="both", expand=True, padx=8, pady=5)

        tab_names = ["Dashboard", "Files", "Projects", "Reports", "Settings"]

        for name in tab_names:
            frame = tk.Frame(self.notebook, bg=self.bg_color)
            self.notebook.add(frame, text=name)
            self.create_tab_content(frame, name)

    # ---------------- TAB CONTENT ----------------

    def create_tab_content(self, frame, name):

        tk.Label(
            frame,
            text=name,
            font=("Segoe UI", 20, "bold"),
            bg=self.bg_color,
            fg=COLORS["title"],
        ).pack(anchor="nw", padx=25, pady=(15, 8))

        tk.Frame(frame, bg=COLORS["separator"], height=2).pack(
            fill="x", padx=25
        )

        # The Dashboard hosts the commander, so it skips the welcome line
        if name != "Dashboard":
            tk.Label(
                frame,
                text=f"Welcome to the {name} tab",
                font=("Segoe UI", 11),
                bg=self.bg_color,
                fg=self.text_color,
            ).pack(anchor="nw", padx=25, pady=(10, 5))

        if name == "Dashboard":
            self.create_dashboard(frame)
        elif name == "Files":
            self.create_files(frame)
        elif name == "Projects":
            self.create_projects(frame)
        elif name == "Reports":
            self.create_reports(frame)
        elif name == "Settings":
            self.create_settings(frame)

    # ---------------- RANDOM TABLE HELPER ----------------

    def add_random_table(self, parent, columns, make_rows):
        """columns: list of (heading, width, anchor).
        make_rows: callable returning a list of row tuples."""

        box = tk.Frame(parent, bg=self.bg_color)
        box.pack(fill="both", expand=True, padx=25, pady=(10, 15))

        bar = tk.Frame(box, bg=self.bg_color)
        bar.pack(fill="x", pady=(0, 6))

        tk.Label(
            bar,
            text="Sample Data",
            bg=self.bg_color,
            fg="white",
            font=("Segoe UI", 12, "bold"),
        ).pack(side="left")

        holder = tk.Frame(box, bg=self.panel_color)
        holder.pack(fill="both", expand=True)

        tree = ttk.Treeview(
            holder,
            columns=[c[0] for c in columns],
            show="headings",
            selectmode="browse",
        )

        for heading, width, anchor in columns:
            tree.heading(heading, text=heading, anchor=anchor)
            tree.column(heading, width=width, minwidth=60, anchor=anchor)

        tree.tag_configure("even", background=self.panel_color)
        tree.tag_configure("odd", background=COLORS["stripe"])

        scrollbar = ttk.Scrollbar(holder, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)

        tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        def fill():
            tree.delete(*tree.get_children())
            for i, row in enumerate(make_rows()):
                tree.insert("", "end", values=row,
                            tags=("odd" if i % 2 else "even",))

        ttk.Button(bar, text="Regenerate", command=fill).pack(side="right")

        fill()

    # ---------------- DASHBOARD (Commander from T1.py) ----------------

    def create_dashboard(self, frame):

        self.commander = Commander(frame, self.status)
        self.commander.pack(fill="both", expand=True, padx=25, pady=(10, 10))

    # ---------------- FILES ----------------

    def create_files(self, frame):

        tk.Button(
            frame,
            text="Browse Files",
            command=self.open_file,
            bg=self.active_color,
            fg="white",
            relief="flat",
            padx=20,
            pady=8,
        ).pack(anchor="w", padx=25, pady=(10, 0))

        self.add_random_table(
            frame,
            [("Name", 260, "w"), ("Size", 100, "e"),
             ("Type", 140, "w"), ("Modified", 160, "w")],
            lambda: [files_row(i) for i in range(30)],
        )

    # ---------------- PROJECTS ----------------

    def create_projects(self, frame):

        projects = tk.Listbox(
            frame,
            bg=self.panel_color,
            fg="white",
            font=("Segoe UI", 11),
            selectbackground=self.active_color,
            borderwidth=0,
            highlightthickness=0,
            height=4,
        )

        for project in ["Project Alpha", "Project Beta",
                        "Project Gamma", "Project Delta"]:
            projects.insert("end", project)

        projects.pack(fill="x", padx=25, pady=(10, 0))

        self.add_random_table(
            frame,
            [("ID", 90, "w"), ("Project", 180, "w"), ("Owner", 130, "w"),
             ("Status", 120, "w"), ("Progress", 90, "e"), ("Deadline", 120, "w")],
            lambda: [projects_row(i) for i in range(25)],
        )

    # ---------------- REPORTS ----------------

    def create_reports(self, frame):

        report = tk.Text(
            frame,
            bg=self.panel_color,
            fg="white",
            insertbackground="white",
            font=("Consolas", 10),
            borderwidth=0,
            highlightthickness=0,
            height=5,
        )

        report.pack(fill="x", padx=25, pady=(10, 0))

        report.insert(
            "1.0",
            "Application Report\n\n"
            "System running normally.\n"
            "All modules operational.",
        )

        self.add_random_table(
            frame,
            [("ID", 90, "w"), ("Report", 200, "w"), ("Category", 130, "w"),
             ("Generated", 120, "w"), ("Rows", 90, "e"), ("Status", 110, "w")],
            lambda: [reports_row(i) for i in range(25)],
        )

    # ---------------- SETTINGS ----------------

    def create_settings(self, frame):

        tk.Label(
            frame,
            text="Application Settings",
            bg=self.bg_color,
            fg="white",
            font=("Segoe UI", 12),
        ).pack(anchor="w", padx=25, pady=(10, 5))

        for label in ("Enable notifications", "Enable automatic updates"):
            tk.Checkbutton(
                frame,
                text=label,
                bg=self.bg_color,
                fg="white",
                selectcolor=self.panel_color,
                activebackground=self.bg_color,
                activeforeground="white",
            ).pack(anchor="w", padx=25)

        self.add_random_table(
            frame,
            [("Setting", 180, "w"), ("Value", 140, "w"),
             ("Category", 130, "w"), ("Last Changed", 160, "w")],
            settings_rows,
        )

    # ---------------- FILE OPERATIONS (menu) ----------------

    def new_file(self):
        messagebox.showinfo("New", "New file selected")

    def open_file(self):
        filename = filedialog.askopenfilename()

        if filename:
            messagebox.showinfo("Open File", f"Selected:\n{filename}")

    def save_file(self):
        filename = filedialog.asksaveasfilename()

        if filename:
            messagebox.showinfo("Save File", f"Saved:\n{filename}")

    # ---------------- FULL SCREEN ----------------

    def toggle_fullscreen(self):
        current = self.root.attributes("-fullscreen")
        self.root.attributes("-fullscreen", not current)

    # ---------------- STATUS BAR ----------------

    def create_statusbar(self):

        self.status = tk.Label(
            self.root,
            text="Ready",
            bg=COLORS["status"],
            fg=COLORS["secondary"],
            font=("Segoe UI", 8),
            anchor="w",
            padx=10,
            pady=5,
        )

        self.status.pack(side="bottom", fill="x")
