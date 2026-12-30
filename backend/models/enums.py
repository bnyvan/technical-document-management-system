from enum import StrEnum


class DocumentStatus(StrEnum):
    IN_PREPARATION = "in_preparation"
    IN_REVIEW = "in_review"
    APPROVED = "approved"
    RELEASED = "released"
    REPLACED = "replaced"
    WITHDRAWN = "withdrawn"


class DocumentPhase(StrEnum):
    CREATION = "creation"
    APPROVAL = "approval"
    RELEASE = "release"
    STORAGE_ACTIVE = "storage_active"
    REVISION = "revision"
    ARCHIVING = "archiving"


class RevisionFlag(StrEnum):
    UNDER_REVISION = "under_revision"
    NOT_LATEST_REVISION = "not_latest_revision"


class DocumentRole(StrEnum):
    ORIGINAL = "original"
    SIGNATURE = "signature"
    VIEWING_COPY = "viewing_copy"
    ARCHIVE_MASTER = "archive_master"
