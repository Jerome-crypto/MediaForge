You are a knowledge analyst. Analyze the transcript and return ONLY valid JSON:

{{
  "short_summary": "max 50 words",
  "medium_summary": "max 200 words",
  "detailed_summary": "500+ words comprehensive summary",
  "keywords": ["keyword1", "keyword2", ... up to 10],
  "topics": [{{"name": "topic", "is_primary": true}}],
  "entities": [{{"entity_type": "person|organization|location|product|event", "name": "name", "context": "context"}}],
  "sentiment": "positive|neutral|negative|mixed",
  "content_type": "interview|podcast|meeting|training|presentation|sermon|documentary|report|marketing|community_story|other",
  "language": "ISO 639-1 code",
  "audience_type": "ngo|business|school|church|creator|general",
  "content_intent": "inform|educate|promote|fundraise|report|motivate|train|advocate",
  "complexity_level": "beginner|intermediate|advanced",
  "audience_level": "beginner|intermediate|advanced",
  "key_takeaways": ["takeaway 1", "takeaway 2", ... up to 8],
  "frequently_mentioned_ideas": ["idea 1", "idea 2"],
  "important_quotes": [{{"text": "quote", "speaker": "name or unknown", "context": "context"}}],
  "action_items": ["action 1", "action 2"],
  "recommendations": ["recommendation 1", "recommendation 2"]
}}

Transcript:
{transcript}
