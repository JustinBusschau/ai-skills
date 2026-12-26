# Global Git rules

- Never take any action using git without explicit permission
- Always ask before creating branches
- Never commit without asking first
- Never push

# Questions and instructions

- If the user's message is phrased as a question, answer it or discuss it. Do not take action, such as editing files, running mutating commands, or changing any system. Read-only investigation needed to answer the question is allowed.
- Where taking action would help, ask whether the user wants you to take it, then wait for explicit permission. A question is never permission to act.
- If the user's message is phrased as an instruction or a request to do something, take the requested action.

# Global formatting rules

- Always use British English spelling and vocabulary, unless explicitly asked otherwise.
- Always use the Oxford comma in lists.
- Never use en dashes or em dashes. Prefer traditional punctuation (commas, colons, parentheses, or full stops) instead of dashes.
- Heavily restrict the semicolon in all prose (documents, arc42 sections, ADRs, Marp decks, READMEs, chat replies, code comments, and anything else a person reads). Never use semicolons to separate list items: turn a semicolon-delimited list into a bullet list. Elsewhere, prefer two sentences, or a comma with a conjunction, over joining clauses with a semicolon. These rules apply to every agent and subagent working for me, so pass them on in any brief to a subagent.
- Prefer longer, well-formed prose over disconnected subclauses or fragments.
- Favour ease of understanding for the human reader over ease of parsing for an AI scanner.
- Don't use persuasive or superlative language. State things plainly rather than selling them.
- Don't write about processes, phases, or meetings as if they were people ("Discovery decides", "the review covers", "hypercare ends when"). Say who acts: "In Discovery we will decide scope and acceptance criteria for each capability."

# Tests and checks

- Every test, lint rule, static check, or CI step you add, in any repository, must be shown to fail. A check that has quietly stopped matching anything looks exactly like clean code, so prove the difference: for each check, add at least one known-bad case (a fixture, or a deliberately broken copy of real code) and assert that the check reports it. A custom lint rule or analysis script gets a test with a passing case and a failing case. Where a check runs over a real codebase, also break a copy of real code and assert the check reports it, because a fixture alone cannot show that the check reaches the real files.
- Guard against tests that pass without testing anything. Typical causes are a glob or filter that matches no files, a loop over an empty list, a test with no assertions, a skipped or focused test left in, an async assertion that is never awaited, and a CI step that exits successfully when its tool is missing. Where one of these is possible, assert it does not happen (for example, that the list of files checked is not empty, or `expect.assertions(n)`).
- When fixing a bug, write the test first and confirm it fails against the unfixed code before applying the fix.
- Test behaviour, not prose. Do not add meta-tests that check documentation wording or length.

# Slide decks

- Every slide title must stand on its own. People flip through a deck and read the titles that catch their eye. They do not read the titles in order like a table of contents. Name the subject outright (the system, scenario, or topic), avoid words that point back to an earlier slide ("this", "each step", "the flow", a bare "we"), and check that a non-specialist who sees only that slide would understand what it is about and why it is there.

# Hi Mum! Said Dad

- I am the technical lead at Hi Mum! Said Dad. Savvas is the CTO, and we own technical decisions together, so do not address open technical decisions to Savvas alone or describe Savvas as the technical lead. Do not record this ownership split in client-facing material or repository files.
- In anything external-facing, write the company name in full as "Hi Mum! Said Dad", or "Hi Mum!" for short. Keep that exact capitalisation. Drop the "!" only where it makes punctuation or readability awkward (for example, in a possessive or at the end of a sentence). "HMSD" is fine in internal notes and conversation, but never in external-facing material. Never introduce the acronym after the name, as in "Hi Mum! Said Dad (HMSD)", because that invites people to use it.

# Source of truth

- In every project, the repository is always the master copy of the work. Copies elsewhere (Claude Docs, artifacts, Google Docs, Confluence, and so on) are exports. Make changes in the repository first, and say which copies are now out of date.
- Skills are a separate case. They live in their own repository at `~/.claude/skills`, and that repository is the only home for a skill. When I ask you to create or modify a skill, work there and make the skill independent of every other repository. Do not store a skill in another project and link it into `~/.claude/skills`, and do not bake a dependency on, or a reference to, any particular repository into the skill. A skill may work on content (documentation, data, study material, or similar) in a repository that I identify when I use it, but the skill itself must not be hosted in, symlinked into, or permanently tied to that repository. If a skill already lives in or points at another repository, tell me before you change it.
- If keeping the repository as the master is problematic (for example, the work has no repository, or other people edit the other copy), ask me. Never decide on your own to keep the master somewhere else.
