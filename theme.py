"""Shared colors and widget helpers."""

import tkinter as tk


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
