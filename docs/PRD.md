# MedBuddy PRD

## Product Goal

MedBuddy is an AI chronic-care companion for older adults who manage multiple medications, care instructions, and communication loops across caregivers and clinicians. The product wedge is not "another reminder app." The goal is to improve medication comprehension, structured logging, and handoffs so that older adults understand what each medication or care task is for, what to record, and how that information reaches the right care team member.

This prototype demonstrates a patient-facing chat/voice companion, a doctor dashboard with scoped summaries, and a caregiver view with privacy boundaries.

## Users

Older adult patient:
- Needs large, simple interaction surfaces, voice-friendly input, and warm conversational guidance.
- Needs to understand purpose, timing, and logging instructions, not only receive a reminder.
- Needs guardrails when asking questions that require professional review, such as drug interactions or diagnosis.

Caregiver:
- Needs adherence status, follow-up context, flagged issues, and doctor instructions.
- Should not automatically receive the full private chat transcript.
- Needs enough information to help without becoming a second clinician.

Physician:
- Needs recent patient logs, medication check-ins, doctor orders, and summaries that separate their scope from other clinicians.
- Needs objective handoff summaries instead of fragmented messages.
- In this demo, one western doctor and one TCM doctor care for the same patient, showing multi-clinician context.

## Core Workflow

1. The patient reviews medication and care tasks in a medication workspace.
2. Each item shows purpose, timing, and what to log. Example: Amlodipine is connected to blood pressure control and home BP logging.
3. The patient asks questions by chat or voice. The voice pipeline supports Mandarin and Taigi input modes with STT/TTS cascade fallback.
4. MedBuddy answers only from grounded sources: doctor orders and a trusted health education sample. The UI displays source chips under responses.
5. Safety guardrails refuse drug interaction, diagnosis, and new-symptom medical-advice questions, directing the patient to confirm with a clinician.
6. The patient creates structured logs through chat, voice, or medication check-ins.
7. Doctors review recent interactions, medication check-ins, and a doctor-ready summary scoped to the requesting doctor.
8. Caregivers see adherence/follow-up/flag summaries and doctor orders, but not the full raw patient chat transcript.

## Why This Fits The Problem

Polypharmacy confusion is often not caused only by missed reminders. Older adults may know that a pill exists, but not why it matters, when to take it, what side effects or measurements to track, or how to relay changes to a doctor. MedBuddy turns medication management into an understandable loop:

- Comprehension: purpose, timing, and logging guidance.
- Capture: chat, voice, medication check-ins, and notes.
- Grounding: answers tied to doctor orders and trusted content.
- Handoff: doctor-ready summaries and caregiver-safe views.

## Prototype Scope

Included:
- Patient chat and voice input.
- Mandarin/Taigi voice mode selector.
- STT cascade: Breeze/faster-whisper, OpenAI transcription, mock fallback.
- TTS cascade: OpenAI TTS, browser fallback.
- RAG-grounded answers with visible sources.
- Medication comprehension cards.
- Medication check-ins and notes.
- Doctor dashboard, visit records, medication workspace, and scoped summaries.
- Caregiver dashboard with privacy boundary.
- Demo accounts and seeded patients/doctors.

Not included:
- Production authentication or real session tokens.
- Clinically validated drug interaction checker.
- Production EHR integration.
- Full medical-content review workflow.

## Product Expansion Path

Near-term:
- Add real authentication, audit logs, and role-based access control.
- Normalize medication data and add reminder CRUD.
- Add summary export and caregiver tasks.
- Add stronger evaluation for RAG answer relevance and refusal behavior.

Long-term:
- Integrate pharmacy and clinic systems.
- Add clinician-reviewed medication education content.
- Add real drug-interaction checking through a validated database.
- Support multilingual elderly care workflows, including Mandarin, Taigi, and caregiver-mediated conversations.
- Become a chronic-care communication layer between patient, caregiver, clinic, and pharmacy.
