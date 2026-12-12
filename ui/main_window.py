# Third party Libraries (pip installs):
import customtkinter as ctk # Creates GUI

# Local modules:
import backend
from actions import check_big_picture, friendly_name, read_current, remember_for_revert, run_steam_step, switch_device
from settings import CONFIG_DIR, delete_settings, save_settings
from ui.popups import show_error_window
from ui.theme import COLORS, FONTS, create_fonts
from ui.widgets import (
    create_button, create_card, create_device_card, create_option_row,
    create_section_label, fit_window_to_content, load_icon, set_window_icon
)

# Main window:
class MainWindow(ctk.CTk):
    """The Console Mode window: device cards, options, and the Apply/Revert buttons"""

    def __init__(self, monitor_options, display_map, current_display, speaker_options, speaker_map, current_speaker):
        super().__init__(fg_color=COLORS['window'])
        self.title('Console Mode')
        self.resizable(False, False)
        set_window_icon(self)

        # Device lists (dropdown name -> device ID):
        self.monitor_options = monitor_options
        self.display_map = display_map
        self.speaker_options = speaker_options
        self.speaker_map = speaker_map

        # Fonts (they can only be created after the window exists):
        create_fonts()

        content = ctk.CTkFrame(self, fg_color='transparent')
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
        self.current_display_label, self.display_dropdown = create_device_card(content, 'display', 'Display', current_display, monitor_options)
        self.current_speaker_label, self.speaker_dropdown = create_device_card(content, 'speaker', 'Speaker', current_speaker, speaker_options)
        # Microphone support later is one more line (the 'mic' icon is already in assets):
        # self.current_mic_label, self.mic_dropdown = create_device_card(content, 'mic', 'Microphone', current_mic, mic_options)

        self.display_dropdown.set(monitor_options[0])
        self.speaker_dropdown.set(speaker_options[0])

        # Options:
        self.remember_var = ctk.StringVar(value='off')
        self.steam_var = ctk.StringVar(value='off')
        self.remember_var.trace_add('write', self.on_remember_toggled) # Turning it off deletes the saved choices right away

        create_section_label(content, 'OPTIONS', top_padding=12)
        options_card = create_card(content)
        options_card.grid_columnconfigure(0, weight=1)
        create_option_row(options_card, 0, 'Remember choices', 'Load this setup next time you open the app', self.remember_var)
        options_divider = ctk.CTkFrame(options_card, height=2, fg_color=COLORS['card_border'], corner_radius=0)
        options_divider.grid(row=1, column=0, columnspan=2, sticky='ew', padx=18)
        create_option_row(options_card, 2, 'Steam Big Picture', 'Opens Big Picture with Apply, closes it with Revert', self.steam_var)

        # Buttons:
        button_frame = ctk.CTkFrame(content, fg_color='transparent')
        button_frame.pack(fill='x', pady=(14, 0))

        self.revert_btn = create_button(button_frame, 'Revert', 'revert', COLORS['text_muted'], self.revert, width=140)
        self.revert_btn.pack(side='left')
        self.revert_state = {} # What Revert will restore, only while the app is open (empty = nothing to undo)
        self.update_revert_button()
        apply_btn = create_button(button_frame, 'Apply', 'check', COLORS['accent'], self.apply, width=180)
        apply_btn.pack(side='right')

    # Saved settings:
    def load_saved_choices(self, saved):
        """Puts the choices from settings.json (a dictionary) back into the dropdowns and switches"""
        if saved.get('display') in self.monitor_options:
            self.display_dropdown.set(saved['display'])
        if saved.get('speaker') in self.speaker_options:
            self.speaker_dropdown.set(saved['speaker'])

        self.remember_var.set(saved.get('remember', 'off'))
        self.steam_var.set(saved.get('steam', 'off'))

    def fit_to_content(self):
        """Makes the window exactly as tall as its content"""
        fit_window_to_content(self)

    def on_remember_toggled(self, *_):
        """Deletes the saved choices as soon as 'Remember choices' is turned off (saving only happens on Apply)"""
        if self.remember_var.get() == 'off':
            try:
                delete_settings()
            except OSError as error:
                self.report_problems("Couldn't forget your choices", [f"The saved choices couldn't be deleted.\n\nDetails: {error}"])

    # Button functions:
    def apply(self):
        """Applies the selected display and audio settings, saves preferences if requested, and moves or opens Steam Big Picture"""
        problems = []
        try:
            self._apply(problems)
        except Exception as error: # Anything unexpected still gets a popup, and Revert stays usable
            problems.append(f'Something unexpected went wrong: {error}')
        finally:
            self.update_revert_button()
            self.report_problems("Couldn't apply everything", problems)

    def _apply(self, problems):
        """The steps of Apply; every problem is added to `problems` instead of stopping"""
        target_display = self.display_dropdown.get()
        target_speaker = self.speaker_dropdown.get()
        target_display_id = self.display_map[target_display]

        # Read what the system is using right now, before anything changes (this is what Revert will go back to):
        display_before = read_current(backend.get_primary_display)
        speaker_before = read_current(backend.get_default_speaker)
        big_picture, big_picture_screen = check_big_picture()

        display_switched = switch_device('display', target_display, backend.set_display, target_display_id, problems)
        if display_switched:
            self.current_display_label.configure(text=target_display)
            remember_for_revert(self.revert_state, 'display', display_before, target_display_id)
        if switch_device('audio device', target_speaker, backend.set_speaker, self.speaker_map[target_speaker], problems):
            self.current_speaker_label.configure(text=target_speaker)
            remember_for_revert(self.revert_state, 'speaker', speaker_before, self.speaker_map[target_speaker])

        # Remember choices logic:
        if self.remember_var.get() == 'on':
            settings = {
                'display': target_display,
                'speaker': target_speaker,
                'remember': 'on',
                'steam': self.steam_var.get()
            }
            try:
                save_settings(settings)
            except OSError as error:
                problems.append(f"Your choices couldn't be saved to {CONFIG_DIR}. The display and audio were still switched.\n\nDetails: {error}")
        else:
            try:
                delete_settings()
            except OSError as error:
                problems.append(f"The saved choices couldn't be deleted.\n\nDetails: {error}")

        # Big Picture logic:
        big_picture_decided = 'opened_big_picture' in self.revert_state or 'big_picture_display' in self.revert_state # Only the first change decides what Revert does
        if not display_switched:
            # Don't open or move Big Picture onto a screen that couldn't be switched:
            if big_picture == 'open':
                problems.append("Big Picture wasn't moved because the display couldn't be switched.")
            elif self.steam_var.get() == 'on':
                problems.append("Big Picture wasn't opened because the display couldn't be switched.")
        elif big_picture == 'open':
            # Already open: it follows the new screen, whether or not the Steam option is on
            if big_picture_screen != target_display_id:
                try:
                    backend.move_big_picture(target_display_id)
                    if not big_picture_decided:
                        self.revert_state['big_picture_display'] = big_picture_screen # Revert moves it back there
                except Exception as error:
                    problems.append(f"Big Picture couldn't be moved to the new screen: {error}")
        elif self.steam_var.get() == 'on':
            if run_steam_step(backend.launch_steam, "Steam wasn't found, so Big Picture couldn't be opened. Install Steam or turn off the Steam Big Picture option.", problems):
                if big_picture == 'closed' and not big_picture_decided:
                    self.revert_state['opened_big_picture'] = True # Apply opened it: Revert closes it
                # If the check couldn't tell ('unknown'), Big Picture may have been open already, so Revert leaves it alone

    def revert(self):
        """Puts back the display and speaker from before the first Apply. Closes Big Picture if Apply opened it, or moves it back if Apply moved it"""
        problems = []
        try:
            self._revert(problems)
        except Exception as error: # Anything unexpected still gets a popup
            problems.append(f'Something unexpected went wrong: {error}')
        finally:
            self.update_revert_button() # Anything that failed stays saved, so Revert can be tried again
            self.report_problems("Couldn't revert everything", problems)

    def _revert(self, problems):
        """The steps of Revert; every problem is added to `problems` instead of stopping"""
        if 'display' in self.revert_state:
            display_id = self.revert_state['display']
            name = friendly_name(self.display_map, display_id)
            if switch_device('display', name, backend.set_display, display_id, problems):
                self.current_display_label.configure(text=name)
                del self.revert_state['display']
        if 'speaker' in self.revert_state:
            speaker_id = self.revert_state['speaker']
            name = friendly_name(self.speaker_map, speaker_id)
            if switch_device('audio device', name, backend.set_speaker, speaker_id, problems):
                self.current_speaker_label.configure(text=name)
                del self.revert_state['speaker']
        if self.revert_state.get('opened_big_picture'):
            run_steam_step(backend.close_bigPicture, "Big Picture couldn't be closed because a tool to talk to Steam is missing.", problems)
            del self.revert_state['opened_big_picture'] # Don't keep retrying: Steam may have been closed by hand
        elif 'big_picture_display' in self.revert_state:
            try:
                backend.move_big_picture(self.revert_state['big_picture_display'])
            except Exception as error:
                problems.append(f"Big Picture couldn't be moved back to its screen: {error}")
            del self.revert_state['big_picture_display'] # Don't keep retrying: it may have been closed or moved by hand

    def update_revert_button(self):
        """Revert is only clickable when there's something to undo"""
        color = COLORS['text_muted'] if self.revert_state else COLORS['text_dim']
        self.revert_btn.configure(
            state='normal' if self.revert_state else 'disabled',
            image=load_icon('revert', 18, color)
        )

    def report_problems(self, title, problems):
        """Shows every problem from Apply/Revert in one popup (nothing happens if the list is empty)"""
        if problems:
            show_error_window('\n\n'.join(problems), title=title, parent=self)
