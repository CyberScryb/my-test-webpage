"""
Metadata generation using Gemini 3 Flash.
Generates titles, blurbs, keywords, and categories for publishing.
"""

import json
import re
import google.generativeai as genai


class MetadataGenerator:
    def __init__(self, api_key: str):
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(
            model_name="gemini-2.0-flash",
            generation_config=genai.GenerationConfig(
                temperature=0.8,
                max_output_tokens=4096,
            ),
        )

    def generate_all(
        self,
        genre: str,
        premise: str,
        outline: dict,
        chapters: list[dict],
    ) -> dict:
        """Generate all publishing metadata in one call for efficiency."""
        # Build a brief summary from first and last chapters
        story_summary = outline.get("premise", premise)
        working_title = outline.get("working_title", "Untitled")
        character_names = [c["name"] for c in outline.get("main_characters", [])]

        prompt = f"""You are a professional book marketing specialist. Generate comprehensive publishing metadata for this book.

BOOK INFO:
Working title: {working_title}
Genre: {genre}
Premise: {story_summary}
Main characters: {', '.join(character_names)}
Themes: {json.dumps(outline.get('themes', []))}
Chapter count: {len(chapters)}

Return a JSON object (no markdown fences) with this exact structure:
{{
  "titles": ["title1", "title2", "title3"],
  "title": "best title",
  "blurb": "A compelling 200-word back cover description. Hook readers in the first sentence, tease the conflict without spoilers, end with tension or a question.",
  "keywords": ["keyword1", "keyword2", "keyword3", "keyword4", "keyword5", "keyword6", "keyword7", "keyword8", "keyword9", "keyword10"],
  "categories": ["Fiction > Subgenre1", "Fiction > Subgenre2", "Fiction > Subgenre3"]
}}

REQUIREMENTS:
- Titles: 3 compelling options, each 2-5 words, marketable and memorable
- Blurb: 150-300 words, professional back-cover copy quality
- Keywords: 10 Amazon KDP search keywords readers would use (genre terms, themes, comp titles, reader preferences)
- Categories: 3 relevant BISAC-style categories"""

        response = self.model.generate_content(prompt)
        return self._parse_json(response.text)

    def _parse_json(self, text: str) -> dict:
        """Extract JSON from model response."""
        cleaned = re.sub(r"```(?:json)?\s*", "", text)
        cleaned = cleaned.strip()
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3].strip()

        start = cleaned.find("{")
        end = cleaned.rfind("}") + 1
        if start != -1 and end > start:
            cleaned = cleaned[start:end]

        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            return {
                "titles": ["Untitled Book"],
                "title": "Untitled Book",
                "blurb": "A compelling story awaits.",
                "keywords": ["fiction", "novel"],
                "categories": ["Fiction > General"],
            }
