"""Common visual confirmation rules for item icons and first-person game views."""


MATCH_GRACE_SECONDS = 1.


class StableMatch:
    """Accept two consecutive observations and tolerate one second of missing evidence."""

    def reset(self):
        self.active = self.previous = None
        self.last_seen = 0.

    def accept(self, candidate, score, now):
        """One call represents one capture cycle, irrespective of how many areas were read."""
        if candidate and candidate == self.previous:
            self.active = candidate
            self.last_seen = now
        elif now - self.last_seen >= MATCH_GRACE_SECONDS:
            self.active = None
        self.previous = candidate
        return self.active, score
