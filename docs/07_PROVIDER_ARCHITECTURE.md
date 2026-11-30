# Provider architecture

## Capabilities and execution boundaries

Model capabilities separately from tools. Examples include evidence lookup, reference inspection, image generation, video generation, voice design, speech synthesis, audio acquisition, caption alignment, assembly, render and QC. Over time a capability may be served by free, local, open-source or premium tools. Call an available host tool only when its availability, permissions, inputs and cost fit the request.

For v0.1, draft prompts and instructions locally, use authorized host tools for optional Assisted work, and accept manually created or supplied assets. The default path requires no external media-generation calls. When a tool is missing, disallowed, or fails, record the outcome, provide inputs and import instructions for the human step, and keep its actual artifact pending. Treat an asset as available only after inspection and registration.

Before any paid API operation, obtain explicit authorization for provider, operation, input scope, estimated cost or credit use, and the allowed limit. When the cost or scope changes, obtain a fresh decision. Zero-cost alternatives and manual steps remain available. v0.1 supplies no automated paid integrations and stores no credential values. A user operating a provider's own interface follows that provider's account and credit terms independently.

When a later milestone introduces a tool adapter, use the existing capability, artifact and manual-task records. Add typed inputs, output validation, and provider-specific cost and retry rules when the adapter is implemented. Keep creative contracts and timing provider-neutral. [Data schemas](06_DATA_SCHEMAS.md) · [Roadmap](10_ROADMAP.md)

## Voice deliverables

| Deliverable | Content |
|---|---|
| Voice Design prompt | Copyable natural-language prompt with language or accent, vocal qualities, persona and intended use. Include audition text separately when useful. [Voice Design](https://elevenlabs.io/docs/eleven-creative/voices/voice-design) |
| Voice casting specification | Required speaker roles, voice ranges or descriptors, languages, performance goals and audition criteria. |
| Clean narration script | Spoken words only, with segment and speaker metadata kept outside the spoken text. Use as the source for captions. |
| Expressive narration script | Same spoken words with distinct delivery cues for emphasis, pace, emotion and pauses. Human-readable by default. |
| Pronunciation guidance | Term, intended pronunciation or phonetic hint, and optional approved source or example. Keep IPA or dictionary rules outside the clean script. |
| Multi-speaker script | Ordered speaker turns with stable IDs and aligned segment IDs. The recording plan can use separate takes if a dialogue tool is unavailable. [Text to Dialogue](https://elevenlabs.io/docs/overview/capabilities/text-to-dialogue) |
| Voice direction sheet | Overall performance, pace, energy, pickups, timing tolerance and recording notes. |
| Model-specific TTS formatting | Optional derivative for a named model and interface. Record official source URL and verification date. Validate tags, syntax and settings for that exact model before delivery. |

The official TTS guidance checked for this spec documents bracketed audio tags for Eleven v3 and v4 and excludes SSML break tags for those models. Compatibility differs by model and interface. Recheck the current official guidance at the time of formatting. If documentation is inaccessible or unclear, deliver clean copy plus human-readable direction and mark model formatting pending. [ElevenLabs TTS best practices](https://elevenlabs.io/docs/overview/capabilities/text-to-speech/best-practices) · [ElevenLabs audio tags](https://elevenlabs.io/docs/help-center/product/core-capabilities/text-to-speech/how-do-audio-tags-work-with-eleven-v3-and-v4)

The manual workflow packages copy for the user's interface or a human narrator and accepts the resulting audio as a supplied asset. It requires no API credentials in ShortForge. Use consented or appropriately licensed voice references when relevant.
