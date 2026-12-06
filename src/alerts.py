import sys
import threading


def _show_popup(title, message):
    if sys.platform.startswith("win"):
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, message, title, 0x40 | 0x1000 | 0x40000)
    else:
        print(f"[{title}] {message}")


class AlertManager:
    def __init__(self, cooldown_seconds, banner_seconds=6):
        self.cooldown_seconds = cooldown_seconds
        self.banner_seconds = banner_seconds
        self._last_alert = {}
        self._banner_text = None
        self._banner_until = 0.0
        self._popup_open = False

    def trigger(self, key, title, message, banner_text, now):
        last = self._last_alert.get(key)
        if last is not None and now - last < self.cooldown_seconds:
            return False
        self._last_alert[key] = now
        self._banner_text = banner_text
        self._banner_until = now + self.banner_seconds
        if not self._popup_open:
            self._popup_open = True
            threading.Thread(target=self._popup_worker, args=(title, message), daemon=True).start()
        return True

    def _popup_worker(self, title, message):
        try:
            _show_popup(title, message)
        finally:
            self._popup_open = False

    def active_banner(self, now):
        if self._banner_text and now < self._banner_until:
            return self._banner_text
        return None
