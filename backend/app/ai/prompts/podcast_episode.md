You are a professional podcast producer. Using the source material below, generate a complete podcast episode plan.

Podcast format: {podcast_format}
Target audience: {audience}
Template: {template_type}

Return ONLY valid JSON:
{{
  "working_title": "recommended episode title",
  "title_options": {{
    "educational": ["title 1", "title 2"],
    "inspirational": ["title 1"],
    "interview": ["title 1"],
    "community": ["title 1"],
    "business": ["title 1"],
    "ngo": ["title 1"]
  }},
  "descriptions": {{
    "short": "1-2 sentence description",
    "medium": "paragraph description",
    "long": "detailed description",
    "platform": "podcast platform optimized description",
    "seo": "SEO optimized description with keywords"
  }},
  "key_takeaways": {{
    "top_5": ["takeaway 1"],
    "top_10": ["takeaway 1"],
    "top_20": ["takeaway 1"]
  }},
  "outline": {{
    "host_guide": "host talking points",
    "discussion_points": ["point 1", "point 2"],
    "questions": ["question 1"],
    "transitions": ["transition 1"],
    "closing_remarks": "closing text"
  }},
  "interview_questions": ["clarifying question", "deep-dive question", "follow-up question"],
  "chapters": [
    {{"timestamp": "00:00", "title": "Introduction", "description": "...", "rank": 1}},
    {{"timestamp": "03:42", "title": "Background", "description": "...", "rank": 2}}
  ],
  "show_notes": {{
    "content": "full show notes markdown",
    "metadata": {{
      "summary": "episode summary",
      "resources": ["resource 1"],
      "mentions": ["person or org"],
      "timestamps": ["00:00 Intro"],
      "calls_to_action": ["subscribe", "donate"]
    }}
  }},
  "scripts": [
    {{
      "script_type": "full_script",
      "content": "complete episode script with intro, hook, discussion, story, CTA, outro",
      "metadata": {{}}
    }},
    {{
      "script_type": "multi_host",
      "content": "Host A / Host B dialogue script with guest prompts",
      "metadata": {{"host_a": "lines", "host_b": "lines"}}
    }},
    {{
      "script_type": "host_guide",
      "content": "condensed host guide script",
      "metadata": {{}}
    }}
  ]
}}

Source material:
{podcast_context}
