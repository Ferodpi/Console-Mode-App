# Third party Libraries (pip installs):
import customtkinter as ctk # Creates GUI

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

# Fonts (they can only be created after the window exists, so create_fonts() fills this in):
FONTS = {}

def create_fonts():
    """Creates the app fonts; call it once, right after the main window exists"""
    FONTS.update({
        'title':      ctk.CTkFont(size=22, weight='bold'),
        'subtitle':   ctk.CTkFont(size=13),
        'section':    ctk.CTkFont(size=11, weight='bold'),
        'caption':    ctk.CTkFont(size=10, weight='bold'),
        'card_title': ctk.CTkFont(size=15, weight='bold'),
        'body':       ctk.CTkFont(size=13),
        'body_bold':  ctk.CTkFont(size=13, weight='bold'),
        'body_italic': ctk.CTkFont(size=13, slant='italic'),
        'small':      ctk.CTkFont(size=12),
        'dot':        ctk.CTkFont(size=9),
        'button':     ctk.CTkFont(size=14, weight='bold'),
    })
