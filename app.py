"""SuperCC — wxPython desktop application."""
import json
import os
from pathlib import Path
import queue
import threading
import wx
from engine import evaluate, convert, UNITS, format_number, format_dollars, UnknownVariable
import updater

DEFAULTS = {"degrees": True, "digits": 12, "font_size": 12, "history_limit": 100, "check_updates": True}
DATA_ROOT = Path(os.environ.get("LOCALAPPDATA", str(Path.home())))
DATA = DATA_ROOT / "SuperCC" / "state.json"
LEGACY_DATA = DATA_ROOT / "CalcConvert" / "state.json"
ERRORS = (ValueError, SyntaxError, ArithmeticError, TypeError, RecursionError)


def load_state():
    state = {"settings": DEFAULTS.copy(), "variables": {}, "history": [], "expressions": []}
    try:
        state_file = DATA if DATA.exists() else LEGACY_DATA
        raw = json.loads(state_file.read_text(encoding="utf-8"))
        for key, default in DEFAULTS.items():
            value = raw.get("settings", {}).get(key, default)
            if type(value) is type(default):
                state["settings"][key] = value
        s = state["settings"]
        s["digits"] = min(15, max(3, s["digits"]))
        s["font_size"] = max(10, min(24, s["font_size"]))
        s["history_limit"] = max(10, min(1000, s["history_limit"]))
        from engine import checked
        for name, value in raw.get("variables", {}).items():
            if isinstance(name, str) and name.isidentifier() and not name.startswith("_"):
                try:
                    if isinstance(value, str) and 0 < len(value) <= 500:
                        state["variables"][name] = value
                    else:
                        state["variables"][name] = checked(value)
                except ValueError:
                    pass
        state["history"] = [str(x)[:1000] for x in raw.get("history", [])][-s["history_limit"]:]
        if "expressions" in raw:
            state["expressions"] = [x for x in raw["expressions"] if isinstance(x, str) and len(x) <= 500][-s["history_limit"]:]
        else:
            for entry in state["history"]:
                if " = " not in entry:
                    continue
                expression = entry.rsplit(" = ", 1)[0]
                try:
                    evaluate(expression, state["variables"], s["degrees"])
                except ERRORS:
                    continue
                state["expressions"].append(expression)
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    return state


class MainFrame(wx.Frame):
    def __init__(self):
        super().__init__(None, title="SuperCC", size=(850, 700))
        self.state = load_state()
        self.update_events = queue.Queue()
        self.update_timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self.poll_updates, self.update_timer)
        self.update_busy = False
        self.download_dialog = None
        self.update_cancel = None
        self.closing = False
        self.last = 0
        self.recall_index = None
        self.recall_draft = ""
        self.book = wx.Notebook(self)
        self.make_calculator()
        self.make_converter()
        self.make_history()
        self.make_settings()
        self.CreateStatusBar()
        self.SetStatusText("Alt+1 Calculator, Alt+2 Converter, Alt+3 History, Alt+4 Settings. F1 Help.")
        self.make_menus()
        self.Bind(wx.EVT_CHAR_HOOK, self.keys)
        self.Bind(wx.EVT_CLOSE, self.close)
        self.apply_font()
        self.refresh_history()
        self.refresh_variables()
        self.Centre()
        self.expr.SetFocus()
        if self.state["settings"]["check_updates"]:
            self.startup_check = wx.CallLater(1200, self.check_updates)
        else:
            self.startup_check = None

    def make_menus(self):
        bar = wx.MenuBar()

        def add(menu, label, action):
            item = menu.Append(wx.ID_ANY, label)
            self.Bind(wx.EVT_MENU, lambda e: action(), item)
            return item

        file_menu = wx.Menu()
        add(file_menu, "E&xit\tAlt+F4", self.Close)
        bar.Append(file_menu, "&File")

        edit = wx.Menu()
        add(edit, "Clear input\tShift+Backspace", self.clear_input)
        delete = add(edit, "Delete selected variables", self.delete_selected_variables)
        self.Bind(wx.EVT_UPDATE_UI, lambda e: e.Enable(bool(self.vars.GetSelections()) and bool(self.variable_names)), delete)
        bar.Append(edit, "&Edit")

        view = wx.Menu()
        for index, title in enumerate(("Calculator", "Converter", "History", "Settings")):
            add(view, f"{title}\tAlt+{index+1}", lambda i=index: self.show_page(i))
        bar.Append(view, "&View")

        tools = wx.Menu()
        add(tools, "Swap units", self.swap_from_menu)
        add(tools, "Clear history", self.clear_history)
        add(tools, "Restore default settings", self.default_settings)
        bar.Append(tools, "&Tools")

        help_menu = wx.Menu()
        add(help_menu, "&Guide\tF1", self.help)
        add(help_menu, "What's New", self.whats_new)
        add(help_menu, "Check for updates", lambda: self.check_updates(manual=True))
        add(help_menu, "Third-party notices", self.third_party_notices)
        bar.Append(help_menu, "&Help")
        self.SetMenuBar(bar)

    def show_page(self, index):
        self.book.SetSelection(index)
        if index == 0:
            self.expr.SetFocus()
        elif index == 1:
            self.amount.SetFocus()

    def clear_input(self):
        page = self.book.GetSelection()
        field = self.amount if page == 1 else self.expr
        if page not in (0, 1):
            self.show_page(0)
        field.Clear()
        field.SetFocus()

    def swap_from_menu(self):
        self.show_page(1)
        self.swap()

    def panel(self, title):
        p = wx.ScrolledWindow(self.book)
        p.SetScrollRate(0, 12)
        box = wx.BoxSizer(wx.VERTICAL)
        p.SetSizer(box)
        self.book.AddPage(p, title)
        return p, box

    def label(self, p, box, text):
        label = wx.StaticText(p, label=text)
        box.Add(label, 0, wx.TOP | wx.LEFT | wx.RIGHT, 10)
        return label

    def button(self, p, box, label, action):
        b = wx.Button(p, label=label)
        b.Bind(wx.EVT_BUTTON, lambda e: action())
        box.Add(b, 0, wx.ALL, 5)
        return b

    def make_calculator(self):
        p, box = self.panel("Calculator")
        self.label(p, box, "&Expression (Enter to calculate; use x = 5 to save a variable)")
        self.expr = wx.TextCtrl(p, style=wx.TE_PROCESS_ENTER)
        self.expr.SetName("Expression")
        box.Add(self.expr, 0, wx.EXPAND | wx.ALL, 10)
        self.expr.Bind(wx.EVT_TEXT_ENTER, lambda e: self.calculate())
        self.label(p, box, "Result")
        self.result = wx.TextCtrl(p, style=wx.TE_READONLY | wx.TE_MULTILINE)
        self.result.SetName("Calculation result")
        self.result.Bind(wx.EVT_KEY_DOWN, self.copy_result_key)
        box.Add(self.result, 0, wx.EXPAND | wx.ALL, 10)
        self.label(p, box, "Scientific functions")
        self.functions = wx.ListBox(p, choices=["sqrt", "cbrt", "sin", "cos", "tan",
            "asin", "acos", "atan", "ln", "log", "log2", "exp", "abs", "fact",
            "round", "floor", "ceil", "sinh", "cosh", "tanh"], size=(-1, 100))
        self.functions.SetName("Scientific functions")
        box.Add(self.functions, 0, wx.EXPAND | wx.ALL, 10)
        self.functions.Bind(wx.EVT_LISTBOX_DCLICK, lambda e: self.insert_function())
        self.functions.Bind(wx.EVT_KEY_DOWN, self.function_key)
        self.label(p, box, "Saved variables (Delete removes selected variables)")
        self.vars = wx.ListBox(p, style=wx.LB_EXTENDED)
        self.vars.SetName("Saved variables")
        box.Add(self.vars, 1, wx.EXPAND | wx.ALL, 10)
        self.vars.Bind(wx.EVT_KEY_DOWN, self.variable_key)
        self.variable_names = []
        self.expr.Bind(wx.EVT_TEXT, self.expression_changed)

    def make_converter(self):
        p, box = self.panel("Converter")
        self.label(p, box, "&Category")
        self.category = wx.Choice(p, choices=list(UNITS))
        self.category.SetName("Unit category")
        self.category.SetSelection(0)
        box.Add(self.category, 0, wx.EXPAND | wx.ALL, 10)
        self.label(p, box, "&Value")
        self.amount = wx.TextCtrl(p, value="1", style=wx.TE_PROCESS_ENTER)
        self.amount.SetName("Value to convert")
        box.Add(self.amount, 0, wx.EXPAND | wx.ALL, 10)
        self.amount.Bind(wx.EVT_TEXT_ENTER, lambda e: self.convert_value())
        self.label(p, box, "&From")
        self.source = wx.Choice(p)
        self.source.SetName("From unit")
        box.Add(self.source, 0, wx.EXPAND | wx.ALL, 10)
        self.label(p, box, "&To")
        self.dest = wx.Choice(p)
        self.dest.SetName("To unit")
        box.Add(self.dest, 0, wx.EXPAND | wx.ALL, 10)
        self.label(p, box, "Converted result")
        self.converted = wx.TextCtrl(p, style=wx.TE_READONLY | wx.TE_MULTILINE)
        self.converted.SetName("Converted result")
        self.converted.Bind(wx.EVT_KEY_DOWN, self.copy_result_key)
        box.Add(self.converted, 0, wx.EXPAND | wx.ALL, 10)
        self.category.Bind(wx.EVT_CHOICE, lambda e: self.units_changed())
        self.source.Bind(wx.EVT_CHOICE, lambda e: self.update_destinations())
        self.units_changed()

    def make_history(self):
        p, box = self.panel("History")
        self.label(p, box, "Calculation and conversion history")
        self.history = wx.ListBox(p, style=wx.LB_SINGLE)
        self.history.SetName("History entries")
        box.Add(self.history, 1, wx.EXPAND | wx.ALL, 10)
        self.history.Bind(wx.EVT_LISTBOX_DCLICK, lambda e: self.copy_history())
        self.history.Bind(wx.EVT_KEY_DOWN, self.history_key)

    def make_settings(self):
        p, box = self.panel("Settings")
        self.settings_timer = None
        self.degrees = wx.CheckBox(p, label="Use degrees for trigonometry")
        self.degrees.SetValue(self.state["settings"]["degrees"])
        box.Add(self.degrees, 0, wx.ALL, 10)
        self.spins = {}
        for key, label, low, high in (("digits", "Displayed significant digits", 3, 15),
                                      ("font_size", "Text size in points", 10, 24),
                                      ("history_limit", "Maximum history entries", 10, 1000)):
            self.label(p, box, label)
            spin = wx.SpinCtrl(p, min=low, max=high, initial=self.state["settings"][key])
            spin.SetName(label)
            box.Add(spin, 0, wx.ALL, 10)
            self.spins[key] = spin
        self.label(p, box, "Changes are saved automatically.")
        self.label(p, box, "Use Tools > Restore default settings to reset these options.")
        self.degrees.Bind(wx.EVT_CHECKBOX, self.settings_changed)
        self.update_setting = wx.CheckBox(p, label="Check for updates at startup")
        self.update_setting.SetValue(self.state["settings"]["check_updates"])
        box.Add(self.update_setting, 0, wx.ALL, 10)
        self.update_setting.Bind(wx.EVT_CHECKBOX, self.settings_changed)
        for spin in self.spins.values():
            spin.Bind(wx.EVT_SPINCTRL, self.settings_changed)
            spin.Bind(wx.EVT_TEXT, self.settings_changed)

    def settings_changed(self, event):
        if self.settings_timer:
            self.settings_timer.Stop()
        self.settings_timer = wx.CallLater(400, self.save_settings)
        event.Skip()

    def apply_font(self):
        size = self.state["settings"]["font_size"]
        def apply(w):
            if isinstance(w, wx.Window):
                font = w.GetFont()
                font.SetPointSize(size)
                w.SetFont(font)
                for child in w.GetChildren():
                    apply(child)
        apply(self.book)
        for page in (self.book.GetPage(i) for i in range(self.book.GetPageCount())):
            page.Layout()
            page.FitInside()
        self.Layout()

    def save(self):
        self.state["history"] = self.state["history"][-self.state["settings"]["history_limit"]:]
        self.state["expressions"] = self.state.get("expressions", [])[-self.state["settings"]["history_limit"]:]
        try:
            DATA.parent.mkdir(parents=True, exist_ok=True)
            tmp = DATA.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.state, indent=2), encoding="utf-8")
            tmp.replace(DATA)
        except OSError as exc:
            self.SetStatusText("Could not save settings or history: " + str(exc))

    def fmt(self, value):
        return format_number(value, self.state["settings"]["digits"])

    def fmt_expression(self, value, expression):
        if "$" in expression:
            return format_dollars(value, self.state["settings"]["digits"])
        return self.fmt(value)

    def calculate(self):
        expression = self.expr.GetValue().strip()
        try:
            names = dict(self.state["variables"], ans=self.last)
            value, name = evaluate(expression, names, self.state["settings"]["degrees"])
            if name:
                formula = expression.split("=", 1)[1].strip()
                candidate = dict(names)
                candidate[name] = formula
                if not formula.startswith(("*", "/")):
                    try:
                        evaluate(name, candidate, self.state["settings"]["degrees"])
                    except UnknownVariable:
                        pass
                self.state["variables"][name] = formula
            if not isinstance(value, str):
                self.last = value
            display = "Saved " + name + " = " + value if isinstance(value, str) else self.fmt_expression(value, expression)
            self.result.SetValue(display)
            expressions = self.state.setdefault("expressions", [])
            if expression and (not expressions or expressions[-1] != expression):
                expressions.append(expression)
            self.recall_index = None
            self.record(expression + " = " + display)
            self.refresh_variables()
            self.SetStatusText("Calculation complete.")
        except ERRORS as exc:
            self.result.SetValue("Error: " + (str(exc) or "Invalid expression"))
            self.SetStatusText("Calculation failed. Check the expression.")
        self.result.SetFocus()

    def insert_function(self):
        name = self.functions.GetStringSelection()
        if name:
            self.insert(name + "(", ")")

    def function_key(self, event):
        if event.GetKeyCode() == wx.WXK_SPACE:
            self.insert_function()
        else:
            event.Skip()

    def variable_key(self, event):
        if event.GetKeyCode() == wx.WXK_DELETE:
            self.delete_selected_variables()
        else:
            event.Skip()

    def delete_selected_variables(self):
        indices = list(self.vars.GetSelections())
        names = [self.variable_names[i] for i in indices if i < len(self.variable_names)]
        if not names:
            return
        for name in names:
            del self.state["variables"][name]
        self.save()
        self.refresh_variables()
        if self.variable_names:
            self.vars.SetSelection(min(indices[0], len(self.variable_names) - 1))
        self.SetStatusText(f"Deleted {len(names)} variable(s).")

    def expression_changed(self, event):
        self.recall_index = None
        event.Skip()

    def recall(self, direction):
        entries = self.state.get("expressions", [])
        if not entries:
            return
        if self.recall_index is None:
            if direction > 0:
                return
            self.recall_draft = self.expr.GetValue()
            self.recall_index = len(entries) - 1
        else:
            self.recall_index = max(0, self.recall_index + direction)
        if self.recall_index >= len(entries):
            self.expr.ChangeValue(self.recall_draft)
            self.recall_index = None
        else:
            self.expr.ChangeValue(entries[self.recall_index])
        self.expr.SetFocus()
        self.expr.SetInsertionPointEnd()

    def insert(self, before, after):
        start, end = self.expr.GetSelection()
        selected = self.expr.GetRange(start, end)
        self.expr.Replace(start, end, before + selected + after)
        self.expr.SetInsertionPoint(start + len(before) + len(selected))
        self.expr.SetFocus()

    def units_changed(self):
        units = list(UNITS[self.category.GetStringSelection()])
        self.source.SetItems(units)
        self.source.SetSelection(0)
        self.update_destinations()
        self.converted.Clear()

    def update_destinations(self, preferred=None):
        source = self.source.GetStringSelection()
        preferred = preferred or self.dest.GetStringSelection()
        units = [unit for unit in UNITS[self.category.GetStringSelection()] if unit != source]
        self.dest.SetItems(units)
        if preferred in units:
            self.dest.SetStringSelection(preferred)
        elif units:
            self.dest.SetSelection(0)
        self.converted.Clear()

    def swap(self):
        a, b = self.source.GetStringSelection(), self.dest.GetStringSelection()
        self.source.SetStringSelection(b)
        self.update_destinations(a)
        self.convert_value()

    def convert_value(self):
        try:
            expression = self.amount.GetValue()
            value, assignment = evaluate(expression, dict(self.state["variables"], ans=self.last),
                                         self.state["settings"]["degrees"])
            if assignment:
                raise ValueError("Assignments belong in Calculator.")
            cat, src, dst = (x.GetStringSelection() for x in (self.category, self.source, self.dest))
            result = convert(value, cat, src, dst)
            self.converted.SetValue(self.fmt_expression(result, expression) + " " + dst)
            self.record(self.fmt_expression(value, expression) + " " + src + " = " + self.fmt_expression(result, expression) + " " + dst)
            self.SetStatusText("Conversion complete.")
        except ERRORS as exc:
            self.converted.SetValue("Error: " + (str(exc) or "Invalid value"))
        self.converted.SetFocus()

    def record(self, entry):
        self.state["history"].append(entry)
        self.save()
        self.refresh_history()

    def refresh_history(self):
        self.history.SetItems(list(reversed(self.state["history"])))

    def refresh_variables(self):
        self.variable_names = sorted(self.state["variables"])
        items = [name + " = " + (value if isinstance(value, str) else self.fmt(value))
                            for name in self.variable_names
                            for value in [self.state["variables"][name]]]
        self.vars.SetItems(items or ["No variables"])

    def copy(self, value):
        if value and wx.TheClipboard.Open():
            try:
                wx.TheClipboard.SetData(wx.TextDataObject(value))
            finally:
                wx.TheClipboard.Close()
            self.SetStatusText("Copied to clipboard.")

    def copy_result_key(self, event):
        if event.ControlDown() and event.GetKeyCode() == ord("C"):
            self.copy(event.GetEventObject().GetValue())
        else:
            event.Skip()

    def history_key(self, event):
        if event.ControlDown() and event.GetKeyCode() == ord("C"):
            self.copy_history()
        else:
            event.Skip()

    def copy_history(self):
        if self.history.GetSelection() != wx.NOT_FOUND:
            self.copy(self.history.GetStringSelection())

    def clear_history(self):
        if wx.MessageBox("Clear all history?", "Clear history", wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION) == wx.YES:
            self.state["history"].clear()
            self.state["expressions"] = []
            self.recall_index = None
            self.save()
            self.refresh_history()

    def clear_variables(self):
        if wx.MessageBox("Clear all saved variables?", "Clear variables", wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION) == wx.YES:
            self.state["variables"].clear()
            self.save()
            self.refresh_variables()

    def save_settings(self):
        self.state["settings"] = {"degrees": self.degrees.GetValue(),
                                  "check_updates": self.update_setting.GetValue(),
                                  **{k: v.GetValue() for k, v in self.spins.items()}}
        self.save()
        self.apply_font()
        self.refresh_variables()
        self.SetStatusText("Settings saved.")

    def default_settings(self):
        if self.settings_timer:
            self.settings_timer.Stop()
        self.degrees.SetValue(DEFAULTS["degrees"])
        self.update_setting.SetValue(DEFAULTS["check_updates"])
        for k, v in self.spins.items():
            v.SetValue(DEFAULTS[k])
        self.save_settings()

    def keys(self, event):
        key = event.GetKeyCode()
        char = event.GetUnicodeKey()
        if key == ord("=") and event.ShiftDown():
            char = ord("+")
        if event.AltDown() and key in (ord("1"), ord("2"), ord("3"), ord("4")):
            self.book.SetSelection(key - ord("1"))
            if key == ord("1"):
                self.expr.SetFocus()
            elif key == ord("2"):
                self.amount.SetFocus()
            return
        if key == wx.WXK_F1:
            self.help()
            return
        if event.ControlDown() and key == ord("L"):
            self.book.SetSelection(0)
            self.expr.SetFocus()
            self.expr.SelectAll()
            return
        page = self.book.GetSelection()
        focus = wx.Window.FindFocus()
        if page in (0, 1) and event.ShiftDown() and key == wx.WXK_BACK:
            self.clear_input()
            return
        if page == 0 and focus in (self.expr, self.result) and key in (wx.WXK_UP, wx.WXK_DOWN):
            self.recall(-1 if key == wx.WXK_UP else 1)
            return
        if page not in (0, 1) and not event.ControlDown() and not event.AltDown():
            if (char != wx.WXK_NONE and 32 < char <= 0x10ffff and chr(char).isprintable()
                    and not isinstance(focus, (wx.TextCtrl, wx.SpinCtrl, wx.ComboBox))):
                self.book.SetSelection(0)
                self.expr.SetFocus()
                self.expr.WriteText(chr(char))
                return
        if page in (0, 1) and not event.ControlDown() and not event.AltDown():
            field = self.expr if page == 0 else self.amount
            if key in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
                (self.calculate if page == 0 else self.convert_value)()
                return
            if (char != wx.WXK_NONE and 32 <= char <= 0x10ffff and chr(char).isprintable()
                    and focus != field and not isinstance(focus, (wx.ComboBox, wx.SpinCtrl))):
                # Leave Space available for activating focused buttons and choices.
                if chr(char) == " " and isinstance(focus, (wx.Button, wx.Choice, wx.ListBox)):
                    event.Skip()
                    return
                field.SetFocus()
                field.WriteText(chr(char))
                return
        event.Skip()

    def check_updates(self, manual=False):
        if self.closing:
            return
        if self.update_busy:
            if manual:
                self.SetStatusText("An update operation is already running.")
            return
        self.update_busy = True
        self.update_timer.Start(150)
        if manual:
            self.SetStatusText("Checking for updates…")

        def worker():
            try:
                self.update_events.put(("check", manual, updater.latest_release(), None))
            except Exception as exc:
                self.update_events.put(("check", manual, None, str(exc)))
        threading.Thread(target=worker, daemon=True).start()

    def offer_update(self, release):
        dialog = wx.Dialog(self, title="SuperCC update available", size=(560, 400),
                           style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        box = wx.BoxSizer(wx.VERTICAL)
        label = wx.StaticText(dialog, label="SuperCC " + release["tag"] + " is available.")
        box.Add(label, 0, wx.ALL, 12)
        notes = wx.TextCtrl(dialog, value=release["notes"] or "No release notes provided.",
                            style=wx.TE_MULTILINE | wx.TE_READONLY)
        notes.SetName("Release notes")
        box.Add(notes, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 12)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        download = wx.Button(dialog, wx.ID_OK, "Download installer")
        download.Enable(bool(release["url"]))
        later = wx.Button(dialog, wx.ID_CANCEL, "Later")
        buttons.Add(download, 0, wx.RIGHT, 8)
        buttons.Add(later)
        box.Add(buttons, 0, wx.ALIGN_RIGHT | wx.ALL, 12)
        dialog.SetSizer(box)
        answer = dialog.ShowModal()
        dialog.Destroy()
        if answer == wx.ID_OK and release["url"]:
            self.download_update(release)

    def download_update(self, release):
        self.update_busy = True
        self.update_cancel = threading.Event()
        cancel = self.update_cancel
        self.download_percent = 0
        self.download_dialog = wx.ProgressDialog(
            "Downloading SuperCC", "Starting download…", maximum=100, parent=self,
            style=wx.PD_APP_MODAL | wx.PD_CAN_ABORT | wx.PD_ELAPSED_TIME)
        self.update_timer.Start(150)

        def worker():
            try:
                path = updater.download_installer(
                    release, DATA_ROOT / "SuperCC" / "Updates", cancel,
                    lambda count, total: self.update_events.put(("progress", count, total)))
                self.update_events.put(("download", path, None))
            except Exception as exc:
                self.update_events.put(("download", None, str(exc)))
        threading.Thread(target=worker, daemon=True).start()

    def poll_updates(self, event):
        while True:
            try:
                item = self.update_events.get_nowait()
            except queue.Empty:
                break
            if item[0] == "check":
                _, manual, release, error = item
                self.update_busy = False
                self.update_timer.Stop()
                if self.closing:
                    return
                if error:
                    self.SetStatusText("Update check unavailable.")
                    if manual:
                        wx.MessageBox("Could not check for updates.\n" + error, "Updates",
                                      wx.OK | wx.ICON_WARNING, self)
                elif release["version"] > updater.version_parts(updater.VERSION):
                    self.offer_update(release)
                elif manual:
                    wx.MessageBox("SuperCC is up to date.", "Updates", wx.OK | wx.ICON_INFORMATION, self)
            elif item[0] == "progress":
                _, count, total = item
                self.download_percent = min(99, int(count * 100 / total)) if total else 0
            elif item[0] == "download":
                _, path, error = item
                cancelled = self.update_cancel.is_set()
                self.download_dialog.Destroy()
                self.download_dialog = None
                self.update_busy = False
                self.update_timer.Stop()
                if self.closing:
                    return
                if error:
                    if not cancelled:
                        wx.MessageBox("Download failed.\n" + error, "Updates", wx.OK | wx.ICON_WARNING, self)
                elif path and not cancelled:
                    answer = wx.MessageBox(
                        "The installer has downloaded. Launch it now? SuperCC will close.",
                        "Update ready", wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION, self)
                    if answer == wx.YES:
                        try:
                            os.startfile(str(path))
                        except OSError as exc:
                            wx.MessageBox("Could not launch installer.\n" + str(exc), "Updates",
                                          wx.OK | wx.ICON_WARNING, self)
                        else:
                            self.Close()
                    else:
                        self.SetStatusText("Installer saved to " + str(path))
                return
        if self.download_dialog and self.update_cancel and not self.update_cancel.is_set():
            keep_going, _ = self.download_dialog.Update(self.download_percent, "Downloading installer…")
            if not keep_going:
                self.update_cancel.set()

    def third_party_notices(self):
        root = Path(__file__).parent
        files = [root / "THIRD_PARTY_NOTICES.md"] + sorted((root / "licenses").glob("*.txt"))
        dialog = wx.Dialog(self, title="Third-party notices", size=(820, 600),
                           style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        box = wx.BoxSizer(wx.VERTICAL)
        body = wx.BoxSizer(wx.HORIZONTAL)
        topics = wx.ListBox(dialog, choices=[p.name for p in files], size=(180, -1))
        topics.SetName("License documents")
        text = wx.TextCtrl(dialog, style=wx.TE_MULTILINE | wx.TE_READONLY)
        text.SetName("License text")
        body.Add(topics, 0, wx.EXPAND | wx.RIGHT, 10)
        body.Add(text, 1, wx.EXPAND)
        box.Add(body, 1, wx.EXPAND | wx.ALL, 10)

        def show(event=None):
            index = topics.GetSelection()
            if index != wx.NOT_FOUND:
                try:
                    text.SetValue(files[index].read_text(encoding="utf-8-sig"))
                except OSError as exc:
                    text.SetValue("Could not read notice: " + str(exc))
                text.SetInsertionPoint(0)

        topics.Bind(wx.EVT_LISTBOX, show)
        topics.SetSelection(0)
        show()
        close = wx.Button(dialog, wx.ID_CLOSE)
        close.Bind(wx.EVT_BUTTON, lambda e: dialog.EndModal(wx.ID_CLOSE))
        box.Add(close, 0, wx.ALIGN_RIGHT | wx.ALL, 10)
        dialog.SetSizer(box)
        topics.SetFocus()
        dialog.ShowModal()
        dialog.Destroy()

    def help(self, event=None):
        try:
            guide = Path(__file__).with_name("DOCS.md").read_text(encoding="utf-8")
        except OSError as exc:
            wx.MessageBox("Could not open DOCS.md: " + str(exc), "Help", wx.OK | wx.ICON_ERROR, self)
            return
        sections = []
        for line in guide.splitlines():
            if line.startswith("## "):
                sections.append((line[3:].strip(), []))
            elif sections:
                sections[-1][1].append(line)
        if not sections:
            wx.MessageBox("The guide has no topics.", "Help", wx.OK | wx.ICON_INFORMATION, self)
            return
        dialog = wx.Dialog(self, title="SuperCC guide", size=(850, 620),
                           style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        box = wx.BoxSizer(wx.VERTICAL)
        body = wx.BoxSizer(wx.HORIZONTAL)
        topics = wx.ListBox(dialog, choices=[title for title, _ in sections], size=(180, -1))
        topics.SetName("Guide topics")
        body.Add(topics, 0, wx.EXPAND | wx.RIGHT, 10)
        text = wx.TextCtrl(dialog, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2)
        text.SetName("Guide topic")
        body.Add(text, 1, wx.EXPAND)
        box.Add(body, 1, wx.EXPAND | wx.ALL, 10)

        def show_topic(event=None):
            index = topics.GetSelection()
            if index == wx.NOT_FOUND:
                return
            title, lines = sections[index]
            text.SetValue("")
            heading = text.GetFont()
            heading.SetPointSize(self.state["settings"]["font_size"] + 3)
            heading.SetWeight(wx.FONTWEIGHT_BOLD)
            text.SetDefaultStyle(wx.TextAttr(wx.NullColour, wx.NullColour, heading))
            text.AppendText(title + "\n\n")
            normal = dialog.GetFont()
            normal.SetPointSize(self.state["settings"]["font_size"])
            text.SetDefaultStyle(wx.TextAttr(wx.NullColour, wx.NullColour, normal))
            for line in lines:
                if line.startswith("    "):
                    mono = wx.Font(normal.GetPointSize(), wx.FONTFAMILY_TELETYPE,
                                   wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL)
                    text.SetDefaultStyle(wx.TextAttr(wx.NullColour, wx.NullColour, mono))
                    text.AppendText(line[4:].replace("`", "") + "\n")
                else:
                    text.SetDefaultStyle(wx.TextAttr(wx.NullColour, wx.NullColour, normal))
                    text.AppendText(line.replace("`", "") + "\n")
            text.SetInsertionPoint(0)

        topics.Bind(wx.EVT_LISTBOX, show_topic)
        topics.SetSelection(0)
        show_topic()
        close = wx.Button(dialog, wx.ID_CLOSE)
        close.Bind(wx.EVT_BUTTON, lambda e: dialog.EndModal(wx.ID_CLOSE))
        box.Add(close, 0, wx.ALIGN_RIGHT | wx.ALL, 10)
        dialog.SetSizer(box)
        topics.SetFocus()
        dialog.ShowModal()
        dialog.Destroy()

    def whats_new(self):
        try:
            notes = Path(__file__).with_name("CHANGELOG.md").read_text(encoding="utf-8")
        except OSError as exc:
            wx.MessageBox("Could not open CHANGELOG.md: " + str(exc), "What's New",
                          wx.OK | wx.ICON_ERROR, self)
            return
        dialog = wx.Dialog(self, title="What's New in SuperCC", size=(620, 440),
                           style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        box = wx.BoxSizer(wx.VERTICAL)
        text = wx.TextCtrl(dialog, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2)
        text.SetName("What's New")
        normal = dialog.GetFont()
        normal.SetPointSize(self.state["settings"]["font_size"])
        for line in notes.splitlines():
            heading = len(line) - len(line.lstrip("#"))
            if heading and line[heading:heading+1] == " ":
                font = wx.Font(normal)
                font.SetPointSize(normal.GetPointSize() + max(1, 5 - heading))
                font.SetWeight(wx.FONTWEIGHT_BOLD)
                content = line[heading:].strip()
            else:
                font, content = normal, line
            text.SetDefaultStyle(wx.TextAttr(wx.NullColour, wx.NullColour, font))
            text.AppendText(content + "\n")
        text.SetInsertionPoint(0)
        box.Add(text, 1, wx.EXPAND | wx.ALL, 10)
        close = wx.Button(dialog, wx.ID_CLOSE)
        close.Bind(wx.EVT_BUTTON, lambda e: dialog.EndModal(wx.ID_CLOSE))
        box.Add(close, 0, wx.ALIGN_RIGHT | wx.ALL, 10)
        dialog.SetSizer(box)
        text.SetFocus()
        dialog.ShowModal()
        dialog.Destroy()

    def close(self, event):
        if self.download_dialog and event.CanVeto():
            self.update_cancel.set()
            event.Veto()
            return
        self.closing = True
        self.update_timer.Stop()
        if self.update_cancel:
            self.update_cancel.set()
        if self.startup_check:
            self.startup_check.Stop()
        if self.settings_timer and self.settings_timer.IsRunning():
            self.settings_timer.Stop()
            self.save_settings()
        self.save()
        event.Skip()


if __name__ == "__main__":
    app = wx.App(False)
    frame = MainFrame()
    frame.Show()
    app.MainLoop()
