class APIError(Exception):
    """Domain error rendered as {"code", "message"} with an HTTP status."""

    def __init__(self, status: int, code: str, message: str) -> None:
        self.status = status
        self.code = code
        self.message = message
        super().__init__(message)


SLOT_TAKEN_MESSAGE = "This slot was just booked. Please pick another time."
