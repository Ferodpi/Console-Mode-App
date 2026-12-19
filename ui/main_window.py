# Third party Libraries (pip installs):
import customtkinter as ctk # Creates GUI

# Local modules:
import backend
from actions import check_big_picture, friendly_name, read_current, remember_for_revert, run_steam_step, scan_devices, switch_device
from settings import CONFIG_DIR, delete_settings, save_settings
from ui.popups import show_error_window, show_toast
from ui.theme import COLORS, FONTS, create_fonts
from ui.widgets import (
    create_button, create_card, create_device_card, create_option_row,
    create_section_label, fit_window_to_content, load_icon, set_window_icon
)

# First option of every device dropdown: Apply leaves that device as it is (the default when nothing is saved):
KEEP_CURRENT = 'Keep current'

# Main window:
class MainWindow(ctk.CTk):
    """The Console Mode window: device cards, options, and the Apply/Revert buttons"""

    def __init__(self, monitor_options, display_map, current_display, speaker_options, speaker_map, current_speaker):
        super().__init__(fg_color=COLORS['window'])
        self.title('Console Mode App')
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
        self.refresh_btn = create_button(header, 'Refresh devices', 'refresh', COLORS['text_muted'], self.refresh_devices, width=180) # Rescans screens and speakers (e.g. after plugging in a TV)
        self.refresh_btn.pack(side='right')

        # Devices (current output + target selector for each one):
        create_section_label(content, 'DEVICES', top_padding=24)
        self.current_display_label, self.display_dropdown = create_device_card(content, 'display', 'Display', current_display, [KEEP_CURRENT] + monitor_options)
        self.current_speaker_label, self.speaker_dropdown = create_device_card(content, 'speaker', 'Speaker', current_speaker, [KEEP_CURRENT] + speaker_options)
        # Microphone support later is one more line (the 'mic' icon is already in assets):
        # self.current_mic_label, self.mic_dropdown = create_device_card(content, 'mic', 'Microphone', current_mic, [KEEP_CURRENT] + mic_options)

        for dropdown in (self.display_dropdown, self.speaker_dropdown):
            dropdown.configure(command=lambda _choice, dropdown=dropdown: self.style_dropdown(dropdown)) # Restyles it when the user picks something
            self.set_dropdown(dropdown, KEEP_CURRENT)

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
        create_option_row(options_card, 2, 'Steam Big Picture', "Opens Big Picture on the target screen, or moves it there if it's already open", self.steam_var)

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
        if saved.get('display') in self.monitor_options + [KEEP_CURRENT]:
            self.set_dropdown(self.display_dropdown, saved['display'])
        if saved.get('speaker') in self.speaker_options + [KEEP_CURRENT]:
            self.set_dropdown(self.speaker_dropdown, saved['speaker'])

        self.remember_var.set(saved.get('remember', 'off'))
        self.steam_var.set(saved.get('steam', 'off'))

    # Device dropdowns:
    def set_dropdown(self, dropdown, choice):
        """Selects `choice` in a device dropdown from code (set() alone doesn't restyle it)"""
        dropdown.set(choice)
        self.style_dropdown(dropdown)

    def style_dropdown(self, dropdown):
        """Shows Keep current in grey italics so it doesn't look like a device name; real devices stay white"""
        if dropdown.get() == KEEP_CURRENT:
            dropdown.configure(text_color=COLORS['text_muted'], font=FONTS['body_italic'])
        else:
            dropdown.configure(text_color=COLORS['text'], font=FONTS['body'])

    def refresh_devices(self):
        """Rescans screens and speakers and rebuilds both dropdowns; a pick that's no longer connected goes back to Keep current"""
        try:
            monitor_options, display_map, current_display, speaker_options, speaker_map, current_speaker = scan_devices()
        except RuntimeError as error:
            self.report_problems("Couldn't refresh the devices", [f'{error}\n\nThe lists were left as they were.'])
            return

        # Picks are matched by device ID, not by name ("Display 2" can become "Display 1" when a screen is unplugged):
        for dropdown, old_map, new_map, new_options in (
            (self.display_dropdown, self.display_map, display_map, monitor_options),
            (self.speaker_dropdown, self.speaker_map, speaker_map, speaker_options)
        ):
            picked_id = old_map.get(dropdown.get()) # None when Keep current is selected
            dropdown.configure(values=[KEEP_CURRENT] + new_options)
            self.set_dropdown(dropdown, friendly_name(new_map, picked_id) if picked_id in new_map.values() else KEEP_CURRENT)

        # Feedback under the button (counted by device ID, screens and speakers together):
        old_ids = set(self.display_map.values()) | set(self.speaker_map.values())
        new_ids = set(display_map.values()) | set(speaker_map.values())
        show_toast(self.refresh_btn, f'Devices refreshed\n{len(new_ids - old_ids)} added, {len(old_ids - new_ids)} removed')

        self.monitor_options, self.display_map = monitor_options, display_map
        self.speaker_options, self.speaker_map = speaker_options, speaker_map
        self.current_display_label.configure(text=current_display)
        self.current_speaker_label.configure(text=current_speaker)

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
        big_picture, big_picture_screen = check_big_picture() # Read before anything changes

        display_result, target_display_id = self.apply_device('display', 'display', self.display_dropdown, self.display_map, backend.get_primary_display, backend.set_display, self.current_display_label, problems)
        self.apply_device('speaker', 'audio device', self.speaker_dropdown, self.speaker_map, backend.get_default_speaker, backend.set_speaker, self.current_speaker_label, problems)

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
        if self.steam_var.get() == 'off':
            pass # Option off: Big Picture is left alone, open or not
        elif display_result == 'failed':
            # Don't open or move Big Picture onto a screen that couldn't be switched:
            if big_picture == 'open':
                problems.append("Big Picture wasn't moved because the display couldn't be switched.")
            else:
                problems.append("Big Picture wasn't opened because the display couldn't be switched.")
        elif big_picture == 'open':
            # Already open: it follows the new screen (Keep current leaves it where it is)
            if display_result == 'switched' and big_picture_screen != target_display_id:
                try:
                    backend.move_big_picture(target_display_id, wait_for_primary=True) # The target just became primary: wait for the layout to settle (Windows)
                    if not big_picture_decided:
                        self.revert_state['big_picture_display'] = big_picture_screen # Revert moves it back there
                except Exception as error:
                    problems.append(f"Big Picture couldn't be moved to the new screen: {error}")
        else:
            # With Keep current it opens on the screen that's in use right now:
            if run_steam_step(backend.launch_steam, "Steam wasn't found, so Big Picture couldn't be opened. Install Steam or turn off the Steam Big Picture option.", problems):
                if big_picture == 'closed' and not big_picture_decided:
                    self.revert_state['opened_big_picture'] = True # Apply opened it: Revert closes it
                # If the check couldn't tell ('unknown'), Big Picture may have been open already, so Revert leaves it alone

    def apply_device(self, revert_key, kind, dropdown, device_map, get_function, set_function, current_label, problems):
        """Switches one device (display, speaker, later microphone) to its dropdown choice. Returns (result, device ID): result is 'kept', 'switched' or 'failed'"""
        target = dropdown.get()
        if target == KEEP_CURRENT:
            return 'kept', None
        target_id = device_map[target]
        before = read_current(get_function) # What Revert will go back to, read before the switch
        if not switch_device(kind, target, set_function, target_id, problems):
            return 'failed', target_id
        current_label.configure(text=target)
        remember_for_revert(self.revert_state, revert_key, before, target_id)
        return 'switched', target_id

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
