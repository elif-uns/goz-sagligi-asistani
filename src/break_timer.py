class BreakTimer:
    def __init__(self, work_seconds, break_seconds, done_display_seconds=3.0):
        self.work_seconds = work_seconds
        self.break_seconds = break_seconds
        self.done_display_seconds = done_display_seconds
        self.state = "calisma"
        self.screen_time = 0.0
        self.away_time = 0.0
        self.completed_breaks = 0
        self.natural_breaks = 0
        self.interrupted_breaks = 0
        self._last_time = None
        self._done_at = None

    def remaining_work(self):
        return max(0.0, self.work_seconds - self.screen_time)

    def remaining_break(self):
        return max(0.0, self.break_seconds - self.away_time)

    def update(self, looking_away, now):
        dt = 0.0 if self._last_time is None else min(1.0, max(0.0, now - self._last_time))
        self._last_time = now
        previous_away = self.away_time
        self.away_time = self.away_time + dt if looking_away else 0.0

        if self.state == "calisma":
            if not looking_away:
                self.screen_time += dt
            if previous_away < self.break_seconds <= self.away_time:
                self.screen_time = 0.0
                self.natural_breaks += 1
                return "dogal_mola"
            if self.screen_time >= self.work_seconds:
                self.state = "uyari"
                return "uyari"
            return None

        if self.state == "uyari":
            if looking_away:
                self.state = "mola"
                return "mola_basladi"
            return None

        if self.state == "mola":
            if not looking_away:
                self.state = "uyari"
                self.interrupted_breaks += 1
                return "mola_yarida"
            if self.away_time >= self.break_seconds:
                self.state = "tamam"
                self.completed_breaks += 1
                self.screen_time = 0.0
                self._done_at = now
                return "mola_tamam"
            return None

        if self.state == "tamam" and now - self._done_at >= self.done_display_seconds:
            self.state = "calisma"
        return None
