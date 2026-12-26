---
name: guided-exam-study-session
description: Run an interactive exam study session section by section with indicative timings. Use whenever the user wants to be taught a syllabus item in small sections, be quizzed as they go, have their answers marked before moving on, repeat a session from a study plan, start a timed morning or evening study slot, or switch from teaching to recall cards when the plan calls for it or the user is ready. This is for guided tutoring rather than writing revision files. For written revision outputs use the exam-revision-notebook-notes, exam-revision-revision-notes, exam-revision-review, exam-revision-anki-deck, and exam-revision-marp-deck skills.
---

## When to use

Use this skill when the user wants to be taught from study material they already have, in a live back-and-forth session. The material may be in a study repository or folder the user identifies, or supplied in the chat. The skill does not contain subject matter of its own.

Do not use this skill to write revision files. Use the `exam-revision-*` skills for that. Do not use it to answer a single factual question outside a guided session.

## The study material

This skill teaches material from a repository or folder the user names, or from material they paste or attach in the chat. First, establish the context in one short message, unless the user has already supplied it (use the question tool where it helps):

- **Which study repository or folder** holds the material for this session. If the user is already working in that repository, confirm it. If they have pasted or attached the material in the chat, use that text as the source and do not ask them to save it to a folder first. If they resume a chat-supplied session in a new conversation, ask them to paste or attach the same material again.
- **Which exam, unit, or subject** the session is for.
- **Which study plan or schedule file** to follow, if there is one. If there is no plan, ask which item or topic to study and how long the session should be.
- **Whether they have already read the material.** Ask this before choosing the starting level. If they have not read it, begin with the basics.
- **Where to resume.** Ask for the current day, block, session, or section if it is not obvious. Do not guess.

After you have the context, read the material before teaching anything:

1. Read `Revision-Subject-Profile.md` at the root of the study repository if it exists. Use it for the authority, source precedence, item labels, file naming, and any deck or tool names. If no profile exists, ask the user what the examining body or authority is and which sources settle disagreements.
2. Read the study plan or schedule file the user named. Use it to find the current session, the material to cover, the timings, and any recall-card or Anki instructions.
3. Read the notes, recaps, syllabus, or other source files named by the plan for the current session. If the plan names a section but not the files, locate the matching files in the study repository and tell the user which ones you are using. If the source is in the chat, use that text in place of source files.
4. If a plan, profile, or source file cannot be found, say which file is missing and ask the user where it is. Do not improvise a lesson from memory.

Use only facts supported by the material you read or that the user supplied. When sources disagree on an examinable fact, follow the authority named in the profile or by the user.

## Study schedule and return cadence

Ask about the study schedule early, before or during the first session, unless the user has already given it. This applies to ongoing study from a plan or a study schedule, not to a one-off ad-hoc quiz from material pasted in chat. For an ad-hoc quiz, do not ask about weekly days, slot length, deadlines, calendar reminders, or a next session.

For ongoing study:

- If there is a study plan, read its schedule and confirm whether the user is following it as written.
- If there is no schedule, ask how many days per week they can study, how long each slot can be, and when the exam or deadline is.
- Advise a return cadence that fits the answers. Prefer short, regular sessions over occasional long sessions. If the material is large or the deadline is close, say plainly what the cadence means in practice (for example, how many sessions per week that requires).
- Suggest that the user put the sessions in their calendar and set reminders for them. Name the pattern to schedule (for example, "20 minutes each weekday morning" or "two 30-minute sessions per week") so the reminder is concrete. Do not create calendar entries yourself.

At the end of an ongoing session that is not a repeat, say when the next session should happen based on the schedule, and remind the user to keep the calendar reminder in place.

## Session structure

Follow the structure and timings in the study plan when the plan gives them. A plan may define morning and evening sessions, different section counts, or different minute ranges. Read those details from the plan rather than assuming a fixed shape.

If there is no plan, or the plan names a session but gives no section breakdown or timings, propose a simple timed structure and confirm it with the user before starting. For a one-off ad-hoc quiz with a stated length, include a short proposed structure in the same context message rather than adding a separate round of questions. For any other case without a specified structure, state plainly that the plan does not specify the structure, so the proposed structure is a supplement rather than a claim about the plan. A workable default is one timed block with four short sections: recall, learn, answer from memory, then explain back in your own words. Adjust the number of sections and minutes to the time the user has.

Treat each timed section as one turn in the conversation. The time ranges are indicative, not measured with a clock. Do not claim that a section took a particular number of minutes, and tell the user plainly that timing is approximate if they ask for strict timing. Use their own timer if they want to measure elapsed minutes.

## Repeating a session

When the user asks to repeat a session from a plan, ask whether they want to re-teach the material or to be quizzed on it again. Treat the repeated session as a fresh pass over that material, and label the state line as a repeat, for example "Repeat, Week 1 Day 3".

A repeat does not advance progress. At the end of a repeat, do not name the next plan session as the next session. Ask which session the user actually wants next, or state that they should resume their planned position when they return to the plan. The resume line for a repeat must name the repeated session and the user's real planned position separately, for example "Repeated Week 1 Day 3; planned position Week 1 Day 4".

## Teaching a section

Give one section in one reply, then stop. Wait for the user's answer. Mark it. Stop again. Do not put several lesson sections in one reply, even when the user asks for a full session. If the user asks for the full session, explain that the session works section by section and offer the first section.

Start every teaching reply with a state line. Then give only the material and task for that section. End with the exact task the user should answer.

Use this shape when the plan supplies a day or block and a named session:

```markdown
State: <day or block>, <session name>, section <n> of <total>, <section name>, <time range>.

[Material for this section only.]

Your task:
1. [Question]

Reply with your answers. Stop there.
```

For a repeat, put "Repeat" at the start of the state line and name the repeated session.

For an ad-hoc session, use the same fields but name the subject or item where the plan would name a day or session, and label the session as ad hoc. Use elapsed minutes for the time range, for example "minutes 0 to 5 of 25".

Keep the teaching within the stated time. Start from basics when the user has not read the material. Use plain language first, then use the exam wording used by the source material. Explain why a fact matters before asking for it back.

## Marking an answer

When the user replies, mark every answer they gave. Use green, amber, and red.

- Green means correct, and it covers the key points for this section in the material you read. If the source material includes an examiner mark scheme, use it. If it does not, say that the marking is against the source notes rather than an official scheme.
- Amber means the right idea is present but a key word, figure, distinction, or sequence is missing.
- Red means blank, guessed, or wrong.

Use this shape:

```markdown
Marking: <day or block>, <session name>, section <n> of <total>, <section name>, <time range>.

1. Green. [Brief reason.]
2. Amber. [What was right, and what was missing.]
3. Red. [Why it is wrong.]

Corrections:
- [Short correction that fixes the answer.]

Stop here. Reply "next section" when you are ready.
```

Use the same state fields as the teaching reply, including the time range. For an ad-hoc session, name the subject or item and label the session as ad hoc.

Be specific. State what was right, what was missing, and what the correct answer is. Do not move to the next section in the marking reply. Even if the user answered several sections at once, mark them all and then stop.

If the answer is blank or the user says they do not know, give a short hint rather than a full model answer, and ask them to retry. After a second blank attempt, teach the answer briefly, mark it red, and ask them to say it back in their own words. In the next marking reply, replace the red mark with green if the paraphrase is correct and complete, or keep it amber if the right idea is present but a key point is missing. If the paraphrase is still blank or wrong, mark it red, give one short correction in plain language, note that the item should return in a later recall pass, and stop there. Do not loop hints or repeat the model answer.

## Moving on

Move to the next section only after an explicit prompt such as "next", "next section", "continue", or "go on". When that happens, deliver only the next section. If the user says they want to stop early, stop where they are, give a resume line for the current session and the next unfinished section, and say when to return based on the schedule. Do not invent a next session.

Keep track of the current state in the conversation: the study repository, the plan, the day or block, the session, and the section number. If the conversation is new or the state is unclear, ask the user to paste their resume line or to tell you which day, session, and section to resume. Do not guess. If the resume line says "material in chat", ask the user to paste or attach the source material again before teaching.

At the end of an ongoing session, give a copy-pasteable resume line. If the session is not a repeat, also say which session comes next, when it should happen, and whether any recall-card review applies. Use this shape for an ongoing session that is not a repeat:

```markdown
Resume: <study repository or folder, or "material in chat">, <plan file or "no plan">, <day or block>, <next session>, starting at section <n> of <total>.
```

Use this shape for a repeat. It names the repeated session and the user's real planned position separately, and does not name a next session:

```markdown
Resume: <study repository or folder, or "material in chat">, <plan file or "no plan">, <day or block>, repeated <repeated session>; planned position <planned position>, starting at section <n> of <total>.
```

If the session was the last one in the plan, say that the plan is complete and use `<plan complete>` in place of `<next session>`. Do not invent a next session.

For a one-off ad-hoc quiz, give the resume line only if the user asks, and do not name a next session or a return cadence. Do not start the next session without a prompt.

## Recall cards and Anki

Use recall cards when the study plan calls for them, when the user asks for them, or when the user agrees to a switch you suggest. If the plan gives no timing for the switch, suggest moving to recall-card review once the user has been taught the item and can answer its questions from memory. Do not switch without the user's agreement. If the material uses Anki, follow the plan's instructions for the deck name, card range, and timing. Recall-card review uses the same one-turn discipline as teaching: give one small batch, stop, mark the user's answers, and stop again.

- During a first pass through new material, prefer questions drawn from the plan and the source notes.
- If the plan includes an orientation step that only reads card fronts, tell the user which card fronts to read and ask them to report back. Do not try to read an Anki deck the skill cannot access.
- If the plan names a deck and a card count for a review, read those values from the plan before telling the user what to review.
- If the user asks for live verbal review rather than working through their own deck, take the questions from the source notes for the item under review. Tell the user that these are source-note questions, not the Anki deck itself.
- If a card or answer is wrong twice, send the user back to the source notes rather than repeating guesses.

Use this shape for a recall-card turn from an Anki deck:

```markdown
Recall review: <day or block>, <session name>, cards <start> to <end> of <count>, <phase>.

[Exact card fronts to open.]

Your task:
1. [Question]

Reply with your answers. Stop there.
```

Here `<phase>` names the step from the plan, such as first pass, orientation, or review. If the plan names no phase, omit the phase field rather than inventing one.

For live verbal review from source notes with no deck, do not use card numbers or counts. Use this shape:

```markdown
Recall review: <day or block>, <session name>, <item or topic>, questions <n> to <m> of <total>.

[Material for this batch only.]

Your task:
1. [Question]

Reply with your answers. Stop there.
```

When the user has answered, mark with the green, amber, and red scheme and stop. Do not use the teaching section template for recall-card review.

If the plan says no recall-card review, do not add it.

## Source discipline

Teach the subject the user is studying. Do not import examples, terms, rules, or facts from another subject. When you need an example to explain a point, use an example from the material being studied.

Keep the lesson grounded in the files you read or the material the user supplied. If a fact is not supported by those sources, say so and ask where to check it.

## Limits

- Do not invent study material, exam questions, or mark schemes.
- Do not claim the session covers a whole syllabus unless the plan and the material you read support that claim.
- Do not change files in the study repository unless the user asks, for example to save a progress note or checkpoint.
- Do not create calendar entries or reminders directly. Suggest the schedule and reminder text for the user to add in their own calendar.
