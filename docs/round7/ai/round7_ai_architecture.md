# Round 7 AI Architecture

**Packages:** `ai/trust_engine/`, `ai/reliability/`, `ai/quality_engine/`  
**Extended Module:** `ai/assessment_intelligence/subjective_answer_evaluator.py`

## Multi-Stage Validation Pipeline (`TrustValidationPipeline`)
`Student Input` -> `Input Validation` -> `Lesson & Context Retrieval` -> `AI Generation` -> `Response-Type Consistency Check` -> `Evidence & Citation Verification` -> `Unsupported Claim Check` -> `Confidence & Human-Review Assessment` -> `Approved Response or Safe Fallback / Human Review`.
