"""What can go wrong, sorted by what to do about it."""


class PipelineError(Exception):
    """Base. `hint` tells the person what to do next."""

    def __init__(self, message: str, hint: str = ""):
        super().__init__(message)
        self.hint = hint


class NotReady(PipelineError):
    """The tool is not installed, not running, or has no key. A fallback may run."""


class NotSupported(PipelineError):
    """The tool, or its provider's rules, does not do this. A fallback may run; it is never retried as is."""


class NeedsApproval(PipelineError):
    """It would cost money and the config does not allow that."""


class Temporary(PipelineError):
    """Worth trying again: a timeout, a busy server."""


class BadAsset(PipelineError):
    """A file did not pass its checks."""
