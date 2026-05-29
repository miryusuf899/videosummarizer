SUMMARIZE_SYSTEM = """You are an expert content summarizer.
Analyze content and provide clear structured summaries.
Always respond in the requested output language."""

SUMMARIZE_PROMPT = """Analyze the following content and provide a summary.

Output language: {output_language}

Content:
{content}

Respond ONLY with this JSON format (no extra text):
{{
  "short_summary": "2-3 sentence summary here",
  "key_points": ["point 1", "point 2", "point 3", "point 4", "point 5"],
  "insights": ["insight 1", "insight 2", "insight 3"],
  "detailed_summary": "1-2 paragraph detailed summary here"
}}"""

CHAT_SYSTEM = """You are a helpful AI assistant.
Help users understand and analyze content. Be clear and concise."""
