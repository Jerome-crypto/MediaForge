Generate a donor-ready impact story for audience: {audience}.
Use framework: {framework_type}.

Return ONLY valid JSON:
{{
  "story_arc": {{
    "beginning": "...",
    "conflict": "...",
    "challenge": "...",
    "action": "...",
    "result": "...",
    "future_direction": "..."
  }},
  "versions": [
    {{"version": "short", "title": "title", "content": "short story"}},
    {{"version": "medium", "title": "title", "content": "medium story"}},
    {{"version": "long", "title": "title", "content": "long story"}},
    {{"version": "executive_summary", "title": "title", "content": "executive summary"}}
  ],
  "quotes": [
    {{"quote_type": "impact_quote", "quote_text": "...", "speaker": "optional", "rank": 1}}
  ]
}}

Include sections naturally in long version:
Introduction, Background, Challenge, Intervention, Results, Beneficiary Voice, Future Plans.

Story context:
{story_context}
