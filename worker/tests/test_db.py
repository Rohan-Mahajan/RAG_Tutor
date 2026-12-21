"""Tests for database operations."""
import pytest
from unittest.mock import Mock, patch

from app.db import Database, JobRow


class TestDatabase:
    """Test database operations."""
    
    @patch('app.db.get_client')
    def test_claim_next_job_no_jobs(self, mock_get_client):
        """Test claiming next job when no jobs available."""
        mock_supabase = Mock()
        mock_supabase.rpc.return_value.execute.return_value.data = []
        mock_get_client.return_value = mock_supabase
        
        result = Database.claim_next_job()
        assert result is None
    
    @patch('app.db.get_client')
    def test_update_job_progress(self, mock_get_client):
        """Test updating job progress."""
        mock_supabase = Mock()
        mock_get_client.return_value = mock_supabase
        
        job_id = "test-job-id"
        stage = "processing"
        percent = 50
        message = "Halfway there"
        
        Database.update_job_progress(job_id, stage, percent, message)
        
        mock_supabase.table.assert_called_with("jobs")
        mock_supabase.table().update.assert_called_with({
            "progress": {
                "stage": stage,
                "percent": percent,
                "message": message,
                "updated_at": pytest.approx(None, rel=1)  # timestamp will be set
            }
        })
        mock_supabase.table().update().eq.assert_called_with("id", job_id)
        mock_supabase.table().update().eq().execute.assert_called_once()
    
    @patch('app.db.get_client')
    def test_mark_job_done(self, mock_get_client):
        """Test marking job as done."""
        mock_supabase = Mock()
        mock_get_client.return_value = mock_supabase
        
        job_id = "test-job-id"
        Database.mark_job_done(job_id)
        
        mock_supabase.table.assert_called_with("jobs")
        update_call = mock_supabase.table().update.call_args[0][0]
        assert update_call["status"] == "done"
        assert update_call["progress"]["stage"] == "done"
        assert update_call["progress"]["percent"] == 100
        assert update_call["locked_at"] is None
    
    @patch('app.db.get_client')
    def test_mark_job_failed(self, mock_get_client):
        """Test marking job as failed."""
        mock_supabase = Mock()
        mock_get_client.return_value = mock_supabase
        
        job_id = "test-job-id"
        error = "Something went wrong"
        Database.mark_job_failed(job_id, error)
        
        mock_supabase.table.assert_called_with("jobs")
        update_call = mock_supabase.table().update.call_args[0][0]
        assert update_call["status"] == "failed"
        assert update_call["error"] == error
        assert update_call["locked_at"] is None
    
    @patch('app.db.get_client')
    def test_get_document(self, mock_get_client):
        """Test getting document details."""
        mock_supabase = Mock()
        mock_supabase.table().select().eq().execute.return_value.data = [{
            "id": "doc-123",
            "title": "Test PDF",
            "status": "processing"
        }]
        mock_get_client.return_value = mock_supabase
        
        result = Database.get_document("doc-123")
        assert result is not None
        assert result["id"] == "doc-123"
        assert result["title"] == "Test PDF"
    
    @patch('app.db.get_client')
    def test_get_document_not_found(self, mock_get_client):
        """Test getting non-existent document."""
        mock_supabase = Mock()
        mock_supabase.table().select().eq().execute.return_value.data = []
        mock_get_client.return_value = mock_supabase
        
        result = Database.get_document("non-existent")
        assert result is None