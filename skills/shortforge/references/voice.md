# Voice direction and manual ElevenLabs handoff

Start with the script's exact spoken lines and speaker IDs. Cast by qualities, language and accent, character purpose, and performance range. Write a short audition representative of the production. Describe an original voice, or use a voice reference whose usage is authorized. Obtain appropriate authorization before imitating an identifiable person.

| Component | Deliverable |
| --- | --- |
| Clean narration | Exact spoken copy in the approved segment and speaker order. Export as plain text for a single narrator or label turns outside the spoken text for dialogue. |
| Expressive narration | The same spoken words plus separate per-turn delivery notes for pauses, pace, emotion and emphasis. Update the approved script before changing words. |
| Voice Design | Copyable natural-language prompt per performer. Include vocal qualities, language or accent, personality, performance range and intended usage. Keep audition text separate. |
| Direction and recording | Specify performance arc, recording context, pickups and pronunciation. Include estimated offsets from the script. Check a human read or generated audition before treating timing as measured. |
| Multi-speaker production | Give each turn a stable speaker and segment link. Choose manual separate takes when a dialogue interface or matched voices are unavailable. |

For manual work, hand off casting, audition and clean copy. Record important names and technical terms in a separate pronunciation list with a plain-language hint or an approved phonetic form. Give actors cues they can execute, such as holding a word before revealing a new fact. Keep delivery and pronunciation annotations out of caption-ready copy. [Voice Design documentation](https://elevenlabs.io/docs/eleven-creative/voices/voice-design)

## Provider formatting

When the user requests a TTS derivative, verify the exact model and interface in current official documentation. Record provider, model, interface, source URL, and verification date. The guidance checked on 30 November 2026 describes bracketed audio cues for Eleven v3 and v4 and excludes SSML break tags for those models. The Dialogue documentation describes per-turn cues. Treat those statements as model- and interface-specific, and confirm the current rules before work. [TTS best practices](https://elevenlabs.io/docs/overview/capabilities/text-to-speech/best-practices) · [Text to Dialogue](https://elevenlabs.io/docs/overview/capabilities/text-to-dialogue)

Keep a model-specific text derivative separate from the exact clean turn list. When compatibility or access cannot be confirmed, record the unavailable status and reason, and hand off clean text with human-readable direction. The manual handoff requires no credentials in ShortForge. [Multi-speaker example](../assets/examples/horror-storytelling/voice.json)

Export Voice Design and audition copy separately. Use clean narration as the recording source, expressive narration for per-segment direction, and the pronunciation notes for pickups. A version 2 provider derivative identifies the exact platform variant, segment and speaker, and keeps speech fragments separate from formatting cues. Review the cues against current documentation and compare an audition with the intended spoken line before reporting synthesis as tested. [Creative artifact contract](creative-contract.md)
