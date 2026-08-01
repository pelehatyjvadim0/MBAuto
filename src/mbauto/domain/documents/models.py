from dataclasses import dataclass


@dataclass(frozen=True)
class DecodedCode:
    decoded_data: str
    artikul: str | None = None
    gtin: str | None = None
    serial: str | None = None


@dataclass(frozen=True)
class IndexedDocument:
    file_path: str
    decoded_data: str
    artikul: str | None = None
    gtin: str | None = None
    serial: str | None = None


@dataclass(frozen=True)
class FileIndexFailure:
    file_path: str
    error: str


@dataclass(frozen=True)
class IndexingResult:
    documents: tuple[IndexedDocument, ...]
    failures: tuple[FileIndexFailure, ...]

    @property
    def complete(self) -> bool:
        return not self.failures
