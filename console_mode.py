# Built-in Python libraries:
import ctypes
import json
import os
import subprocess
import sys
import tkinter as tk

# Third party Libraries (pip installs):
import customtkinter as ctk # Creates GUI
from PIL import Image # Loads and recolors the icons (pip install pillow)

# Local modules:
# The backend refuses to load on systems it doesn't support yet (e.g. GNOME, or KDE on X11).
# Instead of crashing, keep the reason and show it in a popup further down:
try:
    import backend
    BACKEND_ERROR = None
except NotImplementedError as error:
    backend = None
    BACKEND_ERROR = str(error)
except Exception as error: # Anything else that breaks while loading (e.g. a missing pip package) also gets a popup instead of a silent crash
    backend = None
    BACKEND_ERROR = (
        "Console Mode couldn't load the part that talks to your system.\n\n"
        f'Details: {type(error).__name__}: {error}'
    )
    if isinstance(error, ImportError):
        BACKEND_ERROR += '\n\nIf you are running from source, install the requirements with:\n\npip install -r requirements.txt'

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
    problems = []

    # Read what the system is using right now, before anything changes (this is what Revert will go back to):
    display_before = read_current(backend.get_primary_display)
    speaker_before = read_current(backend.get_default_speaker)
    big_picture_before = read_current(backend.get_big_picture_display) if steam_var.get() == 'on' else None

    if switch_device('display', target_display, backend.set_display, display_map[target_display], problems):
        current_display_label.configure(text=target_display)
        remember_for_revert('display', display_before, display_map[target_display])
    if switch_device('audio device', target_speaker, backend.set_speaker, speaker_map[target_speaker], problems):
        current_speaker_label.configure(text=target_speaker)
        remember_for_revert('speaker', speaker_before, speaker_map[target_speaker])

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
        if run_steam_step(backend.launch_steam, "Steam wasn't found, so Big Picture couldn't be opened. Install Steam or turn off the Steam Big Picture option.", problems):
            # Only the first Apply decides what Revert does with Big Picture:
            if 'opened_big_picture' not in revert_state and 'big_picture_display' not in revert_state:
                if big_picture_before:
                    revert_state['big_picture_display'] = big_picture_before # It was already open: Revert moves it back there
                else:
                    revert_state['opened_big_picture'] = True # Apply opened it: Revert closes it

    update_revert_button()
    report_problems("Couldn't apply everything", problems)

def revert():
    """Puts back the display and speaker from before the first Apply. Closes Big Picture if Apply opened it, or moves it back to its screen if it was already open"""
    problems = []
    if 'display' in revert_state:
        display_id = revert_state['display']
        name = friendly_name(display_map, display_id)
        if switch_device('display', name, backend.set_display, display_id, problems):
            current_display_label.configure(text=name)
            del revert_state['display']
    if 'speaker' in revert_state:
        speaker_id = revert_state['speaker']
        name = friendly_name(speaker_map, speaker_id)
        if switch_device('audio device', name, backend.set_speaker, speaker_id, problems):
            current_speaker_label.configure(text=name)
            del revert_state['speaker']
    if revert_state.get('opened_big_picture'):
        run_steam_step(backend.close_bigPicture, "Big Picture couldn't be closed because a tool to talk to Steam is missing.", problems)
        del revert_state['opened_big_picture'] # Don't keep retrying: Steam may have been closed by hand
    elif 'big_picture_display' in revert_state:
        try:
            backend.move_big_picture(revert_state['big_picture_display'])
        except Exception as error:
            problems.append(f"Big Picture couldn't be moved back to its screen: {error}")
        del revert_state['big_picture_display'] # Don't keep retrying: it may have been closed or moved by hand

    update_revert_button() # Anything that failed stays saved, so Revert can be tried again
    report_problems("Couldn't revert everything", problems)

# Revert memory (kept only while the app is open; closing the app forgets it):
def read_current(get_function):
    """Asks the system what it is using right now; returns None if it can't tell"""
    try:
        return get_function()
    except Exception:
        return None

def remember_for_revert(kind, before, after):
    """Saves the setup from before the FIRST Apply only, so several Applies in a row still revert to the original setup"""
    if kind in revert_state or before is None or before == after:
        return # Already saved, unknown, or nothing actually changed
    revert_state[kind] = before

def friendly_name(device_map, device_id):
    """Turns a device ID back into the name shown in the dropdown (or the ID itself if it isn't in the list)"""
    return next((name for name, value in device_map.items() if value == device_id), device_id)

def update_revert_button():
    """Revert is only clickable when there's something to undo"""
    color = COLORS['text_muted'] if revert_state else COLORS['text_dim']
    revert_btn.configure(
        state='normal' if revert_state else 'disabled',
        image=load_icon('revert', 18, color)
    )

# Error handling for Apply/Revert:
def switch_device(kind, friendly_name, set_function, device_id, problems):
    """Runs one switch (display or audio). Returns True if it worked, otherwise adds a plain-language reason to `problems`"""
    try:
        set_function(device_id)
        return True
    except backend.DeviceUnavailableError:
        problems.append(
            f'The {kind} "{friendly_name}" is no longer available. '
            'It may have been unplugged, turned off or renamed. Reopen Console Mode to refresh the list.'
        )
    except FileNotFoundError as error:
        missing = os.path.basename(error.filename or str(error))
        problems.append(f"The {kind} couldn't be switched because {missing} is missing. Reopen Console Mode to see how to install it.")
    except subprocess.CalledProcessError as error:
        details = (error.stderr or '').strip() if isinstance(error.stderr, str) else ''
        problems.append(f"The {kind} couldn't be switched (the system command failed{': ' + details if details else ''}).")
    except Exception as error: # Anything unexpected still gets a popup instead of a silent failure
        problems.append(f"The {kind} couldn't be switched: {error}")
    return False

def run_steam_step(step, message_if_missing, problems):
    """Runs a Steam action; a missing Steam only adds a warning, it never blocks the display/audio switch. Returns True if it ran"""
    try:
        step()
        return True
    except FileNotFoundError:
        problems.append(message_if_missing)
        return False

def report_problems(title, problems):
    """Shows every problem from Apply/Revert in one popup (nothing happens if the list is empty)"""
    if problems:
        show_error_window('\n\n'.join(problems), title=title, parent=app)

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

def fit_window_to_content():
    """Makes the window exactly as tall as its content, so adding rows (e.g. a microphone) just makes it taller"""
    app.update_idletasks()
    scaling = ctk.ScalingTracker.get_window_scaling(app)
    height = round(app.winfo_reqheight() / scaling)
    app.geometry(f'{WINDOW_WIDTH}x{height}')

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
        x = parent.winfo_rootx() + (parent.winfo_width() - window.winfo_width()) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - window.winfo_height()) // 3
        window.geometry(f'+{max(x, 0)}+{max(y, 0)}')
        window.after(10, window.grab_set) # Blocks clicks on the main window while the popup is open
        window.focus_force()
        parent.wait_window(window)

def exit_with_error(message, title="Can't start Console Mode"):
    """Shows `message` in the terminal and in a popup, then closes the app"""
    print(f'{title}\n\n{message}', file=sys.stderr) # Also visible in the terminal, in case no window can open
    try:
        show_error_window(message, title)
    except tk.TclError:
        pass # No screen available (e.g. over SSH), the terminal message is enough
    sys.exit(1)

# System skin:
ctk.set_appearance_mode('dark')
ctk.set_default_color_theme('blue')

# Stop here with a popup if this system isn't supported yet:
if BACKEND_ERROR:
    exit_with_error(BACKEND_ERROR)

# Stop here with a popup if a required tool is missing:
missing_tools = backend.check_dependencies()
if missing_tools:
    exit_with_error(
        'Console Mode needs these tools, but they aren\'t installed:\n\n'
        + '\n\n'.join(f'• {line}' for line in missing_tools)
        + '\n\nInstall them, then open Console Mode again.',
        title='Missing tools'
    )

# Create hardware lists:
try:
    monitors = backend.get_displays()
except Exception as error:
    exit_with_error(f"Console Mode couldn't read your displays.\n\nDetails: {error}")

# Build display options and mappings:
monitor_options = []
display_map = {}
current_display = 'Unknown'

for index, m in enumerate(monitors, start=1):
    display_name = backend.get_display_name(m, index)
    display_label = backend.get_display_label(m, index)
    if display_name == display_label:
        display_entry = f'{display_label} ({m.width}x{m.height})' # No friendly name: e.g. "Display 1 (1920x1080)"
    else:
        display_entry = f'{display_name} [{display_label}] ({m.width}x{m.height})' # e.g. "DELL U2415 [Display 1] (1920x1200)"
    monitor_options.append(display_entry)
    display_map[display_entry] = m.name

    if m.is_primary:
        current_display = display_entry

# Get audio devices:
try:
    speaker_options, speaker_map, current_speaker, _ = backend.get_audio_devices()
except Exception as error:
    exit_with_error(f"Console Mode couldn't read your audio devices.\n\nDetails: {error}")

# Main window:
app = ctk.CTk(fg_color=COLORS['window'])
app.title('Console Mode')
app.resizable(False, False)
set_window_icon(app)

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
revert_state = {} # What Revert will restore, only while the app is open (empty = nothing to undo)
update_revert_button()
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
