# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Edson Angelo Carara
"""Native graphical installer. All I/O runs off the Tk event loop."""

import queue
import threading
import time
import unicodedata
import tkinter as tk
from tkinter import messagebox, ttk
from .desktop_controller import DEFAULT_SERVER
from .desktop_service import DesktopConfiguration
from .desktop_text import TEXT, LANGUAGES, AUTHORIZATION_PROBLEMS, problem_text
from .version import CLIENT_VERSION, build_label, diagnostic_text
from .input_methods import bind_dead_keys
from .schedule import local_timezone
from .disclosure import DISCLOSURE_CATALOG
from .desktop_links import portal_url, pairing_url, request_browser
from .profile_text import uppercase_text
from .plan import parse_mbps, format_mbps
from .desktop_history import HistoryScreen
from .desktop_status import plan_rows, status_state
from .desktop_pages import (
    BACKGROUND,
    PAPER,
    INK,
    MUTED,
    ACCENT,
    WelcomePages,
    ConfigurePages,
    PairPages,
    StatusPages,
    RemovePages,
)

ESCAPE_EVENT = "<Escape>"
CONFIGURE_EVENT = "<Configure>"


class Installer(HistoryScreen, WelcomePages, ConfigurePages, PairPages, StatusPages, RemovePages, tk.Tk):
    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.locale, self.page, self.operation = "pt-BR", "welcome", "install"
        self.history_data = None
        self.history_metric, self.history_days, self.history_delivery = (
            "download",
            7,
            "all",
        )
        self.history_cursor, self.history_stack = None, []
        self.history_tab = 0
        self.form_locale = self.locale
        self.snapshot, self.pairing = {}, None
        self.pairing_state, self.pair_poll = "idle", None
        self.events = queue.Queue()
        self.busy = False
        self.browser_events = queue.Queue()
        self.portal_requests = queue.Queue()
        self.account_pending = False
        self.geometry("1040x820")
        self.minsize(960, 780)
        self.configure(bg=BACKGROUND)
        self.schedule_timezone = local_timezone()
        self.fields = {
            key: tk.StringVar(value=value)
            for key, value in {
                "origin": DEFAULT_SERVER,
                "operator": "",
                "country": "BR",
                "region": "",
                "city": "",
                "contracted_download": "",
                "contracted_upload": "",
            }.items()
        }
        # Preserve spaces/cursor while typing; collapse whitespace on validation.
        for field in ("operator", "country", "region", "city"):
            variable = self.fields[field]
            variable.trace_add(
                "write", lambda *_args, value=variable: self.uppercase_field(value)
            )
        self.access, self.link = tk.StringVar(), tk.StringVar()
        self.contribute, self.purge = (
            tk.BooleanVar(value=False),
            tk.BooleanVar(value=False),
        )
        self.languages = tk.StringVar(value="Português")
        self.style = ttk.Style(self)
        self.style.theme_use("clam")
        self.style.configure("TEntry", padding=8, fieldbackground=PAPER, foreground=INK)
        self.style.configure(
            "TCombobox", padding=7, fieldbackground=PAPER, foreground=INK
        )
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.render()
        self.after(100, self.drain)

    @staticmethod
    def uppercase_field(variable):
        value = variable.get()
        converted = uppercase_text(value)
        if value != converted:
            variable.set(converted)

    def t(self, key):
        return TEXT[self.locale][key]

    def label(
        self,
        parent,
        text,
        *,
        size=12,
        color=INK,
        bold=False,
        width=None,
        background=None,
    ):
        return tk.Label(
            parent,
            text=text,
            fg=color,
            bg=background or parent.cget("bg"),
            font=("Helvetica", size, "bold" if bold else "normal"),
            justify="left",
            anchor="w",
            wraplength=width or 660,
        )

    def button(self, parent, key, command, primary=False):
        return tk.Button(
            parent,
            text=self.t(key),
            command=command,
            bg=ACCENT if primary else PAPER,
            fg=INK,
            activebackground="#b1df47",
            activeforeground=INK,
            relief="flat",
            borderwidth=0,
            padx=18,
            pady=12,
            font=("Helvetica", 12, "bold"),
            cursor="hand2",
            takefocus=True,
        )

    def ask_confirmation(self, title_key, message_key):
        """Own translated buttons; native message boxes follow the OS locale."""
        existing = getattr(self, "confirmation_window", None)
        if existing is not None and existing.winfo_exists():
            existing.lift()
            return False
        window = tk.Toplevel(self)
        self.confirmation_window = window
        window.title(self.t(title_key))
        window.configure(bg=BACKGROUND, padx=24, pady=20)
        window.transient(self)
        window.resizable(False, False)
        answer = False

        def finish(value=False):
            nonlocal answer
            answer = value
            if window.winfo_exists():
                window.destroy()

        window.protocol("WM_DELETE_WINDOW", finish)
        self.label(window, self.t(message_key), size=13, width=460).pack(fill="x")
        actions = tk.Frame(window, bg=BACKGROUND)
        actions.pack(fill="x", pady=(24, 0))
        yes = self.button(actions, "yes", lambda: finish(True), primary=True)
        no = self.button(actions, "no", finish)
        yes.pack(side="left")
        no.pack(side="right")
        no.configure(default="active")
        window.bind(ESCAPE_EVENT, lambda _event: finish())

        def enter(_event):
            finish(window.focus_get() == yes)
            return "break"

        window.bind("<Return>", enter)
        window.update_idletasks()
        width, height = window.winfo_reqwidth(), window.winfo_reqheight()
        x = max(0, self.winfo_rootx() + (self.winfo_width() - width) // 2)
        y = max(0, self.winfo_rooty() + (self.winfo_height() - height) // 2)
        window.geometry(f"+{x}+{y}")
        window.wait_visibility()
        window.grab_set()
        no.focus_set()
        self.wait_window(window)
        return answer

    def status_time(self, value):
        if not isinstance(value, (int, float)) or value <= 0:
            return self.t("not_recorded")
        from datetime import datetime
        from .central_slots import central_zone

        zone = (self.snapshot.get("configuration") or {}).get(
            "timezone", self.schedule_timezone
        )
        try:
            return datetime.fromtimestamp(value, central_zone(zone)).strftime(
                "%Y-%m-%d %H:%M:%S"
            )
        except (ValueError, KeyError, OverflowError, OSError):
            return self.t("not_recorded")

    def render(self):
        for widget in self.winfo_children():
            widget.destroy()
        self.title(self.t("title") + " — " + build_label())
        rail = tk.Frame(self, bg=INK, width=245)
        rail.pack(side="left", fill="y")
        rail.pack_propagate(False)
        self.label(rail, "CARARALAB", color=ACCENT, bold=True, size=13).pack(
            anchor="w", padx=25, pady=(36, 0)
        )
        tk.Label(
            rail,
            text="SPEED\nTESTER",
            fg=PAPER,
            bg=INK,
            font=("Georgia", 30, "bold"),
            justify="left",
            anchor="w",
        ).pack(anchor="w", padx=24, pady=(18, 24))
        self.label(rail, self.t("tagline"), color="#c5d6cf", size=15, width=200).pack(
            anchor="w", padx=25
        )
        tk.Frame(rail, bg="#36504a", height=1).pack(fill="x", padx=25, pady=32)
        self.label(rail, self.t("navigation"), color="#94b6a7", size=9, width=200).pack(
            anchor="w", padx=25
        )
        for number, key in (("01", "install"), ("02", "repair"), ("03", "uninstall")):
            self.label(
                rail, number + "   " + self.t(key), color=PAPER, size=11, width=205
            ).pack(anchor="w", padx=25, pady=(18, 0))
        for key, command in (
            ("status", self.load_status),
            ("history", self.open_history),
        ):
            navigation = self.button(rail, key, command)
            navigation.configure(
                bg=INK,
                fg=ACCENT if self.page == key else PAPER,
                font=("Helvetica", 11, "bold"),
                padx=10,
                pady=9,
            )
            navigation.pack(fill="x", padx=15, pady=(8, 0))
        self.label(
            rail,
            self.t("footer") + "\n" + build_label(),
            color="#94b6a7",
            size=10,
            width=200,
        ).pack(side="bottom", anchor="w", padx=25, pady=25)
        shell = tk.Frame(self, bg=BACKGROUND)
        shell.pack(side="left", fill="both", expand=True, padx=30, pady=24)
        header = tk.Frame(shell, bg=BACKGROUND)
        header.pack(fill="x")
        self.label(header, self.t("language"), size=10, color=MUTED).pack(
            side="right", padx=10
        )
        choice = ttk.Combobox(
            header,
            values=list(LANGUAGES),
            textvariable=self.languages,
            state="readonly",
            width=13,
        )
        choice.pack(side="right")
        choice.bind("<<ComboboxSelected>>", self.change_language)
        banner = "preview" if self.controller.preview else "experimental"
        self.label(shell, self.t(banner), size=10, color="#705016", width=680).pack(
            anchor="w", pady=(18, 0)
        )
        self.content = tk.Frame(shell, bg=BACKGROUND)
        self.content.pack(fill="both", expand=True, pady=(14, 0))
        getattr(self, "page_" + self.page)()
        self.feedback = self.label(
            shell,
            self.t(getattr(self, "busy_key", "busy")) if self.busy else "",
            color=MUTED,
            size=10,
        )
        self.feedback.pack(fill="x", pady=(12, 0))

    def change_language(self, _event=None):
        self.locale = LANGUAGES[self.languages.get()]
        # Translate selected labels instead of silently discarding form choices.
        previous = getattr(self, "form_locale", "pt-BR")
        for variable, choices in (
            (
                self.access,
                (
                    "fiber",
                    "coaxial",
                    "radio",
                    "satellite",
                    "cellular",
                    "dsl",
                    "other",
                    "unknown",
                ),
            ),
            (self.link, ("ethernet", "wifi")),
        ):
            selected = next(
                (key for key in choices if TEXT[previous][key] == variable.get()), None
            )
            variable.set(self.t(selected) if selected else "")
        self.form_locale = self.locale
        self.render()

    def heading(self, title, detail):
        tk.Label(
            self.content,
            text=self.t(title),
            bg=BACKGROUND,
            fg=INK,
            font=("Georgia", 25),
            anchor="w",
            justify="left",
            wraplength=670,
        ).pack(fill="x", pady=(0, 14))
        description = self.t(detail)
        if self.page == "status":
            description += "\n" + self.t("version_label") + ": " + build_label()
        self.label(
            self.content,
            description,
            color=MUTED,
            width=620 if self.page == "status" else 670,
        ).pack(fill="x", pady=(0, 22))

    def show(self, page):
        self.page = page
        self.render()

    def work(self, operation, completed, *, busy_key="busy"):
        if self.busy:
            return
        self.busy = True
        self.busy_key = busy_key
        self.feedback.configure(text=self.t(busy_key))

        def worker():
            try:
                self.events.put((True, operation(), completed))
            except Exception:
                self.events.put((False, None, completed))

        threading.Thread(target=worker, daemon=True).start()

    def _finish_work(self, success, result, completed):
        if success and isinstance(result, dict) and result.get("ok"):
            try:
                completed(result)
            except Exception:
                # A failed UI callback must not kill the event pump forever.
                messagebox.showerror(self.t("title"), self.t("error"), parent=self)
        else:
            if self.page == "pair" and self.pairing_state == "generating":
                self.pairing_state = "failed"
                self.render()
            code = result.get("code") if isinstance(result, dict) else None
            key = self.status_problem(code) or "error"
            messagebox.showerror(
                self.t("title"), problem_text(self.locale, key), parent=self
            )

    def drain(self):
        try:
            success, result, completed = self.events.get_nowait()
        except queue.Empty:
            pass
        else:
            self.busy = False
            self.feedback.configure(text="")
            self._finish_work(success, result, completed)
        try:
            while True:
                origin = self.portal_requests.get_nowait()
                self.account_pending = False
                self.open_url(origin, "/account")
        except queue.Empty:
            pass
        try:
            while True:
                note, opened = self.browser_events.get_nowait()
                if note.winfo_exists():
                    note.configure(
                        text=self.t(
                            "browser_requested" if opened else "browser_unavailable"
                        )
                    )
        except queue.Empty:
            pass
        self.after(100, self.drain)

    def close(self):
        if not self.busy:
            self.destroy()

    def _smoke_dismiss_confirmation(self, popup):
        buttons = [
            widget
            for child in popup.winfo_children()
            for widget in child.winfo_children()
            if isinstance(widget, tk.Button)
        ]
        assert {widget.cget("text") for widget in buttons} == {
            self.t("yes"),
            self.t("no"),
        }
        next(
            widget for widget in buttons if widget.cget("text") == self.t("no")
        ).invoke()

    def _smoke_confirmation(self):
        confirmation_errors = []

        def dismiss_confirmation():
            popup = self.confirmation_window
            if not popup.winfo_viewable():
                self.after(20, dismiss_confirmation)
                return
            try:
                self._smoke_dismiss_confirmation(popup)
            except Exception as exc:
                confirmation_errors.append(exc)
                popup.destroy()

        self.after(20, dismiss_confirmation)
        assert not self.ask_confirmation("enable", "enable_confirm")
        assert not confirmation_errors, confirmation_errors

    def _smoke_configuration(self, locale):
        assert not {"host", "port", "hours"}.intersection(self.fields)
        assert self.t("schedule_short").format(timezone=self.schedule_timezone)
        before = {key: value.get() for key, value in self.fields.items()}
        self.fields["origin"].set("not a valid server address")
        before["origin"] = self.fields["origin"].get()
        self.data_button.invoke()
        self.update()
        assert self.disclosure_window.winfo_exists()
        assert self.disclosure_window.title() == self.t("data")
        original_window = self.disclosure_window
        self.data_button.invoke()
        assert self.disclosure_window is original_window
        body = self.disclosure_text.get("1.0", "end")
        for title, description in DISCLOSURE_CATALOG[locale]["sections"]:
            assert title in body
            assert description in body
        assert self.disclosure_text.cget("state") == "disabled"
        self.disclosure_text.yview_moveto(1)
        self.update()
        assert self.disclosure_text.yview()[1] >= 1.0
        self.disclosure_window.destroy()
        assert {key: value.get() for key, value in self.fields.items()} == before
        self.show_portal_link("https://server.example/data?locale=" + locale)
        self.update()
        for window in self.winfo_children():
            if isinstance(window, tk.Toplevel):
                window.destroy()

    def _smoke_timezone_database(self):
        from zoneinfo import ZoneInfo, reset_tzpath, TZPATH

        paths = TZPATH
        try:
            reset_tzpath(())
            ZoneInfo.clear_cache()
            for zone in ("America/Sao_Paulo", "Europe/Madrid", self.schedule_timezone):
                ZoneInfo(zone)
        finally:
            reset_tzpath(paths)
            ZoneInfo.clear_cache()

    def smoke_test(self):
        # Real Tk widgets and all translations; the controller never touches I/O.
        for locale in TEXT:
            self.locale = locale
            self._smoke_confirmation()
            for page in ("welcome", "configure", "pair", "status", "history", "remove"):
                self.show(page)
                self.update()
                assert self.winfo_exists()
                assert CLIENT_VERSION in self.title()
                if page == "configure":
                    self._smoke_configuration(locale)
        self._smoke_timezone_database()
        import os

        if (
            os.environ.get("GITHUB_ACTIONS") == "true"
            and os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted"
        ):
            from .machine import machine_identity

            first = machine_identity("https://server.example")
            assert first == machine_identity("https://SERVER.example:443/")
            assert (
                first["machine_id"]
                != machine_identity("https://another.example")["machine_id"]
            )
            assert len(first["machine_id"]) == 64
        if self.tk.call("tk", "windowingsystem") == "x11" and os.environ.get(
            "SPEEDTESTER_INPUT_SMOKE"
        ) in {"1", "fallback"}:
            from .input_methods import smoke_dead_keys

            smoke_dead_keys(self)
        self.destroy()

