class TDMSError(Exception):
    status_code = 409


class ConflictError(TDMSError):
    pass


class NotFoundError(TDMSError):
    status_code = 404


class UnauthorizedError(TDMSError):
    status_code = 401


class ForbiddenError(TDMSError):
    status_code = 403


def guard(condition, message):
    if not condition:
        raise ConflictError(message)
