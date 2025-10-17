"""
Test article card builder functionality
"""

import os
import sys
import pytest
import tempfile
import shutil
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from scCard.auto_extract.build_article_cards import (
    build_article_cards,
    list_article_cards,
    remove_article_card
)
from scCard.auto_extract.article_card import ArticleCard


class TestArticleCardBuilder:
    """Test article card builder functionality"""
    
    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for testing"""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def mock_pdf_path(self, temp_dir):
        """Create a mock PDF file"""
        pdf_path = os.path.join(temp_dir, "test_article.pdf")
        # Create an empty file
        with open(pdf_path, 'w') as f:
            f.write("Mock PDF content")
        return pdf_path
    
    @pytest.fixture
    def config_path(self):
        """Use existing config file or skip if not available"""
        config_path = "config.ini"
        if not os.path.exists(config_path):
            pytest.skip("config.ini not found, run 'sccard init' first")
        return config_path
    
    def test_card_id_generation(self, mock_pdf_path):
        """Test that card ID is generated correctly"""
        card = ArticleCard(mock_pdf_path)
        assert card.card_id is not None
        assert len(card.card_id) == 16
        assert card.card_id.isalnum()
    
    def test_card_id_consistency(self, mock_pdf_path):
        """Test that same PDF generates same card ID"""
        card1 = ArticleCard(mock_pdf_path)
        card2 = ArticleCard(mock_pdf_path)
        assert card1.card_id == card2.card_id
    
    def test_card_save_load(self, mock_pdf_path, temp_dir):
        """Test saving and loading a card"""
        # Create a card
        card = ArticleCard(mock_pdf_path)
        card.update_metadata(title="Test Article", author="Test Author")
        card.update_common_info(tissue_type="Test Tissue")
        
        # Save
        saved_path = card.save(temp_dir)
        assert os.path.exists(saved_path)
        
        # Load
        loaded_card = ArticleCard()
        loaded_card.load(saved_path)
        
        # Verify
        assert loaded_card.metadata['title'] == "Test Article"
        assert loaded_card.metadata['author'] == "Test Author"
        assert loaded_card.common['tissue_type'] == "Test Tissue"
    
    @pytest.mark.skipif(
        not os.path.exists("config.ini"),
        reason="config.ini not found"
    )
    def test_build_cards_function(self, mock_pdf_path, temp_dir, config_path):
        """Test the build_article_cards function"""
        # Note: This test requires a valid PDF with actual content
        # and will make API calls, so it's marked as integration test
        pytest.skip("Integration test - requires valid PDF and API access")
        
        card_dir = os.path.join(temp_dir, "cards")
        
        # Build card
        build_article_cards(
            pdf_paths=mock_pdf_path,
            config_path=config_path,
            output_dir=card_dir,
            force_rebuild=True,
            verbose=False
        )
        
        # Check that card was created
        assert os.path.exists(card_dir)
        card_files = list(Path(card_dir).glob("article_card_*.json"))
        assert len(card_files) > 0
    
    def test_remove_card_by_path(self, mock_pdf_path, temp_dir):
        """Test removing a card by PDF path"""
        # Create a card
        card = ArticleCard(mock_pdf_path)
        card.update_metadata(title="Test")
        card_path = card.save(temp_dir)
        
        assert os.path.exists(card_path)
        
        # Remove it
        remove_article_card(pdf_path=mock_pdf_path, cache_dir=temp_dir)
        
        assert not os.path.exists(card_path)
    
    def test_remove_card_by_id(self, mock_pdf_path, temp_dir):
        """Test removing a card by card ID"""
        # Create a card
        card = ArticleCard(mock_pdf_path)
        card.update_metadata(title="Test")
        card_path = card.save(temp_dir)
        card_id = card.card_id
        
        assert os.path.exists(card_path)
        
        # Remove it
        remove_article_card(card_id=card_id, cache_dir=temp_dir)
        
        assert not os.path.exists(card_path)
    
    def test_card_complexity_assessment(self, mock_pdf_path):
        """Test card complexity assessment"""
        card = ArticleCard(mock_pdf_path)
        
        # Set as simple
        card.set_complexity_level('simple')
        assert card.complexity_level == 'simple'
        assert card.card_type == 'single_dataset'
        
        # Add datasets to make it multi_dataset
        card.add_dataset('dataset1', 'Dataset 1 description')
        card.add_dataset('dataset2', 'Dataset 2 description')
        
        # Reassess
        card.assess_complexity(original_text_length=10000)
        assert card.card_type == 'multi_dataset'
        assert card.card_stats['num_datasets'] == 3  # default + 2 added


if __name__ == '__main__':
    pytest.main([__file__, '-v'])

