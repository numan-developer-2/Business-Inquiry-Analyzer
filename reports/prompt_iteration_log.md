# Prompt Iteration Log

This log tracks the evolution of the extraction prompts to ensure high precision and recall on business inquiry data.

## Iteration 1: Initial Baseline
- **Date**: 2026-12-07
- **Goal**: Establish basic schema-guided extraction.
- **Changes**: Initial `schema` prompt with basic field descriptions.
- **Results (Core Dev)**:
  - Valid JSON Rate: 100%
  - Per-field accuracy: ~80%
  - Hallucination count: 2 (Fixed via Hallucination Guard)

## Iteration 2: Rule Hardening
- **Date**: 2026-12-07
- **Goal**: Handle complex budget ranges and relative dates.
- **Changes**: Added explicit negative constraints (e.g., "ranges must be null", "team size != budget").
- **Results (Core Dev)**:
  - Valid JSON Rate: 100%
  - Per-field accuracy: >95%
  - Hallucination count: 0 (All trapped by Python-level guard)

## Summary
The combination of strict Pydantic validation and a secondary Python-based Hallucination Guard provides a production-ready extraction layer that minimizes human review overhead.
