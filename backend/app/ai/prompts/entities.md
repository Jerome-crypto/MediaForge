Extract named entities from the transcript. Return ONLY valid JSON:

{{
  "entities": [
    {{"entity_type": "person|organization|location|product|event", "name": "entity name", "context": "brief context"}}
  ]
}}

Transcript:
{transcript}
