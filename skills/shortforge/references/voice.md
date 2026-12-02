# Voice direction and manual ElevenLabs handoff

When a script is supplied, preserve its exact spoken lines and speaker IDs. For Voice Design alone, use the voice brief and return the prompt directly. Cast by qualities, language and accent, character purpose, and performance range. If audition copy is needed, write a short separate passage representative of the production. Describe an original voice or use a voice reference whose usage is authorized. Obtain appropriate authorization before imitating an identifiable person.

## Direct the performance

- Give the performer an intention for each change in the scene. A warning can begin as quiet reassurance and tighten when the listener notices a clue. Set energy and intimacy separately. A close delivery can still be energetic, and a projected line can stay measured.
- Set a pace for thought groups rather than asking for faster speech everywhere. Leave a pause before a reveal if the listener needs time to see the clue. Emphasize the word that changes the meaning. Leave a little space after a consequence or joke if the edit relies on a reaction.
- Distinguish speakers through intent, rhythm, register and turn-taking. For example, one fictional caller answers in clipped groups to conceal doubt while a second speaker asks one measured question and waits. Keep the contrast intelligible without depending on exaggerated accents.
- Audition the same short passage across candidates. Include a tricky word, a turn in emotion and a quiet line if those occur in the script. Compare diction, consistency, listener distance, transition and fit with the cut. Ask for one adjustment at a time. Label any timing estimate or audition still pending.

## Manual delivery

| Component | Deliverable |
| --- | --- |
| Clean narration | Exact spoken copy in the approved segment and speaker order. Export as plain text for a single narrator or label turns outside the spoken text for dialogue. |
| Expressive narration | The same spoken words plus separate per-turn delivery notes for pauses, pace, emotion and emphasis. Update the approved script before changing words. |
| Voice Design | Copyable natural-language prompt per performer. Include vocal qualities, language or accent, personality, performance range and intended usage. Keep audition text separate. |
| Direction and recording | Specify performance arc, recording context, pickups and pronunciation. Include estimated offsets from the script. Check a human read or generated audition before treating timing as measured. |
| Multi-speaker production | Give each turn a stable speaker and segment link. Choose manual separate takes when a dialogue interface or matched voices are unavailable. |

Supply paste-ready Voice Design and audition blocks separately, per performer when needed. An original Voice Design prompt for an instructional Short could read “Indonesian-speaking adult narrator with clear articulation and a friendly, matter-of-fact tone. Speak as if showing one person a small trick at a desk. Keep energy even and brighten slightly on the result.” Put sample lines in the audition block. Add important terms and approved pronunciation hints separately. Use human-readable notes for pickups and delivery. [Voice Design documentation](https://elevenlabs.io/docs/eleven-creative/voices/voice-design)

## Provider formatting

When the user requests model-specific text, check the exact model and interface in current official documentation before adding any cues. Record provider, model, interface, source URL, and verification date. Check narration and dialogue interfaces separately when both are requested. [TTS best practices](https://elevenlabs.io/docs/overview/capabilities/text-to-speech/best-practices) · [Text to Dialogue](https://elevenlabs.io/docs/overview/capabilities/text-to-dialogue)

Keep a model-specific text derivative separate from the exact clean turn list. When compatibility or access cannot be confirmed, record the unavailable status and reason, and hand off clean text with human-readable direction. The manual handoff requires no credentials in ShortForge. [Multi-speaker example](../assets/examples/horror-storytelling/voice.json)

For a structured derivative, use the [creative contract](creative-contract.md) for exact turn and variant links. Manual handoff can end with prepared copy and recording notes. Mark any synthesis or audition as tested only with actual output and review evidence.
