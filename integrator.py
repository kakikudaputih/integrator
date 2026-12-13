"""Entry point."""

import tkinter as tk

from five_tab_application import FiveTabApplication


if __name__ == "__main__":

    root = tk.Tk()
    app = FiveTabApplication(root)
    root.mainloop()
