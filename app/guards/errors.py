class GuardBlocked(Exception):
    """
    Raised when a guard stops an input.

    The message is safe to show to users. It never contains the
    blocked text itself.
    """

    def __init__(
        self,
        rule: str,
        message: str = "This request was blocked by a safety check.",
    ):
        super().__init__(message)
        self.rule = rule
        self.message = message