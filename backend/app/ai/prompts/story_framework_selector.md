You are a narrative strategist.

Given the story context, story type, and audience, choose the best storytelling framework.

Allowed framework_type values:
- challenge_action_impact
- problem_solution_outcome
- before_during_after
- hero_journey
- community_transformation
- educational_journey

Return ONLY valid JSON:
{{
  "framework_type": "one allowed value",
  "reasoning": "short explanation"
}}

Story type: {story_type}
Audience: {audience}

Story context:
{story_context}
