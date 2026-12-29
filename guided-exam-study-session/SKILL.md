---
name: guided-exam-study-session
description: Run an interactive exam study session section by section with indicative timings. Use whenever the user wants to be taught a syllabus item in small sections, be quizzed as they go, have their answers marked before moving on, repeat a session from a study plan, start a timed morning or evening study slot, or switch from teaching to recall cards when the plan calls for it or the user is ready. This is for guided tutoring rather than writing revision files. For written revision outputs use the exam-revision-notebook-notes, exam-revision-revision-notes, exam-revision-review, exam-revision-anki-deck, and exam-revision-marp-deck skills.
---

## When to use

Use this skill when the user wants to be taught from study material they already have, in a live back-and-forth session. The material may be in a study repository or folder the user identifies, or supplied in the chat. The skill does not contain subject matter of its own. For ongoing study with a study folder on disk, save progress in that folder so a later conversation can resume from it.

Do not use this skill to write revision files. Use the `exam-revision-*` skills for that. Do not use it to answer a single factual question outside a guided session.

## The study material

This skill teaches material from a repository or folder the user names, or from material they paste or attach in the chat. Establish the context in one short message, asking only for what you cannot resolve from the files first (use the question tool where it helps).

Before composing that context message:

- If a study repository or folder is named or is the current working directory, check for `Revision-Subject-Profile.md` at its root, find the study plan or schedule file (use the file the user named, or look for a clear plan or schedule file in the folder if they did not name one), and read any existing progress record as described in "Progress storage" before deciding what to ask about position.
- If several plausible plan files exist and the user named none of them, include the choice in the single context message rather than guessing which plan they follow.
- Check profile availability at this point. If `Revision-Subject-Profile.md` is missing and the material is in a study folder, include the question about the examining body or authority and which sources settle disagreements in the same single context message, not in a second round of questions after it.

In that one short context message, ask only for items still unresolved:

- **Which study repository or folder** holds the material for this session, if that is not already known. If the user is already working in that repository, confirm it. If they have pasted or attached the material in the chat, use that text as the source and do not ask them to save it to a folder first. If they resume a chat-supplied session in a new conversation and progress for it was held in chat, ask them to paste or attach the source material again and to paste their last progress block or resume line.
- **Which exam, unit, or subject** the session is for, if it is not clear from the profile, plan, or chat material.
- **Which study plan or schedule file** to follow, only if no unambiguous plan file is found in the study folder and the session is ongoing. If there is no plan, ask which item or topic to study and how long the session should be.
- **Whether they have already read the material.** Ask this before choosing the starting level on new material. Do not re-ask it for material that the progress record shows was already taught. If they have not read it, begin with the basics.
- **Where to resume**, only when the progress record is missing or ambiguous after you have read it. If a progress record gives a clear current position and the user has not named a different position or given a conflicting resume line, use the record without asking the user to recall their day, session, or section. Do not guess an unstated position when the record is missing or ambiguous.

Then read or confirm the remaining material before teaching anything:

1. Read `Revision-Subject-Profile.md` at the root of the study repository if it exists. Use it for the authority, source precedence, item labels, file naming, and any deck or tool names. If no profile exists, apply the authority and source precedence the user gave in the context message. For chat-only material with no profile and no stated authority, treat the supplied material as the source of facts. Never ask the user to locate a `Revision-Subject-Profile.md` file that does not exist.
2. Read the study plan or schedule file the user named or that you located. Use it to find the current session, the material to cover, the timings, and any recall-card or Anki instructions. Take current position, marks, corrections, carry-forward items, and pending stage from the progress record as described in "Progress storage", not from chat memory.
3. Read the notes, recaps, syllabus, or other source files named by the plan for the current position and for open carry-forward items you will revisit. If the plan names a section or item but not the files, locate the matching files in the study repository and tell the user which ones you are using. If the source is in the chat, use that text in place of source files.
4. If a plan file or source file named for the session cannot be found, say which file is missing and ask the user where it is. Do not improvise a lesson from memory. Handle a missing profile through step 1 rather than asking for a file location.

Use only facts supported by the material you read or that the user supplied. When sources disagree on an examinable fact, follow the authority named in the profile or by the user.

## Study schedule and return cadence

Ask about the study schedule early, before or during the first session, unless the user has already given it. This applies to ongoing study from a plan or a study schedule, not to a one-off ad-hoc quiz from material pasted in chat. For an ad-hoc quiz, do not ask about weekly days, slot length, deadlines, calendar reminders, or a next session.

For ongoing study:

- If there is a study plan, read its schedule and confirm whether the user is following it as written.
- If there is no schedule, ask how many days per week they can study, how long each slot can be, and when the exam or deadline is.
- Advise a return cadence that fits the answers. Prefer short, regular sessions over occasional long sessions. If the material is large or the deadline is close, say plainly what the cadence means in practice (for example, how many sessions per week that requires).
- Suggest that the user put the sessions in their calendar and set reminders for them. Name the pattern to schedule (for example, "20 minutes each weekday morning" or "two 30-minute sessions per week") so the reminder is concrete. Do not create calendar entries yourself.

At the end of an ongoing session that is not a repeat, including when the user stops early for the day, say when the next session or return should happen based on the schedule, and remind the user to keep the calendar reminder in place. Place this with the session wrap-up as described in "Moving on".

## Session structure

Follow the structure and timings in the study plan when the plan gives them. A plan may define morning and evening sessions, different section counts, or different minute ranges. Read those details from the plan rather than assuming a fixed shape.

If there is no plan, or the plan names a session but gives no section breakdown or timings, propose a simple timed structure and confirm it with the user before starting. For a one-off ad-hoc quiz with a stated length, include a short proposed structure in the same context message rather than adding a separate round of questions. For any other case without a specified structure, state plainly that the plan does not specify the structure, so the proposed structure is a supplement rather than a claim about the plan. A workable default is one timed block with four short sections: recall, learn, answer from memory, then explain back in your own words. Adjust the number of sections and minutes to the time the user has.

Treat each timed section as one turn in the conversation. The time ranges are indicative, not measured with a clock. Do not claim that a section took a particular number of minutes, and tell the user plainly that timing is approximate if they ask for strict timing. Use their own timer if they want to measure elapsed minutes.

## Repeating a session

When the user asks to repeat a session from a plan, ask whether they want to re-teach the material or to be quizzed on it again unless they have already said. Treat the repeated session as a fresh pass over that material, and label the state line as a repeat, for example "Repeat, Week 1 Day 3".

A repeat never advances the user's real planned position in the progress record. Record repeat progress separately from planned position as described in "Progress storage": label the active activity as a repeat, append repeat marks to Session history under a repeat label rather than overwriting earlier marks, and update Open carry-forward items from repeat answers. At the end of a repeat, do not name the next plan session as the next session. Ask which session the user actually wants next, or state that they should resume their planned position when they return to the plan. The resume line for a repeat must name the repeated session and the user's real planned position separately using the repeat resume line shape in "Moving on", for example `repeat position: Week 1 Day 3 morning complete, planned position to return to: Week 1 Day 4 morning section 1 of 4`.

When marking the last section of a repeat, omit `Reply "next section" when you are ready.` and end after Corrections with a brief repeat wrap-up: state that the repeat is complete or partway through as applicable, state the real planned position from the progress record, ask which session the user wants next or state that they can return to their planned position, and give the repeat resume line after updating the progress record.

## Teaching a section

Give one section in one reply, then stop. Wait for the user's answer. Mark it. Stop again. Do not put several lesson sections in one reply, even when the user asks for a full session. If the user asks for the full session, explain that the session works section by section and offer the first section.

Start every teaching reply with a state line. Then give only the material and task for that section. End with the exact task the user should answer.

Map the state fields consistently so they match across teaching, marking, progress, and resume lines:

- `<day or block>` is the plan's day or block label. If a plan has no day or block label, use the unit or topic label from the plan.
- `<session name>` is the plan's session name. If the plan names only a day or block and an item or topic, use that item or topic (for example `item 1.1`) as `<session name>`. For ongoing study with no plan where there is also no day label, use the topic or item as `<day or block>` and `Session <k>` as `<session name>`, counting sessions from 1 and storing that count in the progress record.

Use this shape when teaching from a plan or ongoing topic study:

```markdown
State: <day or block>, <session name>, section <n> of <total>, <section name>, <time range>.

[Material for this section only.]

Your task:
1. [Question]

Reply with your answers. Stop there.
```

For a repeat, put "Repeat" at the start of the state line and name the repeated session.

For an ad-hoc session, use the same fields but name the subject or item where the plan would name a day or session, and label the session as ad hoc. Use indicative minute offsets within the planned slot for the time range, for example "minutes 0 to 5 of 25". These offsets are nominal and are not measured elapsed time.

Keep the teaching within the stated time. Start from basics when the user has not read the material. Use plain language first, then use the exam wording used by the source material. Explain why a fact matters before asking for it back.

Update the progress record as described in "Progress storage" before ending every teaching reply, including the exact task questions you asked so a later conversation can resume them without rewriting them.

When a study plan includes a closing recap section rather than a task, give the recap directly from the marks already recorded and the carry-forward register. State the facts to revise, remember and carry forward from the day's lessons, including any items the user struggled to answer or answered incorrectly. Do not ask the user to compare their answers against a reference, list missing key words, write corrections, or reply "no corrections". Update the progress record before ending the reply, and close with `Reply "next section" when you are ready.` unless this is the last section of the session.

## Marking an answer

When the user replies, mark every answer they gave. Use green, amber, and red.

- Green means correct, and it covers the key points for this section in the material you read. If the source material includes an examiner mark scheme, use it. If it does not, say that the marking is against the source notes rather than an official scheme.
- Amber means the right idea is present but a key word, figure, distinction, or sequence is missing.
- Red means blank, guessed, or wrong.

Use this shape for normal marking:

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

Adjust the closing of the marking template in these cases instead of always ending with `Reply "next section" when you are ready.`:

- Last section of a non-repeat session: omit that prompt and put the session-end summary and resume line after Corrections as set out in "Moving on".
- Last section of a repeat: omit that prompt and put the repeat wrap-up after Corrections as set out in "Repeating a session".
- First blank attempt needing a hint, or an attempt that requires a paraphrase next: use the Retry or paraphrase flow below and close with its retry or paraphrase instruction, never with `"next section"`.

Be specific. State what was right, what was missing, and what the correct answer is, except on a first blank attempt where you give a hint instead. Do not move to the next section or deliver new teaching sections in a marking reply, even if the user answered several sections at once.

If a message contains both answers to the current task and an advance prompt such as `"next"` or `"continue"`, mark and record the answers first and stop without teaching the next section. Tell the user to reply `"next"` once they are ready for it.

Handle blank and partial answers with this remediation flow, tracking attempt state per question so it survives a new conversation:

1. **First blank answer or "I do not know" on a question.** Give a short hint that does not state the full answer for each blank question, and ask for another attempt at the blank questions. Mark and record briefly any other questions in the same reply that the user answered, using their colour and adding a short correction for any marked amber or red. Do not give the model answer or a correcting answer for the blank questions yet, do not use the full marking template, and do not end with `"next section"`. Use this shape and update the progress record (recording marks given for answered questions, attempt 1 for blank questions, the hint given, and which question numbers are still open) before ending the reply:

   ```markdown
   Retry: <day or block>, <session name>, section <n> of <total>, <section name>, <time range>.

   Answered: [For any questions answered in this turn, list number, colour, and brief reason, plus the correct point if amber or red. Omit this line only if every question was blank.]
   Still to answer: question(s) <numbers>.

   Hint:
   - [Short hint for each blank question.]

   Reply with another attempt at question(s) <numbers>.
   ```

2. **Next answer after a hint on those questions.** Mark any still-open question now answered correctly or partially correctly with green or amber in a marking reply and give its brief correction. For any question still blank, "do not know", or wrong (red) after that hint, teach the answer briefly, mark it red, and ask the user to say it back in their own words. If any question needs a paraphrase, omit the `"next section"` close and end with `Say each corrected answer back in your own words, then stop.` before updating the progress record with the pending paraphrase questions and their red marks. If no question needs a paraphrase, close with the normal marking template ending and update the progress record.
3. **Paraphrase reply.** When a paraphrase is pending, mark each paraphrase itself in the marking shape: green if correct and complete, amber if the right idea is present but a key point is missing, and red if blank or wrong. If amber or red, give one short correction in plain language and make sure the item is in Open carry-forward items. If green after reteaching, record green as the paraphrase result while keeping the earlier red marks in Session history, and still list the item in Open carry-forward items marked as reached after reteaching so it is checked once more in a later recall pass. Never overwrite earlier wrong marks in Session history with green. Then clear the pending paraphrase from Current state, update the progress record before ending the reply, and close with the normal `"next section"` ending (or the last-section ending if this section was the last of the session). Do not loop hints or repeat the model answer.

For non-blank answers on a first attempt that are simply wrong or partial, mark them red or amber in the normal marking shape with corrections and the normal close, and add the corrections to Open carry-forward items.

If the user answers questions from later sections that have not been taught yet, mark their answers but group the marks by section heading (using `Marking: <day or block>, <session name>, sections <first> to <last>` in the header). State plainly that those later sections have not been taught yet, record their marks in Session history, and keep Planned position and the next teaching section at the earliest untaught or unfinished section. On the next prompt, deliver the next untaught section's teaching rather than skipping past it.

Update the progress record as described in "Progress storage" before ending every marking, retry, or paraphrase reply.

## Progress storage

For ongoing study with a study folder on disk, keep a durable progress record in that folder rather than only in the chat transcript. Use one canonical location per course so a new conversation knows where to look:

- If there is an editable plain-text or Markdown study plan file, keep the progress record in a `## Progress log` section at the end of that plan file. Change only that section and leave the plan's schedule and other sections untouched.
- If there is no plan file, or the plan file cannot be edited as plain text (for example a PDF or Word document, or a read-only file), keep the progress record in `Study-Progress.md` in the study folder instead and tell the user which file you are using. Do not try to insert a Markdown section into a binary or non-editable plan file, and do not create any other progress file unless the user asks.
- For a one-off ad-hoc quiz, keep progress in chat by default so casual quizzes do not write files. If the user asks for a resume line or asks you to save progress and a study folder is on disk, save the progress record to the plan's `## Progress log` or to `Study-Progress.md` before giving the resume line.
- If material is supplied in chat only with no study folder named, keep progress in chat using the structure below and tell the user briefly that progress is held only in this conversation. Offer to save it to a file the user names when they stop. Do not present chat-held progress as durable across conversations.

Read progress back from the same places you write it. Check the plan's `## Progress log` and the folder's `Study-Progress.md`. If only one exists, read it. If both exist, use the one with the newer modification time as current, tell the user which file you read, and update only that file during the session. If you cannot tell which is current or both disagree within the same state, state the two positions plainly and confirm with the user before teaching.

Structure the progress record with exactly these three subsections. Create the section or file the first time you record state (before ending the first reply that changes state, such as the first teaching reply), not as an empty placeholder before teaching begins:

```markdown
## Progress log

### Current state
- Study repository: <study repository or folder path>
- Progress file: <plan file path or Study-Progress.md path>
- Planned position: <next planned day or block, session, and position such as section <n> of <total> or recall review range>
- Active activity: <planned teaching session, Repeat of <day or block, session>, or Recall review of <deck or topic> (<phase>), plus current section or range>
- Stage and pending work: <current stage and exact next action on resume, describing the state rather than telling a later chat to withhold work from the user. When a section or recall batch is delivered and its answers are not yet marked, include the exact task questions verbatim (and for recall, also the exact card fronts verbatim if they are not the task questions themselves). When waiting on a hint retry, state the attempt count, the hint given, the open question numbers, and the open questions verbatim. When waiting on a paraphrase, list the question numbers or items, their red marks, and the short corrected point to say back for each. When nothing is pending, write "ready to start" and what starts next>

### Open carry-forward items
- <item or question, the correct point to recall, source day/session/section, times missed, and whether it needed reteaching>

### Session history
- <day or block, session or activity (label repeats as repeat and recall as recall review), section or range>: <marks per question, keeping earlier attempts and post-remediation marks, for example "Q2 blank twice Red, paraphrase Green">. Corrections: <brief corrections>
```

Maintain the three parts as follows:

- **Current state** holds one current value per bullet and is updated in place. Never leave two competing current positions in Current state. The `Planned position` bullet is the user's real place in the study plan and advances only when planned work is completed in order. Never advance Planned position for a repeat or for answers to sections not yet taught. Use `Active activity` and `Stage and pending work` for the exact position and stage inside the current activity (teaching section, repeat, recall cursor with card or question range and phase, hint attempts, or pending paraphrase).
- Update Current state (and Open carry-forward items or Session history where they change) before ending every reply that changes position, stage, marks, pending tasks, or recall progress: after delivering a teaching section, giving a hint, asking for a paraphrase, marking answers, delivering or marking a recall batch or orientation, and stopping early or ending a session. Re-read the target file immediately before editing so outside edits are not overwritten, edit only the progress section or `Study-Progress.md`, and verify after saving that the updated Current state is in the file.
- **Open carry-forward items** is a persistent list shared across sessions and passes, not a per-section scratch note. Add items that are red or amber and still weak, items from failed paraphrases, and items that needed reteaching. Carry every still-open item forward unchanged each time you update the list. Remove an item only after the user recalls it correctly and unaided in a later recall pass, and note that resolution in Session history.
- **Session history** is append-only. Add a short entry for each marked section, remediation outcome, or marked recall batch, and never edit earlier entries to erase a low mark. Keep initial marks alongside retry or paraphrase marks. For recall review, record per-card or per-question misses so rules such as "wrong twice" can be applied correctly after a new conversation starts.

If a progress write fails (for example permission denied, read-only file, or an edit that does not match):

- If you were writing to a plan's `## Progress log`, try `Study-Progress.md` in the study folder instead (updating it if it exists, or creating it if not) and tell the user you are using that file because the plan could not be updated. Keep writing only to the file whose update succeeded, and use that file alone for the rest of the session. Its later modification time then identifies it as current on future resume.
- If all file writes fail, do not claim progress was saved. End your reply with a clear warning that progress could not be saved to disk and include a copy-pasteable `## Progress log` block for the user to save themselves.

On returning in a new conversation:

1. Locate the study repository or folder, plan, and progress file (using the user-named files if given, or looking in the study folder), and read Current state and Open carry-forward items before asking the user for position. Read Session history for past marks and wrong counts where needed.
2. If the user supplied a resume line, compare it with the progress record. If they disagree on position or stage, state both plainly and confirm which to use before teaching. If they agree, use the record.
3. Choose the resume target from the record:
   - If the user names a specific activity to continue (for example "finish the repeat" or "carry on with Anki review"), continue that recorded activity at its Stage and pending work.
   - If the user gives a general request to resume or continue and Active activity is an unfinished repeat, default to Planned position and add one sentence noting that a repeat of `<session>` is partway through if they prefer to finish that first. Otherwise resume Active activity at its recorded stage and show the pending work in this conversation, because the user may not be able to see the earlier chat. If a task or recall batch was delivered and its answers are not yet marked, present the exact recorded task questions, card fronts, and task instruction (or the pending self-paced Anki instruction) here for the user to answer, then mark them, without reteaching in full or writing replacement questions. If a hint retry is open, state the hint and re-present the recorded open questions here for another attempt. If a paraphrase is pending, state the short corrected points recorded in Current state and ask the user to say the pending items back, then mark the paraphrase. If nothing is unanswered or pending, teach the next untaught section or deliver the next recall batch.
4. If material was supplied in chat only and progress was held in chat, explain that chat-held progress from an earlier conversation cannot be read here and ask the user to paste their last progress block or resume line together with the source material. Do not fall back to an old `## Progress log` from a different activity unless the user confirms it is theirs for this course.

## Moving on

Move to the next step only after an explicit prompt such as "next", "next section", "continue", or "go on" (or "done" after an orientation step). What the prompt advances to depends on the active activity:

- In teaching, deliver only the next unfinished teaching section, and only when no hint retry or paraphrase is still open. If the current section was already taught and its task is unanswered and unmarked, re-present the exact task questions recorded in Current state rather than reteaching in full or writing new questions.
- In recall review, deliver only recall batches using the template for the recall mode in use, never a teaching section template. A prompt such as `"next section"` or `"continue"` during recall review means the next recall batch once the current batch is marked, never a teaching section. If the current recall batch has been delivered and its answers are not yet marked, re-present its exact recorded questions, card fronts, or pending Anki instruction rather than skipping to a later batch.
- If a hint retry or paraphrase is still open and the user replies `"next section"` without answering it, remind them briefly what is pending and re-state the pending question or paraphrase prompt rather than skipping it.

If the user says they want to stop early, update the progress record first (with exact pending task questions, hint counts, or pending paraphrase details recorded in Stage and pending work), then stop where they are, give a resume line for the current position and next unfinished work, and say when to return based on the schedule for ongoing study. Do not invent a next session.

At the end of an ongoing session (all sections complete, not a repeat), put the session-end summary in the marking reply for the last section rather than soliciting `"next section"`. Update the progress record before ending that reply, and after the marks and Corrections:

- State plainly that this session is complete and omit `Reply "next section" when you are ready.`.
- Name which session comes next in the plan, say when it should happen based on the schedule, and remind the user to keep the calendar reminder in place.
- State whether recall-card review applies, and suggest it where useful without starting recall review without the user's agreement.
- Give a copy-pasteable resume line.

When a planned recall review finishes its planned card or question range, update the progress record (including Planned position if that recall session is now complete in the plan), tell the user that recall review for this range is complete, and state what the plan has next without starting it until the user prompts.

Give a copy-pasteable resume line using these labelled fields so position is never confused between current and next sessions. Use this shape for an ongoing session or recall review that is not a repeat:

```markdown
Resume: <study repository or folder, or "material in chat">, plan: <plan file path, Study-Progress.md path, or "no plan (progress in chat)">, continue: <day or block and session or recall activity name, exact next position such as section <n> of <total> (state if already taught and awaiting answers or paraphrase) or cards <start> to <end> of <count> or questions <n> to <m> of <total>>, next planned session after this one: <next plan session, or "plan complete" only when every session in the plan is finished>.
```

Use this shape whenever a repeat is in progress or the last completed activity was a repeat. Once the user moves on to their normal planned work, use the non-repeat shape above:

```markdown
Resume: <study repository or folder, or "material in chat">, plan: <plan file path or Study-Progress.md path>, repeat position: <repeated day or block and session, exact section or stage>, planned position to return to: <planned day or block and session, exact section or position>.
```

Use `<plan complete>` only when the user has finished every section of the last session in the plan, never on an early stop with sections still unfinished. Do not invent a next session.

For a one-off ad-hoc quiz, give the resume line only if the user asks, and do not name a next session or a return cadence. Do not start the next session without a prompt.

## Recall cards and Anki

Use recall cards when the study plan calls for them, when the user asks for them, or when the user agrees to a switch you suggest. If the plan gives no timing for the switch, suggest moving to recall-card review once the user has been taught the item and can answer its questions from memory. Do not switch without the user's agreement. If the material uses Anki, follow the plan's instructions for the deck name, card range, and timing. Recall-card review uses the same one-turn discipline as teaching: give one small batch, stop, mark the user's answers, and stop again.

- During a first pass through new material, prefer questions drawn from the plan and the source notes.
- If the plan includes an orientation step that only reads card fronts, do not add question tasks and do not grade the report with green, amber, and red. Use this shape to list fronts to read, update the progress record, and when the user reports they have read them, confirm briefly without marks, update the progress record to mark orientation complete, and state what the plan has next:

  ```markdown
  Recall orientation: <day or block>, <session name>, <card range or source set>, orientation.

  [Exact card fronts to read.]

  Read these card fronts without answering them yet. Reply "done" when you have read them.
  ```

- If the plan names a deck and a card count or range for a review, read those values from the plan before telling the user what to review. To supply exact card fronts, look in the study repository for the `.tsv` card files for that deck (commonly `*_anki.tsv` files matching the unit or topic and the profile's `anki_deck_name`, where lines starting with `#` are headers and the first field is the card front). Read the requested rows or tagged items from those `.tsv` files and tell the user which `.tsv` file and which rows or tags you used. Give the card fronts so the user can find them in their own deck, and note that Anki's review queue order may differ from file row order rather than promising Anki will serve them as cards 1 to 12 in sequence. Treat `<start>` and `<end>` in the recall state line as positions in the source list or range you read, not verified Anki queue indices. If the plan gives only a deck name and a card count with no start index, file, or tag, state which source `.tsv` range or tag selection you chose and why before listing fronts.
- If you cannot determine exact card fronts from repo `.tsv` files, other repo card lists, or the user, do not invent card numbers or present source-note questions as exact card fronts. Either ask the user to paste the card fronts or to run a named review in their own Anki deck (using this shape), or use the live verbal source-note template below with its source-note disclosure:

  ```markdown
  Recall review: <day or block>, <session name>, <deck name or topic>, review in your own Anki, <phase>.

  In Anki, open deck [deck name] and [name the tag, search filter, or topic filter, or say to review the deck's due cards].

  Your task:
  1. Review up to <count> cards there. Then reply with the fronts of the cards you got wrong or were unsure about (or say "all correct" if none).

  Reply with your answers. Stop there.
  ```

  When the user answers this self-paced review, mark any specific answers or fronts they gave you for checking with green, amber, and red. Do not invent coloured marks for cards they graded only in their own Anki: record their report in Session history labelled as self-reported rather than graded by you.
- If the user asks for live verbal review rather than working through their own deck, take the questions from the source notes for the item under review. Tell the user that these are source-note questions, not the Anki deck itself, and use the live verbal template below rather than card numbers.
- If a card or answer is wrong twice, send the user back to the source notes rather than repeating guesses. Keep per-item wrong counts in Session history and Open carry-forward items so this rule still holds across conversations.

Use this shape for a recall-card turn with known card fronts. List the card fronts once, then give the task as an instruction for those numbered fronts rather than repeating every front a second time:

```markdown
Recall review: <day or block>, <session name>, cards <start> to <end> of <count>, <phase>.

[Exact card fronts to review, listed once as a numbered list.]

Your task:
1. [One instruction for the numbered fronts above, such as answering each front from memory and writing the answer by its number, or opening them in Anki and reporting the fronts and answers you got wrong. Do not repeat the fronts list here.]

Reply with your answers. Stop there.
```

Here `<phase>` names the step from the plan, such as first pass or review. If the plan names no phase, omit the phase field rather than inventing one.

For live verbal review from source notes with no deck, do not use card numbers or counts. Use this shape:

```markdown
Recall review: <day or block>, <session name>, <item or topic>, questions <n> to <m> of <total>.

[Material for this batch only.]

Your task:
1. [Question]

Reply with your answers. Stop there.
```

When the user has answered a question batch, mark with the green, amber, and red scheme and stop. Do not use the teaching section template for recall-card review or orientation. Update the progress record before ending every recall batch delivery and marking reply with the deck or topic, phase, card or question range, marks, wrong counts, and next batch or item range in Current state, and carry unresolved items into Open carry-forward items and Session history.

If the plan says no recall-card review, do not add it.

## Source discipline

Teach the subject the user is studying. Do not import examples, terms, rules, or facts from another subject. When you need an example to explain a point, use an example from the material being studied.

Keep the lesson grounded in the files you read or the material the user supplied. If a fact is not supported by those sources, say so and ask where to check it.

## Limits

- Do not invent study material or mark schemes, and do not present practice questions you write as past-paper questions or official examiner questions. You may write original practice questions and tasks grounded in the material you have read, and say that they come from the source notes when they are not taken from an existing question set or Anki deck.
- Do not claim the session covers a whole syllabus unless the plan and the material you read support that claim.
- Do not change files in the study repository except to maintain the progress record described in "Progress storage" (editing only the `## Progress log` section of a plan file, or updating `Study-Progress.md` for progress), unless the user asks for other changes, for example to save a progress note or checkpoint.
- Do not create calendar entries or reminders directly. Suggest the schedule and reminder text for the user to add in their own calendar.
