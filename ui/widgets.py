# Built-in Python libraries:
import ctypes
import os
import sys
import tkinter as tk

# Third party Libraries (pip installs):
import customtkinter as ctk # Creates GUI
from customtkinter.windows.widgets.scaling.scaling_base_class import CTkScalingBaseClass # Patched below for the scaling fix
from PIL import Image # Loads and recolors the icons (pip install pillow)

# Local modules:
from paths import ASSETS_DIR
from ui.theme import COLORS, FONTS, WINDOW_WIDTH

# customtkinter 6.0.0 scaling fix (Windows at 125%, 150%...):
# 6.0.0 cuts the decimals off every scaled size (12.5 px -> 12), so frames end up 1-2 px too small:
# the options divider disappears and the dropdown borders get cut. These round halves up like 5.2.2 did.
def scale_size(self, value):
    """Scales a widget size up to the screen scaling, rounding whole numbers instead of cutting them"""
    scaling = self._CTkScalingBaseClass__widget_scaling
    return value * scaling if isinstance(value, float) else int(value * scaling + 0.5)

def unscale_size(self, value):
    """Turns a screen size back into an unscaled widget size, rounding whole numbers instead of cutting them"""
    scaling = self._CTkScalingBaseClass__widget_scaling
    return value / scaling if isinstance(value, float) else int(value / scaling + 0.5)

CTkScalingBaseClass._apply_widget_scaling = scale_size
CTkScalingBaseClass._reverse_widget_scaling = unscale_size

# UI helpers:
def load_icon(name, size, color=None):
    """Loads a PNG from the assets folder, optionally paints it with `color`, and returns it as a CTkImage (None if the file is missing)"""
    path = os.path.join(ASSETS_DIR, f'{name}.png')
    if not os.path.exists(path):
        return None
    image = Image.open(path).convert('RGBA')
    if color is not None:
        painted = Image.new('RGBA', image.size, color)
        painted.putalpha(image.getchannel('A')) # Keeps the icon's shape, swaps its color
        image = painted
    return ctk.CTkImage(light_image=image, dark_image=image, size=(size, size))

def set_window_icon(window):
    """Shows the app icon in the title bar and taskbar of `window`"""
    ico_path = os.path.join(ASSETS_DIR, 'icon.ico')
    png_path = os.path.join(ASSETS_DIR, 'icon.png')
    try:
        if sys.platform.startswith('win') and os.path.exists(ico_path):
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('ConsoleMode') # Own taskbar icon instead of Python's
            window.iconbitmap(ico_path)
        elif os.path.exists(png_path):
            window.icon_image = tk.PhotoImage(file=png_path) # Keep a reference so Python doesn't delete the image
            window.iconphoto(True, window.icon_image)
    except (tk.TclError, OSError, AttributeError):
        pass # A missing icon should never stop the app from opening

def add_hover_border(widget, frame=None):
    """Shows a thin orange border on `frame` (the widget itself by default) while the mouse is over `widget`"""
    frame = frame or widget
    rest_color = frame.cget('border_color')

    def on_enter(_event):
        if widget.cget('state') == 'disabled':
            return # No orange border on a greyed-out button
        frame.configure(border_color=COLORS['accent'])

    def on_leave(event):
        # Moving between the widget's inner parts (e.g. text -> background) also fires <Leave>, so ignore those:
        hovered = widget.winfo_containing(event.x_root, event.y_root)
        if hovered is not None and f'{hovered}.'.startswith(f'{widget}.'):
            return
        frame.configure(border_color=rest_color)

    widget.bind('<Enter>', on_enter, add='+')
    widget.bind('<Leave>', on_leave, add='+')

def create_section_label(parent, text, top_padding):
    """Small gray title above a group of cards"""
    label = ctk.CTkLabel(parent, text=text, font=FONTS['section'], text_color=COLORS['text_dim'], height=16, anchor='w')
    label.pack(fill='x', padx=4, pady=(top_padding, 8))

def create_card(parent):
    """Rounded panel used as background for each group of controls"""
    card = ctk.CTkFrame(parent, fg_color=COLORS['card'], border_width=1, border_color=COLORS['card_border'], corner_radius=12)
    card.pack(fill='x', pady=(0, 10))
    return card

def create_device_card(parent, icon_name, title, current_text, options):
    """Builds one device row: icon, name, what's active right now, and a dropdown to pick the target. Returns (current_label, dropdown)"""
    card = create_card(parent)
    card.grid_columnconfigure(1, weight=1) # The middle column takes the spare space, pushing the dropdown to the right

    # Icon badge:
    badge = ctk.CTkLabel(card, text='', image=load_icon(icon_name, 22, COLORS['accent']), width=44, height=44, fg_color=COLORS['accent_soft'], corner_radius=10)
    badge.grid(row=0, column=0, padx=(16, 14), pady=16)

    # Name and current device:
    info = ctk.CTkFrame(card, fg_color='transparent')
    info.grid(row=0, column=1, sticky='w')
    title_label = ctk.CTkLabel(info, text=title, font=FONTS['card_title'], text_color=COLORS['text'], height=20, anchor='w')
    title_label.pack(anchor='w')
    active_row = ctk.CTkFrame(info, fg_color='transparent')
    active_row.pack(anchor='w', pady=(3, 0))
    active_dot = ctk.CTkLabel(active_row, text='●', font=FONTS['dot'], text_color=COLORS['accent'], width=8, height=18)
    active_dot.pack(side='left', anchor='n', padx=(0, 6))
    current_label = ctk.CTkLabel(active_row, text=current_text, font=FONTS['small'], text_color=COLORS['text_muted'], wraplength=240, justify='left', anchor='w', height=18)
    current_label.pack(side='left')

    # Target selector (wrapped in a frame so it can show the orange hover border):
    picker = ctk.CTkFrame(card, fg_color='transparent')
    picker.grid(row=0, column=2, padx=(12, 16), pady=14)
    caption = ctk.CTkLabel(picker, text='SWITCH TO', font=FONTS['caption'], text_color=COLORS['text_dim'], height=14, anchor='w')
    caption.pack(fill='x', padx=4, pady=(0, 5))
    field = ctk.CTkFrame(picker, fg_color=COLORS['field'], border_width=1, border_color=COLORS['field_border'], corner_radius=9)
    field.pack()
    dropdown = ctk.CTkOptionMenu(
        field, values=options, width=340, height=34, corner_radius=7, dynamic_resizing=False,
        fg_color=COLORS['field'], button_color=COLORS['field'], button_hover_color=COLORS['field'],
        text_color=COLORS['text'], font=FONTS['body'],
        dropdown_fg_color=COLORS['field'], dropdown_hover_color=COLORS['accent'],
        dropdown_text_color=COLORS['text'], dropdown_font=FONTS['body']
    )
    dropdown.pack(padx=2, pady=2)
    add_hover_border(dropdown, field)

    return current_label, dropdown

def create_option_row(parent, row, title, description, variable):
    """One toggle row: title and description on the left, switch on the right"""
    text_frame = ctk.CTkFrame(parent, fg_color='transparent')
    text_frame.grid(row=row, column=0, sticky='w', padx=(18, 12), pady=13)
    title_label = ctk.CTkLabel(text_frame, text=title, font=FONTS['body_bold'], text_color=COLORS['text'], height=18, anchor='w')
    title_label.pack(anchor='w')
    description_label = ctk.CTkLabel(text_frame, text=description, font=FONTS['small'], text_color=COLORS['text_muted'], height=16, anchor='w')
    description_label.pack(anchor='w', pady=(3, 0))

    switch = ctk.CTkSwitch(
        parent, text='', variable=variable, onvalue='on', offvalue='off',
        width=44, switch_width=44, switch_height=22,
        progress_color=COLORS['accent'], fg_color=COLORS['switch_off'],
        button_color=COLORS['switch_knob'], button_hover_color='#FFFFFF'
    )
    switch.grid(row=row, column=1, sticky='e', padx=(12, 12))

    # Clicking the text flips the switch too:
    for label in (title_label, description_label):
        label.bind('<Button-1>', lambda _event: switch.toggle(), add='+')
        label.configure(cursor='hand2')

    return switch

def create_button(parent, text, icon_name, text_color, command, width):
    """Dark gray button that gets a thin orange border on hover"""
    button = ctk.CTkButton(
        parent, text=text, image=load_icon(icon_name, 18, text_color), compound='left',
        command=command, width=width, height=42, corner_radius=10, font=FONTS['button'],
        fg_color=COLORS['field'], hover_color=COLORS['field_hover'], text_color=text_color,
        border_width=1, border_color=COLORS['field_border'], text_color_disabled=COLORS['text_dim']
    )
    add_hover_border(button)
    return button

def fit_window_to_content(window):
    """Makes `window` exactly as tall as its content, so adding rows (e.g. a microphone) just makes it taller"""
    window.update_idletasks()
    scaling = ctk.ScalingTracker.get_window_scaling(window)
    height = round(window.winfo_reqheight() / scaling)
    window.geometry(f'{WINDOW_WIDTH}x{height}')
