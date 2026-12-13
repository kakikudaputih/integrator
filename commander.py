"""Commander: two-pane file manager with copy/move/delete/rename actions."""

import os
import shutil
import tkinter as tk
from datetime import datetime
from tkinter import ttk, messagebox, simpledialog
from Function.Drive import Drive

from theme import COLORS, create_color_button
from file_panel import FilePanel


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
