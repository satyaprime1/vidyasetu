# Offline Project Mentor

All `ProjectMentorEngine` workflows run 100% locally (`offline_mode=True`, `gemini_called=False`), verified by patching `GeminiService.generate` to fail if called.
