# Built-in Python libraries:
import sys
import tkinter as tk

# Third party Libraries (pip installs):
import customtkinter as ctk # Creates GUI

# Local modules:
from ui.theme import COLORS
from ui.widgets import add_hover_border, set_window_icon

# Popups:
def show_error_window(message, title="Can't start Console Mode", parent=None):
    """Small dark window with a title, a message and an OK button that closes it.
    Without `parent` it is a standalone window (used before the app opens); with `parent` it sits on top of the app and blocks it until closed"""
    if parent is None:
        window = ctk.CTk(fg_color=COLORS['window'])
    else:
        window = ctk.CTkToplevel(parent, fg_color=COLORS['window'])
        window.transient(parent) # Stays on top of the main window
    window.title('Console Mode')
    window.resizable(False, False)
    set_window_icon(window)

    content = ctk.CTkFrame(window, fg_color='transparent')
    content.pack(fill='both', expand=True, padx=24, pady=22)

    title_label = ctk.CTkLabel(content, text=title, font=ctk.CTkFont(size=18, weight='bold'), text_color=COLORS['text'], anchor='w')
    title_label.pack(fill='x')
    body = ctk.CTkLabel(content, text=message, font=ctk.CTkFont(size=13), text_color=COLORS['text_muted'], wraplength=420, justify='left', anchor='w')
    body.pack(fill='x', pady=(10, 18))

    ok_button = ctk.CTkButton(
        content, text='OK', command=window.destroy, width=120, height=38, corner_radius=10,
        font=ctk.CTkFont(size=14, weight='bold'),
        fg_color=COLORS['field'], hover_color=COLORS['field_hover'], text_color=COLORS['accent'],
        border_width=1, border_color=COLORS['field_border']
    )
    ok_button.pack(side='right')
    add_hover_border(ok_button)

    window.bind('<Return>', lambda _event: window.destroy())
    window.bind('<Escape>', lambda _event: window.destroy())
    if parent is None:
        window.mainloop()
    else:
        # Center it over the app and wait until it's closed:
        window.update_idletasks()
        # Uses the popup's requested size: on Windows it's still hidden here, so its real size isn't known yet
        x = parent.winfo_rootx() + (parent.winfo_width() - window.winfo_reqwidth()) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - window.winfo_reqheight()) // 2
        window.geometry(f'+{x}+{y}') # Can be negative: on Windows, screens left of or above the primary one have negative positions
        window.after(10, window.grab_set) # Blocks clicks on the main window while the popup is open
        window.focus_force()
        parent.wait_window(window)

def show_toast(anchor, message, duration_ms=2000):
    """Small dark notice right under `anchor` (e.g. the refresh button) that closes itself after `duration_ms`; it has no buttons"""
    window = anchor.winfo_toplevel()
    if getattr(window, 'toast', None) is not None:
        window.toast.destroy() # Only one notice at a time (e.g. refresh clicked twice quickly)
    toast = ctk.CTkFrame(window, fg_color=COLORS['card'], border_width=1, border_color=COLORS['card_border'], corner_radius=10)
    label = ctk.CTkLabel(toast, text=message, font=ctk.CTkFont(size=12), text_color=COLORS['text_muted'], justify='left', anchor='w')
    label.pack(padx=14, pady=8)
    toast.place(in_=anchor, relx=1, rely=1, y=6, anchor='ne') # Right edge lined up with the button, just below it
    toast.lift()
    window.toast = toast

    def close():
        if toast.winfo_exists():
            toast.destroy()
        if getattr(window, 'toast', None) is toast:
            window.toast = None
    toast.after(duration_ms, close)

def exit_with_error(message, title="Can't start Console Mode"):
    """Shows `message` in the terminal and in a popup, then closes the app"""
    print(f'{title}\n\n{message}', file=sys.stderr) # Also visible in the terminal, in case no window can open
    try:
        show_error_window(message, title)
    except tk.TclError:
        pass # No screen available (e.g. over SSH), the terminal message is enough
    sys.exit(1)
