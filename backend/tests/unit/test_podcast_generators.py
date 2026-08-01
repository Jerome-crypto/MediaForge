"""Unit tests for podcast generators."""
from __future__ import annotations

import json
from unittest.mock import MagicMock

from app.ai.podcast.generators.base import PodcastEpisodeGenerator


def test_podcast_episode_generator_parses_plan():
    llm = MagicMock()
    llm.generate_sync.return_value = json.dumps(
        {
            "working_title": "Episode 1",
            "title_options": {"educational": ["Learn Together"]},
            "descriptions": {"short": "Short"},
            "key_takeaways": {"top_10": ["Point 1"]},
            "outline": {"discussion_points": ["Topic A"]},
            "interview_questions": ["Why?"],
            "chapters": [{"timestamp": "00:00", "title": "Intro"}],
            "show_notes": {"content": "Notes"},
            "scripts": [{"script_type": "full_script", "content": "Script body"}],
        }
    )
    result = PodcastEpisodeGenerator(llm=llm).generate("ctx", "solo_podcast", "students", "educational_podcast")
    assert result.working_title == "Episode 1"
    assert result.descriptions["short"] == "Short"
    assert len(result.scripts) == 1
