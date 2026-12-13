"""FilePanel: one directory pane (path bar, filter, search, file list)."""

import os
import sys
import subprocess
import tkinter as tk
from datetime import datetime
from tkinter import ttk, messagebox, filedialog


class FilePanel(ttk.Frame):

    def __init__(self, parent, title, on_activate, on_context_menu,thepath):

        super().__init__(parent, style="Panel.TFrame")

        self.title = title
        self.on_activate = on_activate
        self.on_context_menu = on_context_menu

        #self.current_path = os.path.abspath(os.path.expanduser("~"))
        self.current_path = os.path.abspath(thepath)
        self.filter_mode = tk.StringVar(value="All")
        self.search_text = tk.StringVar()

        # Maps Treeview item IDs to actual filesystem paths
        self.item_paths = {}

        # ---- Panel header ----
        ttk.Label(
            self, text="  " + title, style="PanelTitle.TLabel"
        ).pack(fill="x", pady=(0, 5))

        # ---- Directory path ----
        path_frame = ttk.Frame(self, style="Panel.TFrame")
        path_frame.pack(fill="x", padx=6, pady=5)

        self.path_entry = ttk.Entry(path_frame)
        self.path_entry.pack(side="left", fill="x", expand=True)
        self.path_entry.bind("<Return>", self.go_to_path)

        ttk.Button(
            path_frame, text="Go", command=self.go_to_path
        ).pack(side="right", padx=(4, 0))

        ttk.Button(
            path_frame, text="Browse...", command=self.browse_folder
        ).pack(side="right", padx=4)

        # ---- File type filter ----
        filter_frame = ttk.Frame(self, style="Panel.TFrame")
        filter_frame.pack(fill="x", padx=6, pady=4)

        ttk.Label(
            filter_frame, text="Filter:", style="Panel.TLabel"
        ).pack(side="left")

        self.filter_combo = ttk.Combobox(
            filter_frame,
            textvariable=self.filter_mode,
            values=["All", "Files Only", "Directories Only"],
            state="readonly",
            width=18,
        )
        self.filter_combo.pack(side="left", padx=6)
        self.filter_combo.bind(
            "<<ComboboxSelected>>", lambda event: self.refresh()
        )

        # ---- Text search ----
        search_frame = ttk.Frame(self, style="Panel.TFrame",width=30)
        search_frame.pack(fill="x", padx=6, pady=5)

        ttk.Label(
            search_frame, text="Search:", style="Panel.TLabel"
        ).pack(side="left")

        self.search_entry = ttk.Entry(
            search_frame, textvariable=self.search_text
        )
        self.search_entry.pack(side="left", fill="x", expand=True, padx=6)
        self.search_entry.bind("<KeyRelease>", lambda event: self.refresh())

        ttk.Button(
            search_frame, text="Clear", command=self.clear_search
        ).pack(side="right")

        # ---- File list ----
        list_frame = ttk.Frame(self, style="Panel.TFrame")
        list_frame.pack(fill="both", expand=True, padx=6, pady=5)

        columns = ("size", "type", "modified")

        self.tree = ttk.Treeview(
            list_frame,
            columns=columns,
            show="tree headings",
            selectmode="extended",
        )

        self.tree.heading("#0", text="Name", anchor="w")
        self.tree.heading("size", text="Size", anchor="e")
        self.tree.heading("type", text="Type", anchor="w")
        self.tree.heading("modified", text="Modified", anchor="w")

        self.tree.column("#0", width=260, minwidth=130, stretch=True)
        self.tree.column("size", width=90, minwidth=70, anchor="e")
        self.tree.column("type", width=100, minwidth=70)
        self.tree.column("modified", width=135, minwidth=110)

        scrollbar = ttk.Scrollbar(
            list_frame, orient="vertical", command=self.tree.yview
        )
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # ---- Panel events ----
        for widget in (
            self, path_frame, filter_frame, search_frame, list_frame,
            self.tree, self.path_entry, self.search_entry, self.filter_combo,
        ):
            widget.bind(
                "<Button-1>",
                lambda event: self.on_activate(self),
                add="+",
            )

        self.tree.bind("<Double-1>", self.open_item)
        self.tree.bind(
            "<Button-3>", lambda event: self.on_context_menu(event, self)
        )

        # Keyboard clipboard shortcuts
        self.tree.bind("<Control-c>", lambda event: self.keyboard_copy())
        self.tree.bind("<Control-x>", lambda event: self.keyboard_cut())
        self.tree.bind("<Control-v>", lambda event: self.keyboard_paste())

        self.refresh()

    # ---------------- search ----------------

    def clear_search(self):
        self.search_text.set("")
        self.refresh()
        self.search_entry.focus_set()

    # ---------------- format size ----------------

    def format_size(self, size):
        if size < 1024:
            return f"{size} B"
        elif size < 1024 ** 2:
            return f"{size / 1024:.1f} KB"
        elif size < 1024 ** 3:
            return f"{size / 1024**2:.1f} MB"
        return f"{size / 1024**3:.1f} GB"

    # ---------------- refresh ----------------

    def refresh(self):

        self.tree.delete(*self.tree.get_children())
        self.item_paths.clear()

        self.path_entry.delete(0, tk.END)
        self.path_entry.insert(0, self.current_path)

        try:
            entries = os.listdir(self.current_path)

            search = self.search_text.get().strip().casefold()
            mode = self.filter_mode.get()

            # Parent directory
            parent = os.path.dirname(self.current_path)

            if parent != self.current_path and mode != "Files Only":
                self.tree.insert(
                    "", "end",
                    iid="__PARENT__",
                    text="??  ..",
                    values=("", "Directory", ""),
                )

            # Directories first, then files
            entries.sort(
                key=lambda name: (
                    not os.path.isdir(os.path.join(self.current_path, name)),
                    name.casefold(),
                )
            )

            index = 0

            for name in entries:

                if search and search not in name.casefold():
                    continue

                full_path = os.path.join(self.current_path, name)

                try:
                    is_dir = os.path.isdir(full_path)

                    if mode == "Files Only" and is_dir:
                        continue
                    if mode == "Directories Only" and not is_dir:
                        continue

                    if is_dir:
                        icon = "??"
                        size = ""
                        file_type = "Directory"
                    else:
                        icon = "??"
                        size = self.format_size(os.path.getsize(full_path))
                        file_type = os.path.splitext(name)[1] or "File"

                    modified = datetime.fromtimestamp(
                        os.path.getmtime(full_path)
                    ).strftime("%Y-%m-%d %H:%M")

                    item_id = f"item_{index}"
                    index += 1

                    self.tree.insert(
                        "", "end",
                        iid=item_id,
                        text=f"{icon}  {name}",
                        values=(size, file_type, modified),
                    )

                    self.item_paths[item_id] = full_path

                except (PermissionError, OSError):
                    continue

        except (PermissionError, OSError) as error:
            messagebox.showerror("Directory Error", str(error))

    # ---------------- navigate ----------------

    def go_to_path(self, event=None):

        path = os.path.expanduser(self.path_entry.get().strip())

        if os.path.isdir(path):
            self.current_path = os.path.abspath(path)
            self.refresh()
        else:
            messagebox.showerror(
                "Invalid Directory", f"Directory does not exist:\n{path}"
            )

    def browse_folder(self):

        self.on_activate(self)

        initial = self.current_path if os.path.isdir(self.current_path) else os.path.expanduser("~")

        chosen = filedialog.askdirectory(
            parent=self.winfo_toplevel(),
            initialdir=initial,
            title=f"Select folder - {self.title}",
            mustexist=True,
        )

        # Empty string / empty tuple means the dialog was cancelled
        if chosen:
            self.current_path = os.path.abspath(chosen)
            self.refresh()

    # ---------------- open ----------------

    def open_item(self, event=None):

        selection = self.tree.selection()

        if not selection:
            return

        item = selection[0]

        if item == "__PARENT__":
            parent = os.path.dirname(self.current_path)
            if parent != self.current_path:
                self.current_path = parent
                self.refresh()
            return

        full_path = self.item_paths.get(item)

        if not full_path:
            return

        if os.path.isdir(full_path):
            self.current_path = full_path
            self.refresh()

        elif os.path.isfile(full_path):
            try:
                if sys.platform == "win32":
                    os.startfile(full_path)
                elif sys.platform == "darwin":
                    subprocess.Popen(["open", full_path])
                else:
                    subprocess.Popen(["xdg-open", full_path])
            except Exception as error:
                messagebox.showerror("Open File Error", str(error))

    # ---------------- selection ----------------

    def selected_paths(self):

        paths = []

        for item in self.tree.selection():
            if item == "__PARENT__":
                continue
            path = self.item_paths.get(item)
            if path:
                paths.append(path)

        return paths

    # ---------------- keyboard clipboard ----------------

    def keyboard_copy(self):
        self.on_activate(self)
        self.master.master.context_copy()
        return "break"

    def keyboard_cut(self):
        self.on_activate(self)
        self.master.master.context_cut()
        return "break"

    def keyboard_paste(self):
        self.on_activate(self)
        self.master.master.context_paste()
        return "break"
