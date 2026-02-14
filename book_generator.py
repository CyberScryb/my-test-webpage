"""
Book generation engine using Gemini 3 Flash API.
Handles outline creation and chapter-by-chapter text generation.
"""

import json
import re
import google.generativeai as genai


class BookGenerator:
    def __init__(self, api_key: str):
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(
            model_name="gemini-2.0-flash",
            generation_config=genai.GenerationConfig(
                temperature=1.0,
                max_output_tokens=8192,
            ),
        )
        self.chat = self.model.start_chat(history=[])

    def generate_outline(
        self,
        genre: str,
        page_count: int,
        premise: str | None,
        tone: str,
        pov: str,
    ) -> dict:
        """Generate a detailed book outline with chapter breakdowns."""
        words_total = page_count * 250  # ~250 words per page
        num_chapters = max(5, page_count // 10)
        words_per_chapter = words_total // num_chapters

        prompt = f"""You are an expert fiction author and book planner.

Create a detailed book outline for a {genre} novel.
- Target length: ~{words_total:,} words ({page_count} pages)
- Number of chapters: {num_chapters}
- Words per chapter: ~{words_per_chapter:,}
- Tone: {tone}
- Point of view: {pov}
{"- Premise: " + premise if premise else "- Create an original, compelling premise."}

Return a JSON object (no markdown fences) with this exact structure:
{{
  "working_title": "string",
  "premise": "one paragraph premise",
  "main_characters": [
    {{"name": "string", "role": "string", "description": "string"}}
  ],
  "chapters": [
    {{
      "title": "Chapter title",
      "summary": "2-3 sentence summary of what happens",
      "key_events": ["event1", "event2"],
      "pov_character": "character name"
    }}
  ],
  "themes": ["theme1", "theme2"],
  "setting": "description of primary setting"
}}

Make the plot compelling with rising tension, a clear midpoint turn, and a satisfying climax. Each chapter should advance the plot meaningfully."""

        response = self.chat.send_message(prompt)
        return self._parse_json(response.text)

    def generate_chapter(
        self,
        chapter_number: int,
        chapter_outline: dict,
        outline: dict,
        genre: str,
        tone: str,
        pov: str,
    ) -> str:
        """Generate a single chapter's full text."""
        total_chapters = len(outline["chapters"])
        words_target = 3000  # ~3000 words per chapter

        # Build context about what came before
        prev_chapters = ""
        if chapter_number > 1:
            prev = outline["chapters"][:chapter_number - 1]
            prev_chapters = "\n".join(
                f"Chapter {i+1} ({ch['title']}): {ch['summary']}"
                for i, ch in enumerate(prev)
            )

        # Build context about what comes next
        next_chapters = ""
        if chapter_number < total_chapters:
            nxt = outline["chapters"][chapter_number:]
            next_chapters = "\n".join(
                f"Chapter {chapter_number + 1 + i} ({ch['title']}): {ch['summary']}"
                for i, ch in enumerate(nxt)
            )

        prompt = f"""Write Chapter {chapter_number} of {total_chapters} for this {genre} novel.

BOOK CONTEXT:
Title: {outline.get('working_title', 'Untitled')}
Setting: {outline.get('setting', 'Not specified')}
Main characters: {json.dumps(outline.get('main_characters', []))}

PREVIOUS CHAPTERS:
{prev_chapters if prev_chapters else "This is the first chapter."}

THIS CHAPTER:
Title: {chapter_outline['title']}
Summary: {chapter_outline['summary']}
Key events: {json.dumps(chapter_outline.get('key_events', []))}
POV character: {chapter_outline.get('pov_character', 'protagonist')}

UPCOMING CHAPTERS:
{next_chapters if next_chapters else "This is the final chapter."}

WRITING INSTRUCTIONS:
- Write approximately {words_target} words
- Tone: {tone}
- Point of view: {pov}
- Include vivid sensory details and strong dialogue
- Start the chapter with an engaging hook
- End with a compelling reason to keep reading (unless final chapter)
- Do NOT include the chapter title/number header — just the prose
- Write complete, polished prose ready for publication
- Maintain consistency with established characters and plot

Write the complete chapter now:"""

        response = self.chat.send_message(prompt)
        return response.text.strip()

    def _parse_json(self, text: str) -> dict:
        """Extract JSON from model response, handling markdown fences."""
        # Remove markdown code fences
        cleaned = re.sub(r"```(?:json)?\s*", "", text)
        cleaned = cleaned.strip()
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3].strip()

        # Try to find JSON object
        start = cleaned.find("{")
        end = cleaned.rfind("}") + 1
        if start != -1 and end > start:
            cleaned = cleaned[start:end]

        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            # Fallback: construct minimal outline
            return {
                "working_title": "Untitled",
                "premise": "Generated story",
                "main_characters": [{"name": "Protagonist", "role": "Main character", "description": "The hero"}],
                "chapters": [
                    {"title": f"Chapter {i}", "summary": "Story continues.", "key_events": [], "pov_character": "Protagonist"}
                    for i in range(1, 11)
                ],
                "themes": ["adventure"],
                "setting": "A mysterious world",
            }
