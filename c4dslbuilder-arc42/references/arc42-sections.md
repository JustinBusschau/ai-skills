# What each arc42 section holds

This is guidance for a high-level architecture design: enough for a client, a delivery team, and a reviewer to understand and challenge the design, without the detail of a full specification. Each section is one file in its numbered folder, starting at `##`.

## overview.md

A status note if the document is a draft (date, sources, and anything to strip before it goes outside), a few paragraphs saying what the system is and what is proposed, and a table of the twelve sections with one line each. Keep it to a page.

## 01 Introduction and goals

- **1.1 Requirements overview.** The capabilities the system must provide, as a table with the source of each (for example an RFP section). Not every requirement, only the ones that shape the architecture.
- **1.2 Quality goals.** The three to five quality goals that drive the architecture, in priority order, each with what it means for this system.
- **1.3 Stakeholders.** Who has an interest in the architecture and what that interest is.

## 02 Architecture constraints

Technical, organisational, and regulatory constraints, each with its background or source. Separate them into sub-sections if there are more than a handful.

## 03 Context and scope

- **3.1 Business context.** The system context diagram and a table of each external person or system, its role, and what crosses the boundary.
- **3.2 Technical context.** Channels and protocols: what talks to what, how, and anything notable about each link.

## 04 Solution strategy

The few fundamental decisions, a table showing how they meet each quality goal, and what is deliberately excluded and why. Link to ADRs rather than repeating their reasoning.

## 05 Building block view

- **5.1 Level 1.** The container diagram and a table of each building block, its responsibility, and its technology.
- **5.2 onwards.** A level-2 view of the containers where the important design decisions sit. Skip containers that are simple.

## 06 Runtime view

The scenarios that matter most: the main user journeys, the ones that test the quality goals, and failure cases. Use dynamic views from the DSL for the important ones and prose for the rest.

## 07 Deployment view

The deployment diagram and a table of nodes, the environments, infrastructure as code and account ownership, and backup and recovery. Mark targets that are not yet agreed.

## 08 Cross-cutting concepts

Concepts that apply across building blocks, such as security, logging and monitoring, identity, data and content models, accessibility, internationalisation, privacy, testing, and exit or portability. Include only the ones that matter for this system.

## 09 Architecture decisions

A table of recorded ADRs with their status, and a table of decisions still to make, with the options and what each depends on. The ADRs themselves stay in the ADR folder.

## 10 Quality requirements

- **10.1 Quality tree.** Each quality goal refined into more specific qualities.
- **10.2 Quality scenarios.** Testable scenarios with an expected response. Mark any figure that is a proposal rather than an agreed target.

## 11 Risks and technical debt

A table of risks with their effect and mitigation, then any technical debt with a plan to remove it.

## 12 Glossary

Terms and acronyms a non-specialist reader would not know, defined in plain language.
