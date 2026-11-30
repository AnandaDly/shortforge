"""Creator-readable views derived from validated creative JSON."""

from creative import CreativeError


FORMATS = ("markdown", "clean", "expressive", "voice-design", "audition", "provider",
           "image-prompts", "video-prompts")


def _time(value):
    minutes, remainder = divmod(value, 60000)
    seconds, milliseconds = divmod(remainder, 1000)
    return f"{minutes:02d}:{seconds:02d}.{milliseconds:03d}"


def _span(row):
    return f"{_time(row['start_ms'])}–{_time(row['end_ms'])}"


def _timelines(doc):
    yield "Base", doc
    yield from doc.get("variants", {}).items()


def _voice_sections(doc, format_name):
    lines = []
    if format_name in ("voice-design", "audition"):
        field = "voice_design" if format_name == "voice-design" else "audition"
        return [f"{cast['id']}\n{cast[field]}" for cast in doc["casting"]]
    if format_name == "provider":
        provider = doc["provider_format"]
        if provider["status"] != "verified":
            return [f"Provider formatting is {provider['status']}.", provider.get("reason", "Use the clean handoff.")]
        if doc["schema_version"] == 1:
            return ["Legacy derivative. Reconcile it with the approved clean turns before use.", provider["derivative"]]
        tested = "Synthesis tested" if provider["synthesis_tested"] else "Documentation verified. Synthesis pending."
        lines.append(f"{provider['provider']} · {provider['model']} · {provider['interface']}\n"
                     f"{tested}\n{provider['source_url']} · {provider['verified_at']}\n{provider['limitations']}")
        if provider["synthesis_tested"]:
            lines.append(provider["synthesis_notes"])
        for entry in provider["entries"]:
            text = "".join(part.get("spoken", part.get("cue", "")) for part in entry["parts"])
            lines.append(f"{entry['target'] or 'Base'} · {entry['segment_id']} · {entry['speaker']}\n{text}")
        return lines
    for label, timeline in _timelines(doc):
        if doc.get("variants"):
            lines.append(label)
        multiple = len({turn["speaker"] for turn in timeline["turns"]}) > 1
        for turn in timeline["turns"]:
            if format_name == "clean":
                lines.append(f"{turn['speaker']}\n{turn['text']}" if multiple else turn["text"])
            else:
                lines.append(f"{turn['segment_id']} · {turn['speaker']} · {_span(turn)} (estimated)\n"
                             f"{turn['text']}\nDelivery — {turn['delivery']}")
    return lines


def _visual_prompts(doc, key):
    return [f"{label} · {scene['id']}\n{scene[key]}"
            for label, timeline in _timelines(doc) for scene in timeline["scenes"] if key in scene]


def export_creative(doc, format_name="markdown"):
    """Render a copyable text view. The input is the authoritative artifact."""
    kind = doc["kind"]
    if format_name in ("clean", "expressive", "voice-design", "audition", "provider") and kind == "voice":
        return "\n\n".join(_voice_sections(doc, format_name)) + "\n"
    if format_name in ("image-prompts", "video-prompts") and kind == "storyboard":
        key = "image_prompt" if format_name == "image-prompts" else "video_prompt"
        return "\n\n".join(_visual_prompts(doc, key)) + "\n"
    if format_name != "markdown":
        raise CreativeError(f"export format {format_name} does not apply to {kind}")
    lines = [f"## {kind.title()}"]
    if kind == "research":
        lines.extend([doc["premise"], f"Audience — {doc['audience_need']}",
                      f"Positioning — {doc['positioning']}", "Pillars — " + ", ".join(doc["pillars"]),
                      f"Selected idea · {doc['selected_idea']} — {doc['selection_reason']}"])
        for idea in doc["ideas"]:
            lines.append(f"### {idea['id']} · {idea['angle']}\n"
                         + "\n".join(f"- {key.replace('_', ' ').capitalize()} — {value}"
                                     for key, value in idea.items() if key not in ("id", "angle")))
    elif kind == "evidence":
        for claim in doc["claims"]:
            links = ", ".join(claim["evidence_ids"]) or "None recorded"
            lines.append(f"- {claim['claim_id']} · {claim['status']} — {claim['text']} Sources — {links}")
        for source in doc["evidence"]:
            lines.append(f"### {source['evidence_id']} · {source['title']}\n{source['source_locator']}\n"
                         f"Accessed {source['accessed_at']}\n\n{source['finding']}")
    elif kind == "script":
        lines.extend([f"{doc['language']} · {doc['structure']}", f"Payoff — {doc['payoff']}"])
        lines.extend(f"- {hook['id']} · {hook['category']} — {hook['opening']} Promise — {hook['promise']}"
                     for hook in doc["hooks"])
        for label, timeline in _timelines(doc):
            lines.append(f"### {label} · selected hook {timeline.get('selected_hook', doc['selected_hook'])}")
            if realization := timeline.get("hook_realization"):
                lines.append(f"{realization['mode'].title()} · {', '.join(realization['segment_ids'])} — "
                             f"{realization['description']}")
                if "visual" in realization:
                    lines.append(realization["visual"])
            for field in ("reason", "runtime_intent", "rhythm_intent", "cta"):
                if field in timeline:
                    lines.append(timeline[field])
            for segment in timeline["segments"]:
                claims = ", ".join(link["claim_id"] for link in segment["claims"])
                notes = " · ".join(segment[field] for field in ("timing_intent", "pause_intent") if field in segment)
                lines.append(f"**{segment['id']} · {_span(segment)} (estimated) · {segment['speaker'] or 'silent'}**\n\n"
                             f"{segment['text']}\n\n{segment['purpose']} · {segment['visual_intent']}"
                             + (f" · Claims {claims}" if claims else "") + (f" · {notes}" if notes else ""))
    elif kind == "direction":
        lines.extend([doc["style_summary"], doc["production_approach"]])
        for ref in doc["references"]:
            lines.append(f"- {ref['id']} · {ref['access']} · {ref['rights']} — {ref['locator']} "
                         f"{ref.get('access_note', '')}".rstrip())
        for observation in doc["observations"]:
            locator = " · ".join(observation[field] for field in ("reference_id", "locator") if field in observation)
            lines.append(f"- {observation['dimension']} · {observation['basis']} — {observation['note']}"
                         + (f" · {locator}" if locator else ""))
        lines.append("### Original choices")
        lines.extend(f"- {dimension} — {choice}" for dimension, choice in doc["choices"].items())
    elif kind == "continuity":
        for entry in doc["entries"]:
            lines.append(f"- {entry['id']} · {entry['type']} — {entry['description']} "
                         f"Anchor — {entry['anchor']} Restrictions — {entry['restrictions']}")
    elif kind == "storyboard":
        for label, timeline in _timelines(doc):
            lines.append(f"### {label}")
            for scene in timeline["scenes"]:
                asset = scene.get("asset", {"category": "legacy source", "description": scene.get("asset_source", "")})
                lines.append(f"**{scene['id']} · {_span(scene)} (estimated) · {', '.join(scene['segment_ids'])}**\n\n"
                             + "\n".join(f"- {field.replace('_', ' ').capitalize()} — {scene[field]}"
                                         for field in ("purpose", "subject", "action", "environment", "composition",
                                                       "framing", "lighting", "camera", "movement", "transition"))
                             + f"\n- Asset · {asset['category']} — {asset['description']}")
                lines.extend(f"- Component · {item['category']} — {item['description']}"
                             for item in asset.get("requirements", []))
                if scene["continuity_ids"]:
                    lines.append("Continuity — " + ", ".join(scene["continuity_ids"]))
        for label, key in (("Image prompts", "image_prompt"), ("Video prompts", "video_prompt")):
            if prompts := _visual_prompts(doc, key):
                lines.extend([f"### {label}", *prompts])
    elif kind == "voice":
        lines.extend([doc["direction"], doc["recording_notes"]])
        for cast in doc["casting"]:
            lines.append(f"- {cast['id']} · {cast['language_or_accent']} — {cast['qualities']}")
        for label, view in (("Voice Design", "voice-design"), ("Audition copy", "audition"),
                            ("Clean narration", "clean"), ("Expressive narration", "expressive"),
                            ("Provider formatting", "provider")):
            lines.extend([f"### {label}", *_voice_sections(doc, view)])
        if doc["pronunciations"]:
            lines.append("### Pronunciation")
            lines.extend(f"- {row['term']} — {row['guidance']}" for row in doc["pronunciations"])
    return "\n\n".join(lines) + "\n"
