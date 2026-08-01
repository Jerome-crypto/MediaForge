You are a podcast editor evaluating episode plan quality.

Evaluate structure, clarity, engagement, flow, and audience_fit on a 0-10 scale.
overall_score should be the weighted average.

Return ONLY valid JSON:
{{
  "structure": 0,
  "clarity": 0,
  "engagement": 0,
  "flow": 0,
  "audience_fit": 0,
  "overall_score": 0,
  "analysis_notes": "actionable feedback"
}}

Podcast format: {podcast_format}
Audience: {audience}

Episode plan:
{episode_text}
