import os
import sys
import shutil
import random
import subprocess
import tkinter as tk
from datetime import datetime, timedelta
from tkinter import ttk, messagebox, filedialog, simpledialog
from Function.Drive import Drive

# ============================================================
# THEME (look & feel from the original tab.py)
# ============================================================

COLORS = {
    "background": "#1e1e2e",
    "panel": "#28283c",
    "tab": "#35354d",
    "active": "#007acc",
    "text": "#ffffff",
    "secondary": "#aaaaaa",
    "title": "#00bfff",
    "separator": "#44445a",
    "status": "#151522",
    "stripe": "#2f2f46",
    # Commander action buttons
    "button_copy": "#2563EB",
    "button_move": "#059669",
    "button_delete": "#DC2626",
    "button_refresh": "#475569",
    "button_new": "#7C3AED",
    "button_exit": "#64748B",
}


def create_color_button(parent, text, color, command):
    return tk.Button(
        parent,
        text=text,
        command=command,
        bg=color,
        fg="white",
        activebackground=COLORS["active"],
        activeforeground="white",
        font=("Segoe UI", 9, "bold"),
        relief="flat",
        bd=0,
        padx=14,
        pady=9,
        cursor="hand2",
    )


# ============================================================
# FILE PANEL (from T1.py)
# ============================================================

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


# ============================================================
# COMMANDER VIEW (T1.py's TotalCommander, now a frame
# that lives inside the first tab instead of its own window)
# ============================================================

class Commander(tk.Frame):

    def __init__(self, parent, status):

        super().__init__(parent, bg=COLORS["background"])

        # Set Drive
        self.driveObj=Drive();
        self.driveObj.process();
        self.source=self.driveObj.getSource()
        self.destination=self.driveObj.getDestination()
        # Status label of the main application
        self.status = status

        self.active_panel = None

        # Internal clipboard
        self.clipboard_paths = []
        self.clipboard_mode = None

        # ---- Action buttons (packed first so they never get clipped) ----
        actions = tk.Frame(self, bg=COLORS["background"], pady=8)
        actions.pack(side="bottom", fill="x")

        create_color_button(
            actions, "F5  COPY", COLORS["button_copy"], self.copy_files
        ).pack(side="left", padx=4)

        create_color_button(
            actions, "F6  MOVE", COLORS["button_move"], self.move_files
        ).pack(side="left", padx=4)

        create_color_button(
            actions, "F8  DELETE", COLORS["button_delete"], self.delete_files
        ).pack(side="left", padx=4)

        create_color_button(
            actions, "F2  REFRESH", COLORS["button_refresh"], self.refresh_all
        ).pack(side="left", padx=4)

        create_color_button(
            actions, "NEW FOLDER", COLORS["button_new"], self.create_folder
        ).pack(side="left", padx=4)

        create_color_button(
            actions, "EXIT", COLORS["button_exit"],
            lambda: self.winfo_toplevel().destroy()
        ).pack(side="right", padx=4)

        # ---- Main panels ----
        panels = ttk.Frame(self)
        panels.pack(fill="both", expand=True)

        panels.columnconfigure(0, weight=1)
        panels.columnconfigure(1, weight=1)
        panels.rowconfigure(0, weight=1)

        self.left = FilePanel(
            panels, "LEFT PANEL", self.set_active_panel, self.show_context_menu, self.check_path(self.source)
        )
        self.left.grid(row=0, column=0, sticky="nsew", padx=(0, 4))

        self.right = FilePanel(
            panels, "RIGHT PANEL", self.set_active_panel, self.show_context_menu, self.check_path(self.destination)
        )
        self.right.grid(row=0, column=1, sticky="nsew", padx=(4, 0))

        self.active_panel = self.left

        # ---- Keyboard shortcuts (only active while this tab is visible) ----
        top = self.winfo_toplevel()

        for key, func in (
            ("<F5>", self.copy_files),
            ("<F6>", self.move_files),
            ("<F8>", self.delete_files),
            ("<F2>", self.refresh_all),
            ("<Control-n>", self.create_folder),
        ):
            top.bind(key, lambda event, f=func: self.run_shortcut(f), add="+")

    def run_shortcut(self, func):
        if self.winfo_ismapped():
            func()
    def check_path(self,path):
        if os.path.exists(path):
            return path
        else:
            return r"C:/b1"
    def set_status(self, text):
        self.status.config(text=text)

    # ---------------- active panel ----------------

    def set_active_panel(self, panel):
        self.active_panel = panel

    def get_panels(self):
        if self.active_panel == self.left:
            return self.left, self.right
        return self.right, self.left

    # ---------------- destination safety ----------------

    def check_destination(self, source, target):

        if os.path.lexists(target):
            raise FileExistsError(f"Destination already exists:\n{target}")

        if os.path.isdir(source) and not os.path.islink(source):

            source_abs = os.path.abspath(source)
            target_abs = os.path.abspath(target)

            try:
                common = os.path.commonpath([source_abs, target_abs])

                if common == source_abs:
                    raise ValueError(
                        "Cannot copy or move a directory "
                        "into itself or its subdirectories."
                    )

            except ValueError as error:
                if "Cannot copy" in str(error):
                    raise
                # Different drives are allowed.

    # ---------------- copy ----------------

    def copy_files(self):

        source_panel, destination_panel = self.get_panels()
        paths = source_panel.selected_paths()

        if not paths:
            self.set_status("  No files selected")
            return

        copied = 0
        errors = []

        for path in paths:
            try:
                target = os.path.join(
                    destination_panel.current_path, os.path.basename(path)
                )
                self.check_destination(path, target)

                if os.path.isdir(path) and not os.path.islink(path):
                    shutil.copytree(path, target)
                else:
                    shutil.copy2(path, target)

                copied += 1

            except Exception as error:
                errors.append(f"{os.path.basename(path)}: {error}")

        self.refresh_all()
        self.set_status(f"  Copied {copied} of {len(paths)} item(s)")

        if errors:
            messagebox.showerror("Copy Errors", "\n\n".join(errors))

    # ---------------- move ----------------

    def move_files(self):

        source_panel, destination_panel = self.get_panels()
        paths = source_panel.selected_paths()

        if not paths:
            self.set_status("  No files selected")
            return

        moved = 0
        errors = []

        for path in paths:
            try:
                target = os.path.join(
                    destination_panel.current_path, os.path.basename(path)
                )
                self.check_destination(path, target)
                shutil.move(path, target)
                moved += 1

            except Exception as error:
                errors.append(f"{os.path.basename(path)}: {error}")

        self.refresh_all()
        self.set_status(f"  Moved {moved} of {len(paths)} item(s)")

        if errors:
            messagebox.showerror("Move Errors", "\n\n".join(errors))

    # ---------------- delete ----------------

    def delete_files(self):

        source_panel, _ = self.get_panels()
        paths = source_panel.selected_paths()

        if not paths:
            self.set_status("  No files selected")
            return

        confirm = messagebox.askyesno(
            "Confirm Delete",
            f"Delete {len(paths)} selected item(s)?\n\n"
            "This operation cannot be undone.",
        )

        if not confirm:
            return

        deleted = 0
        errors = []

        for path in paths:
            try:
                if os.path.isdir(path) and not os.path.islink(path):
                    shutil.rmtree(path)
                else:
                    os.remove(path)
                deleted += 1

            except Exception as error:
                errors.append(f"{os.path.basename(path)}: {error}")

        self.refresh_all()
        self.set_status(f"  Deleted {deleted} of {len(paths)} item(s)")

        if errors:
            messagebox.showerror("Delete Errors", "\n\n".join(errors))

    # ---------------- new folder ----------------

    def create_folder(self):

        source_panel, _ = self.get_panels()

        folder_name = simpledialog.askstring(
            "New Folder", "Enter new folder name:", parent=self
        )

        if not folder_name:
            return

        folder_name = folder_name.strip()

        invalid_chars = '<>:"/\\|?*'

        if (
            not folder_name
            or folder_name in (".", "..")
            or folder_name != os.path.basename(folder_name)
            or "\0" in folder_name
            or any(char in folder_name for char in invalid_chars)
        ):
            messagebox.showerror(
                "Invalid Name", "Please enter a valid folder name."
            )
            return

        try:
            new_path = os.path.join(source_panel.current_path, folder_name)
            os.mkdir(new_path)
            source_panel.refresh()
            self.set_status(f"  Created folder: {folder_name}")

        except Exception as error:
            messagebox.showerror("Create Folder Error", str(error))

    # ---------------- right-click context menu ----------------

    def show_context_menu(self, event, panel):

        self.set_active_panel(panel)

        item = panel.tree.identify_row(event.y)

        if item:
            if item not in panel.tree.selection():
                panel.tree.selection_set(item)
                panel.tree.focus(item)
        else:
            panel.tree.selection_remove(panel.tree.selection())

        selected = panel.selected_paths()

        menu = tk.Menu(
            self,
            tearoff=0,
            bg=COLORS["panel"],
            fg=COLORS["text"],
            activebackground=COLORS["active"],
            activeforeground="white",
            disabledforeground="#64748B",
            font=("Segoe UI", 10),
            relief="flat",
            bd=1,
        )

        menu.add_command(
            label="??  Open",
            command=lambda: panel.open_item(),
            state="normal" if item and item != "__PARENT__" else "disabled",
        )

        menu.add_separator()

        menu.add_command(
            label="?  Cut",
            command=self.context_cut,
            state="normal" if selected else "disabled",
        )

        menu.add_command(
            label="??  Copy",
            command=self.context_copy,
            state="normal" if selected else "disabled",
        )

        menu.add_command(
            label="??  Paste",
            command=self.context_paste,
            state="normal" if self.clipboard_paths else "disabled",
        )

        menu.add_separator()

        menu.add_command(
            label="?  Rename",
            command=self.context_rename,
            state="normal" if len(selected) == 1 else "disabled",
        )

        menu.add_command(
            label="??  Delete",
            command=self.delete_files,
            state="normal" if selected else "disabled",
        )

        menu.add_separator()

        menu.add_command(label="??  New Folder", command=self.create_folder)
        menu.add_command(label="??  Refresh", command=self.refresh_all)

        menu.add_separator()

        menu.add_command(
            label="?  Properties",
            command=self.context_properties,
            state="normal" if len(selected) == 1 else "disabled",
        )

        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    # ---------------- cut / copy / paste ----------------

    def context_cut(self):
        self.clipboard_paths = self.active_panel.selected_paths()
        self.clipboard_mode = "cut"
        self.set_status(f"  Cut {len(self.clipboard_paths)} item(s)")

    def context_copy(self):
        self.clipboard_paths = self.active_panel.selected_paths()
        self.clipboard_mode = "copy"
        self.set_status(f"  Copied {len(self.clipboard_paths)} item(s)")

    def context_paste(self):

        if not self.clipboard_paths:
            return

        destination_dir = self.active_panel.current_path

        total = len(self.clipboard_paths)
        completed = 0
        errors = []

        for source in self.clipboard_paths:
            try:
                if not os.path.lexists(source):
                    raise FileNotFoundError(
                        f"Source no longer exists:\n{source}"
                    )

                target = os.path.join(
                    destination_dir, os.path.basename(source)
                )

                if os.path.abspath(source) == os.path.abspath(target):
                    raise ValueError("Source and destination are the same.")

                self.check_destination(source, target)

                if self.clipboard_mode == "cut":
                    shutil.move(source, target)
                elif os.path.isdir(source) and not os.path.islink(source):
                    shutil.copytree(source, target)
                else:
                    shutil.copy2(source, target)

                completed += 1

            except Exception as error:
                errors.append(f"{os.path.basename(source)}: {error}")

        # Clear clipboard after a completely successful cut
        if self.clipboard_mode == "cut" and not errors:
            self.clipboard_paths = []
            self.clipboard_mode = None

        self.refresh_all()
        self.set_status(f"  Pasted {completed} of {total} item(s)")

        if errors:
            messagebox.showerror("Paste Errors", "\n\n".join(errors))

    # ---------------- rename ----------------

    def context_rename(self):

        panel = self.active_panel
        paths = panel.selected_paths()

        if len(paths) != 1:
            return

        source = paths[0]
        old_name = os.path.basename(source)

        new_name = simpledialog.askstring(
            "Rename", "Enter new name:", initialvalue=old_name, parent=self
        )

        if not new_name:
            return

        new_name = new_name.strip()

        invalid_chars = '<>:"/\\|?*'

        if (
            new_name in (".", "..")
            or new_name != os.path.basename(new_name)
            or "\0" in new_name
            or any(char in new_name for char in invalid_chars)
        ):
            messagebox.showerror(
                "Invalid Name", "Please enter a valid file or directory name."
            )
            return

        target = os.path.join(panel.current_path, new_name)

        try:
            if os.path.abspath(source) == os.path.abspath(target):
                return

            if os.path.lexists(target):
                raise FileExistsError(
                    "A file or directory with that name already exists."
                )

            os.rename(source, target)
            panel.refresh()
            self.set_status(f"  Renamed: {old_name} -> {new_name}")

        except Exception as error:
            messagebox.showerror("Rename Error", str(error))

    # ---------------- properties ----------------

    def context_properties(self):

        panel = self.active_panel
        paths = panel.selected_paths()

        if len(paths) != 1:
            return

        path = paths[0]

        try:
            name = os.path.basename(path)

            if os.path.isdir(path):
                item_type = "Directory"
                size = "Not calculated"
            else:
                item_type = "File"
                size = panel.format_size(os.path.getsize(path))

            modified = datetime.fromtimestamp(
                os.path.getmtime(path)
            ).strftime("%Y-%m-%d %H:%M:%S")

            created = datetime.fromtimestamp(
                os.path.getctime(path)
            ).strftime("%Y-%m-%d %H:%M:%S")

            messagebox.showinfo(
                "Properties",
                f"Name: {name}\n\n"
                f"Location: {os.path.dirname(path)}\n\n"
                f"Type: {item_type}\n\n"
                f"Size: {size}\n\n"
                f"Created: {created}\n\n"
                f"Modified: {modified}\n\n"
                f"Full Path: {path}",
            )

        except Exception as error:
            messagebox.showerror("Properties Error", str(error))

    # ---------------- refresh both ----------------

    def refresh_all(self):
        self.left.refresh()
        self.right.refresh()
        self.set_status("  Directory listings refreshed")


# ============================================================
# RANDOM DATA GENERATORS (for the other tabs)
# ============================================================

PEOPLE = ["Alice", "Budi", "Citra", "Dewi", "Eko", "Farah",
          "Gita", "Hendra", "Indra", "Joko", "Kiki", "Lina"]


def random_date(days_back=90):
    return datetime.now() - timedelta(
        days=random.randint(0, days_back), minutes=random.randint(0, 1440)
    )


def files_row(i):
    ext, ftype = random.choice([
        (".docx", "Word Document"), (".xlsx", "Spreadsheet"),
        (".pdf", "PDF"), (".png", "Image"), (".txt", "Text"),
        (".zip", "Archive"), (".py", "Python Script"), (".csv", "CSV"),
    ])
    word = random.choice(["report", "invoice", "backup", "photo",
                          "notes", "data", "draft", "budget"])
    kb = random.randint(1, 20000)
    size = f"{kb / 1024:.1f} MB" if kb >= 1024 else f"{kb} KB"
    return (
        f"{word}_{random.randint(1, 99):02d}{ext}",
        size,
        ftype,
        random_date().strftime("%Y-%m-%d %H:%M"),
    )


def projects_row(i):
    status = random.choice(["Planning", "In Progress", "In Progress",
                            "On Hold", "Completed"])
    progress = {
        "Planning": random.randint(0, 15),
        "Completed": 100,
        "On Hold": random.randint(10, 70),
    }.get(status, random.randint(10, 95))
    return (
        f"PRJ-{1000 + i}",
        f"Project {random.choice(['Alpha', 'Beta', 'Gamma', 'Delta', 'Epsilon', 'Zeta', 'Omega', 'Sigma'])}",
        random.choice(PEOPLE),
        status,
        f"{progress}%",
        (datetime.now() + timedelta(days=random.randint(-30, 120))).strftime("%Y-%m-%d"),
    )


def reports_row(i):
    return (
        f"RPT-{2000 + i}",
        f"{random.choice(['Sales', 'Inventory', 'Usage', 'Billing', 'Audit', 'Security', 'Performance'])} Report",
        random.choice(["Finance", "Operations", "IT", "Management"]),
        random_date(60).strftime("%Y-%m-%d"),
        f"{random.randint(50, 50000):,}",
        random.choice(["Ready", "Ready", "Processing", "Failed", "Scheduled"]),
    )


SETTING_OPTIONS = {
    "Theme": ("Appearance", ["Dark", "Light", "System"]),
    "Language": ("General", ["English", "Indonesian", "Japanese"]),
    "Auto Save": ("General", ["On", "Off"]),
    "Notifications": ("General", ["All", "Mentions only", "None"]),
    "Update Channel": ("System", ["Stable", "Beta", "Nightly"]),
    "Font Size": ("Appearance", ["9", "10", "11", "12", "14"]),
    "Proxy": ("Network", ["None", "System", "Manual"]),
    "Timeout (s)": ("Network", ["15", "30", "60", "120"]),
    "Log Level": ("System", ["Error", "Warning", "Info", "Debug"]),
    "Backup Interval": ("System", ["Daily", "Weekly", "Monthly"]),
    "Two-Factor Auth": ("Security", ["Enabled", "Disabled"]),
    "Session Lock": ("Security", ["5 min", "15 min", "30 min", "Never"]),
}


def settings_rows():
    rows = []
    for name, (category, options) in SETTING_OPTIONS.items():
        rows.append((name, random.choice(options), category,
                     random_date(120).strftime("%Y-%m-%d %H:%M")))
    random.shuffle(rows)
    return rows


# ============================================================
# MAIN APPLICATION
# ============================================================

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


# ---------------- MAIN PROGRAM ----------------

if __name__ == "__main__":

    root = tk.Tk()
    app = FiveTabApplication(root)
    root.mainloop()