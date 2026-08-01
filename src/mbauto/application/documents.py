import sqlite3
import time
from collections.abc import Callable, Iterable
from pathlib import Path

from mbauto.domain.documents.models import (
    DecodedCode,
    FileIndexFailure,
    IndexedDocument,
    IndexingResult,
)

DocumentDecoder = Callable[[Path], Iterable[DecodedCode]]


def index_documents(
    conn: sqlite3.Connection,
    selected_folder: str | Path,
    decode: DocumentDecoder,
) -> IndexingResult:
    folder = Path(selected_folder)
    folder_root = folder.resolve(strict=True)
    if not folder_root.is_dir():
        raise NotADirectoryError(folder)
    documents: list[IndexedDocument] = []
    failures: list[FileIndexFailure] = []
    pdf_files = sorted(
        path
        for path in folder.rglob("*")
        if path.is_file()
        and path.suffix.lower() == ".pdf"
        and path.resolve().is_relative_to(folder_root)
    )

    conn.execute("SAVEPOINT mbauto_index_documents")
    try:
        for file_path in pdf_files:
            try:
                decoded_codes = tuple(decode(file_path))
            except Exception as error:
                failures.append(FileIndexFailure(file_path=str(file_path), error=str(error)))
                continue

            stat = file_path.stat()
            file_key = f"{stat.st_size}:{int(stat.st_mtime)}"
            indexed_at = time.time()
            conn.execute("DELETE FROM codes WHERE file_path = ?", (str(file_path),))
            for code in decoded_codes:
                document = IndexedDocument(
                    file_path=str(file_path),
                    decoded_data=code.decoded_data,
                    artikul=code.artikul,
                    gtin=code.gtin,
                    serial=code.serial,
                )
                conn.execute(
                    """
                    INSERT INTO codes (
                        file_path, file_key, page, fmt, dmtx, artikul, gtin, serial,
                        page_text, crop_path, indexed_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        document.file_path,
                        file_key,
                        1,
                        "",
                        document.decoded_data,
                        document.artikul,
                        document.gtin,
                        document.serial,
                        "",
                        "",
                        indexed_at,
                    ),
                )
                documents.append(document)
    except BaseException:
        conn.execute("ROLLBACK TO SAVEPOINT mbauto_index_documents")
        conn.execute("RELEASE SAVEPOINT mbauto_index_documents")
        raise
    else:
        conn.execute("RELEASE SAVEPOINT mbauto_index_documents")

    return IndexingResult(documents=tuple(documents), failures=tuple(failures))
