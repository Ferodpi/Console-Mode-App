# Built-in Python libraries:
import ctypes
import json
import os
import sys
import tkinter as tk

# Third party Libraries (pip installs):
import customtkinter as ctk # Creates GUI
from PIL import Image # Loads and recolors the icons (pip install pillow)

# Local modules:
import backend

# Set path to save settings:
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SAVE_PATH = os.path.join(BASE_DIR, 'settings.json')

# Set path to the icons folder (PyInstaller unpacks bundled files into sys._MEIPASS, otherwise it's next to this file/the .exe):
ASSETS_DIR = os.path.join(getattr(sys, '_MEIPASS', BASE_DIR), 'assets')
if not os.path.isdir(ASSETS_DIR):
    ASSETS_DIR = os.path.join(BASE_DIR, 'assets')

# Color palette:
# Every color in the interface comes from here, so changing a value here restyles the whole app.
COLORS = {
    'window':       '#151517', # App background
    'card':         '#1E1E21', # Panels
    'card_border':  '#2A2A2E',
    'field':        '#28282C', # Dropdowns and buttons
    'field_hover':  '#303035',
    'field_border': '#38383E',
    'text':         '#EDEDEF',
    'text_muted':   '#9B9BA3',
    'text_dim':     '#6A6A72',
    'accent':       "#FF9244", # Orange details
    'accent_soft':  '#34241A', # Dark orange tint behind the device icons
    'switch_off':   '#3A3A40',
    'switch_knob':  '#F2F2F2',
}

WINDOW_WIDTH = 760

# Functions:
def apply():
    """Applies the selected display and audio settings, saves preferences if requested, and optionally launches Steam on Big Picture mode"""
    target_display = display_dropdown.get()
    target_speaker = speaker_dropdown.get()
    backend.set_display(display_map[target_display])
    backend.set_speaker(speaker_map[target_speaker])
    current_display_label.configure(text=target_display)
    current_speaker_label.configure(text=target_speaker)

    # Remember choices logic:
    if remember_var.get() == 'on':
        settings = {
            'display': target_display,
            'speaker': target_speaker,
            'remember': 'on',
            'steam': steam_var.get()
        }
        with open(SAVE_PATH, 'w', encoding='utf-8') as f:
            json.dump(settings, f, indent=4)
    else:
        if os.path.exists(SAVE_PATH):
            os.remove(SAVE_PATH)

    if steam_var.get() == 'on':
        backend.launch_steam()

def revert():
    """Restores the original system display and default audio endpoint, and closes Big Picture"""
    backend.set_display(current_display_raw)
    backend.set_speaker(current_speaker_raw)
    if steam_var.get() == 'on':
        backend.close_bigPicture()
    current_display_label.configure(text=current_display)
    current_speaker_label.configure(text=current_speaker)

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

def set_window_icon():
    """Shows the app icon in the title bar and taskbar"""
    ico_path = os.path.join(ASSETS_DIR, 'icon.ico')
    png_path = os.path.join(ASSETS_DIR, 'icon.png')
    try:
        if sys.platform.startswith('win') and os.path.exists(ico_path):
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('ConsoleMode') # Own taskbar icon instead of Python's
            app.iconbitmap(ico_path)
        elif os.path.exists(png_path):
            app.icon_image = tk.PhotoImage(file=png_path) # Keep a reference so Python doesn't delete the image
            app.iconphoto(True, app.icon_image)
    except (tk.TclError, OSError, AttributeError):
        pass # A missing icon should never stop the app from opening

def add_hover_border(widget, frame=None):
    """Shows a thin orange border on `frame` (the widget itself by default) while the mouse is over `widget`"""
    frame = frame or widget
    rest_color = frame.cget('border_color')

    def on_enter(_event):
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
        border_width=1, border_color=COLORS['field_border']
    )
    add_hover_border(button)
    return button

def fit_window_to_content():
    """Makes the window exactly as tall as its content, so adding rows (e.g. a microphone) just makes it taller"""
    app.update_idletasks()
    scaling = ctk.ScalingTracker.get_window_scaling(app)
    height = round(app.winfo_reqheight() / scaling)
    app.geometry(f'{WINDOW_WIDTH}x{height}')

# Create hardware lists:
monitors = backend.get_displays()

# Build display options and mappings:
monitor_options = []
display_map = {}
current_display = 'Unknown'
current_display_raw = 'Unknown'

for index, m in enumerate(monitors, start=1):
    display_name = backend.get_display_name(m, index)

    display_label = backend.get_display_label(m, index)
    display_entry = f'{display_name} [{display_label}] ({m.width}x{m.height})'
    monitor_options.append(display_entry)
    display_map[display_entry] = m.name

    if m.is_primary:
        current_display = display_entry
        current_display_raw = m.name

# Get audio devices:
speaker_options, speaker_map, current_speaker, current_speaker_raw = backend.get_audio_devices()

# System skin:
ctk.set_appearance_mode('dark')
ctk.set_default_color_theme('blue')

# Main window:
app = ctk.CTk(fg_color=COLORS['window'])
app.title('Console Mode')
app.resizable(False, False)
set_window_icon()

# Fonts (they can only be created after the window exists):
FONTS = {
    'title':      ctk.CTkFont(size=22, weight='bold'),
    'subtitle':   ctk.CTkFont(size=13),
    'section':    ctk.CTkFont(size=11, weight='bold'),
    'caption':    ctk.CTkFont(size=10, weight='bold'),
    'card_title': ctk.CTkFont(size=15, weight='bold'),
    'body':       ctk.CTkFont(size=13),
    'body_bold':  ctk.CTkFont(size=13, weight='bold'),
    'small':      ctk.CTkFont(size=12),
    'dot':        ctk.CTkFont(size=9),
    'button':     ctk.CTkFont(size=14, weight='bold'),
}

content = ctk.CTkFrame(app, fg_color='transparent')
content.pack(fill='both', expand=True, padx=24, pady=(22, 22))

# Header:
header = ctk.CTkFrame(content, fg_color='transparent')
header.pack(fill='x')
logo = ctk.CTkLabel(header, text='', image=load_icon('icon', 48), width=48)
logo.pack(side='left', padx=(0, 14))
titles = ctk.CTkFrame(header, fg_color='transparent')
titles.pack(side='left')
title_label = ctk.CTkLabel(titles, text='Console Mode', font=FONTS['title'], text_color=COLORS['text'], height=28, anchor='w')
title_label.pack(anchor='w')
subtitle_label = ctk.CTkLabel(titles, text='Switch your display and audio in one click', font=FONTS['subtitle'], text_color=COLORS['text_muted'], height=18, anchor='w')
subtitle_label.pack(anchor='w')

# Devices (current output + target selector for each one):
create_section_label(content, 'DEVICES', top_padding=24)
current_display_label, display_dropdown = create_device_card(content, 'display', 'Display', current_display, monitor_options)
current_speaker_label, speaker_dropdown = create_device_card(content, 'speaker', 'Speaker', current_speaker, speaker_options)
# Microphone support later is one more line (the 'mic' icon is already in assets):
# current_mic_label, mic_dropdown = create_device_card(content, 'mic', 'Microphone', current_mic, mic_options)

display_dropdown.set(monitor_options[0])
speaker_dropdown.set(speaker_options[0])

# Options:
remember_var = ctk.StringVar(value='off')
steam_var = ctk.StringVar(value='off')

create_section_label(content, 'OPTIONS', top_padding=12)
options_card = create_card(content)
options_card.grid_columnconfigure(0, weight=1)
remember_switch = create_option_row(options_card, 0, 'Remember choices', 'Load this setup next time you open the app', remember_var)
options_divider = ctk.CTkFrame(options_card, height=2, fg_color=COLORS['card_border'], corner_radius=0)
options_divider.grid(row=1, column=0, columnspan=2, sticky='ew', padx=18)
steam_switch = create_option_row(options_card, 2, 'Steam Big Picture', 'Opens on the target display with Apply, closes with Revert', steam_var)

# Buttons:
button_frame = ctk.CTkFrame(content, fg_color='transparent')
button_frame.pack(fill='x', pady=(14, 0))

revert_btn = create_button(button_frame, 'Revert', 'revert', COLORS['text_muted'], revert, width=140)
revert_btn.pack(side='left')
apply_btn = create_button(button_frame, 'Apply', 'check', COLORS['accent'], apply, width=180)
apply_btn.pack(side='right')

# Load saved settings:
if os.path.exists(SAVE_PATH):
    try:
        with open(SAVE_PATH, 'r', encoding='utf-8') as f:
            saved = json.load(f)
        if saved.get('display') in monitor_options:
            display_dropdown.set(saved['display'])
        if saved.get('speaker') in speaker_options:
            speaker_dropdown.set(saved['speaker'])

        remember_var.set(saved.get('remember', 'off'))
        steam_var.set(saved.get('steam', 'off'))

    # Delete config file if app fails to read it:
    except Exception:
        if os.path.exists(SAVE_PATH):
            os.remove(SAVE_PATH)

fit_window_to_content()

# Start:
if __name__ == '__main__':
    app.mainloop()
