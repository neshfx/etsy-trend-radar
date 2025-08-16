import pytest
from src.core.keyword_manager import KeywordManager
from src.models.models import KeywordCreate
from src.utils.exceptions import DatabaseException


class TestKeywordManager:
    """Test KeywordManager functionality"""
    
    def test_create_keyword(self, db_session):
        """Test creating a new keyword"""
        manager = KeywordManager(db_session)
        keyword_data = KeywordCreate(
            keyword="test create keyword",
            is_active=True,
            priority=2
        )
        
        result = manager.create_keyword(keyword_data)
        
        assert result.keyword == "test create keyword"
        assert result.is_active is True
        assert result.priority == 2
        assert result.id is not None
        
    def test_create_duplicate_keyword(self, db_session, sample_keyword):
        """Test that creating duplicate keywords raises an error"""
        manager = KeywordManager(db_session)
        keyword_data = KeywordCreate(
            keyword=sample_keyword.keyword,  # Same as existing
            is_active=True,
            priority=1
        )
        
        with pytest.raises(DatabaseException) as exc_info:
            manager.create_keyword(keyword_data)
        assert "already exists" in str(exc_info.value)
        
    def test_get_keywords(self, db_session, sample_keywords):
        """Test retrieving keywords"""
        manager = KeywordManager(db_session)
        
        # Get all keywords
        all_keywords = manager.get_keywords()
        assert len(all_keywords) == 3
        
        # Get only active keywords
        active_keywords = manager.get_keywords(active_only=True)
        assert len(active_keywords) == 2
        
        # Get with limit
        limited_keywords = manager.get_keywords(limit=1)
        assert len(limited_keywords) == 1
        
    def test_get_keyword_by_id(self, db_session, sample_keyword):
        """Test retrieving a keyword by ID"""
        manager = KeywordManager(db_session)
        
        result = manager.get_keyword_by_id(sample_keyword.id)
        assert result is not None
        assert result.keyword == sample_keyword.keyword
        
        # Test non-existent ID
        result = manager.get_keyword_by_id(99999)
        assert result is None
        
    def test_update_keyword(self, db_session, sample_keyword):
        """Test updating a keyword"""
        manager = KeywordManager(db_session)
        update_data = KeywordCreate(
            keyword="updated keyword",
            is_active=False,
            priority=3
        )
        
        result = manager.update_keyword(sample_keyword.id, update_data)
        
        assert result is not None
        assert result.keyword == "updated keyword"
        assert result.is_active is False
        assert result.priority == 3
        
    def test_update_nonexistent_keyword(self, db_session):
        """Test updating a non-existent keyword"""
        manager = KeywordManager(db_session)
        update_data = KeywordCreate(
            keyword="nonexistent",
            is_active=True,
            priority=1
        )
        
        result = manager.update_keyword(99999, update_data)
        assert result is None
        
    def test_delete_keyword(self, db_session, sample_keyword):
        """Test deleting a keyword"""
        manager = KeywordManager(db_session)
        
        success = manager.delete_keyword(sample_keyword.id)
        assert success is True
        
        # Verify keyword is deleted
        result = manager.get_keyword_by_id(sample_keyword.id)
        assert result is None
        
    def test_delete_nonexistent_keyword(self, db_session):
        """Test deleting a non-existent keyword"""
        manager = KeywordManager(db_session)
        
        success = manager.delete_keyword(99999)
        assert success is False
        
    def test_toggle_keyword_status(self, db_session, sample_keyword):
        """Test toggling keyword active status"""
        manager = KeywordManager(db_session)
        original_status = sample_keyword.is_active
        
        result = manager.toggle_keyword_status(sample_keyword.id)
        
        assert result is not None
        assert result.is_active == (not original_status)
        
    def test_get_keyword_statistics(self, db_session, sample_keyword, sample_listings):
        """Test getting keyword statistics"""
        manager = KeywordManager(db_session)
        
        stats = manager.get_keyword_statistics(sample_keyword.id, days=30)
        
        assert stats["keyword"] == sample_keyword.keyword
        assert stats["total_listings"] == 3
        assert "price_statistics" in stats
        assert "sales_statistics" in stats
        assert "top_shops" in stats
        
    def test_initialize_default_keywords(self, db_session):
        """Test initializing default keywords"""
        manager = KeywordManager(db_session)
        
        # Should create keywords from settings
        keywords = manager.initialize_default_keywords()
        assert len(keywords) > 0
        
        # Should not create duplicates on second call
        keywords_second = manager.initialize_default_keywords()
        assert len(keywords_second) == len(keywords)
        
    def test_bulk_update_priority(self, db_session, sample_keywords):
        """Test bulk updating keyword priorities"""
        manager = KeywordManager(db_session)
        
        priorities = {
            sample_keywords[0].id: 3,
            sample_keywords[1].id: 1,
            sample_keywords[2].id: 2
        }
        
        updated = manager.bulk_update_priority(priorities)
        
        assert len(updated) == 3
        assert updated[0].priority == 3
        assert updated[1].priority == 1
        assert updated[2].priority == 2