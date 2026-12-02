from io import BytesIO
from unittest.mock import MagicMock

from fastapi import HTTPException, status


def test_upload_duplicate_book_returns_conflict(
    client, auth_headers, mock_pdf_file
):
    from src.api.main import app
    from src.api.routes.books import get_book_service

    mock_service = MagicMock()
    mock_service.create_processing_book.side_effect = HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="This book is already in your library.",
    )
    app.dependency_overrides[get_book_service] = lambda: mock_service

    files = {"file": ("duplicate.pdf", BytesIO(mock_pdf_file), "application/pdf")}
    response = client.post("/books", files=files, headers=auth_headers)

    assert response.status_code == status.HTTP_409_CONFLICT
    assert response.json() == {"detail": "This book is already in your library."}
    mock_service.create_processing_book.assert_called_once()
