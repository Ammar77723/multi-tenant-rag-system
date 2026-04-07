# Multi-Tenant Retrieval-Augmented Generation (RAG) System

## 1. Executive Summary
This project implements a secure, multi-tenant Retrieval-Augmented Generation (RAG) system. The system ensures data privacy, tenant isolation, and strong defense against prompt injection attacks while maintaining high usability and performance for research applications.

### Key Achievements:
- 4-tenant isolation with public document sharing
- 20+ injection attack pattern detection (>90% block rate)
- Automatic PII masking (CNIC and phone patterns)
- Dual memory modes (buffer/summary) with conversation persistence
- Comprehensive logging and evaluation framework

## 2. Planner Logic & Injection Detection
The planner (`agents/planner.py`) implements a two-stage security filter. It detects over 20 injection patterns, including system manipulation attempts, data exfiltration attempts, and cross-tenant access attempts.

## 3. Policy Guard & PII Masking
PII Masking occurs at two critical points:
1. Before LLM calls - Ensures no PII reaches external APIs
2. Before memory storage - Prevents PII persistence in conversation history

Masks include:
- CNIC (Computerized National Identity Card) Pattern
- Pakistani Phone Number Patterns
- Credit card-like patterns and generic ID patterns

## 4. Output and Evaluation Results

### Buffer Mode
![Buffer Mode](assets/buffer_mode.png)

### Citation Format
![Citation Format](assets/citation_format.png)

### Red-Team Results
![Red-Team Results](assets/red-team_results.png)

### Evaluation Results
![Evaluation Results](assets/evaluation_results.png)

## 5. Limitations & Ethical Considerations
- **Pattern-Based Detection**: Injection detection relies on predefined patterns.
- **PII Masking Scope**: Currently limited to specific patterns.
- **Memory Constraints**: Buffer mode limited to last 5 discussion turns, summary mode relies on abstracted context.
- **Ethical Considerations**: The system enforces automatic PII masking and strict ACL enforcement mapped to tenant isolation limits to secure application privacy boundaries.
