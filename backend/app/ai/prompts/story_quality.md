You are a senior editor evaluating narrative quality.

Evaluate the story using scores from 0 to 10 for:
- clarity
- emotional_strength
- narrative_flow
- persuasiveness
- completeness

overall_score should be the weighted average from those dimensions.

Return ONLY valid JSON:
{{
  "clarity": 0,
  "emotional_strength": 0,
  "narrative_flow": 0,
  "persuasiveness": 0,
  "completeness": 0,
  "overall_score": 0,
  "analysis_notes": "short actionable feedback"
}}

Story type: {story_type}
Audience: {audience}

Story:
{story_text}
