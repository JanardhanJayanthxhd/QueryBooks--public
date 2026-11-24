from io import BytesIO
from unittest.mock import MagicMock

from fastapi import status


class TestPDFUpload:
    """Tests for PDF file upload endpoint"""

    def test_upload_pdf_success(self, client, auth_headers, mock_pdf_file):
        """Test successful PDF upload"""
        from src.api.main import app
        from src.api.routes.data import get_data_service

        mock_service = MagicMock()
        mock_service.add_pdf_as_embedding.return_value = (
            "File - test.pdf - added successfully"
        )
        app.dependency_overrides[get_data_service] = lambda: mock_service

        files = {"file": ("test.pdf", BytesIO(mock_pdf_file), "application/pdf")}
        response = client.post("/data/upload_pdf", files=files, headers=auth_headers)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["response"] == "success"
        assert "added successfully" in data["message"]["db response"]

    def test_upload_duplicate_pdf(self, client, auth_headers, mock_pdf_file):
        """Test uploading duplicate PDF returns appropriate message"""
        from src.api.main import app
        from src.api.routes.data import get_data_service

        mock_service = MagicMock()
        mock_service.add_pdf_as_embedding.return_value = (
            "File - duplicate.pdf - already exists"
        )
        app.dependency_overrides[get_data_service] = lambda: mock_service

        files = {"file": ("duplicate.pdf", BytesIO(mock_pdf_file), "application/pdf")}
        response = client.post("/data/upload_pdf", files=files, headers=auth_headers)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "already exists" in data["message"]["db response"]

    def test_upload_non_pdf_file_fails(self, client, auth_headers):
        """Test that non-PDF files are rejected"""
        txt_content = b"This is a text file"
        files = {"file": ("test.txt", BytesIO(txt_content), "text/plain")}
        response = client.post("/data/upload_pdf", files=files, headers=auth_headers)

        assert response.status_code == status.HTTP_415_UNSUPPORTED_MEDIA_TYPE

    def test_upload_pdf_without_auth_fails(self, client, mock_pdf_file):
        """Test that PDF upload without authentication fails"""
        files = {"file": ("test.pdf", BytesIO(mock_pdf_file), "application/pdf")}
        response = client.post("/data/upload_pdf", files=files)

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_upload_pdf_missing_file(self, client, auth_headers):
        """Test upload without file fails"""
        response = client.post("/data/upload_pdf", headers=auth_headers)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_upload_pdf_processing_error(self, client, auth_headers, mock_pdf_file):
        """Test PDF upload with processing error"""
        from src.api.main import app
        from src.api.routes.data import get_data_service

        mock_service = MagicMock()
        mock_service.add_pdf_as_embedding.side_effect = Exception("Processing error")
        app.dependency_overrides[get_data_service] = lambda: mock_service

        files = {"file": ("test.pdf", BytesIO(mock_pdf_file), "application/pdf")}
        response = client.post("/data/upload_pdf", files=files, headers=auth_headers)

        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        assert "Error while uploading file" in response.json()["message"]
