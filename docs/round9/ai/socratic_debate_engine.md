# Socratic Debate & Critical Thinking Engine (`ai/critical_thinking/`)

- `debate_generator.py` (`generate_discussion_prompt`): Generates Telugu and English discussion prompts and counterexample hints.
- `argument_analyzer.py` (`evaluate_student_argument`): Scores claim clarity, evidence relevance, logical consistency, and recognition of alternative viewpoints (`opinion_neutral_scoring=True`), flags unsupported claims via `detect_unsupported_claims()`, and asks Socratic follow-up questions.
