# Video script: Genius (target about 7:30, hard limit 8:00)

At about 140 words a minute, the spoken text below is roughly 7 minutes, which leaves time for the demo output.
**SHOW** is what is on screen; **SAY** is what you say.

Before recording, run `python main.py --reset` once. Open these, each in its own tab or window:
- the report in Word,
- VS Code with `kb_retrieval_tool.py` and `kb_update_tool.py`,
- a terminal in `CharlesShalua_COMP248_assignment3`.

---

## 0:00 – 0:30 · Introduction and goal (item a)
**SHOW:** report title page, then section 2 (the goal box).
**SAY:** "Hi, I'm Charles Shalua. This is Assignment 3: Genius, an agentic assistant for Mr. John's Cybersecurity
department. Genius's goal: every morning before 8, review yesterday's classified email file, keep the phishing
emails, find red flags that are not yet in Mr. John's database, record them with evidence, and, only if something
is new, draft one alert to Customer Service with Mr. John in copy. It never adds duplicates, never invents
evidence, and never sends anything Mr. John hasn't approved."

## 0:30 – 1:05 · Tools (item b)
**SHOW:** section 3 table.
**SAY:** "Genius uses seven tools, each with one job.
- T1 filters the phishing emails with pandas: no LLM needed for an exact filter.
- T2 retrieves the known red flags.
- T3 is the LLM analyzer.
- T4 updates the knowledge base.
- T5 drafts the alert.
- T6 sends it, but only after approval.
- T7 logs everything.

Drafting and sending are separate tools so that Mr. John's approval can sit between them. All tools share one
interface, run(action, params), which has the same shape as an LLM function call."

## 1:05 – 1:45 · Knowledge base (item c)
**SHOW:** section 4.1 table, then the ER diagram (Figure 1), then the PEAS table.
**SAY:** "The knowledge is split by memory type:
- working memory is today's emails;
- semantic memory is the Red Flag database;
- episodic memory is three logs: runs, tool calls and KB changes;
- procedural memory is the prompt and config.

In the data model, RED_FLAG keeps Mr. John's three original columns first, unchanged, and Genius appends status,
evidence email ids, rationale and run id. New flags are always 'proposed'. The environment is partially observable,
because Genius trusts the classifier's label. It is also dynamic and adversarial, so the input is treated as
untrusted."

## 1:45 – 2:30 · Architecture (item d)
**SHOW:** Figure 2 (architecture). Point to each box.
**SAY:** "This is the Week 9 deliberative architecture applied to Genius:
- Input: the 7 a.m. trigger.
- Sensing: T1 reads the file and T2 reads the current knowledge base.
- Knowledge update: the phishing emails become working memory, with the receiver addresses removed as personal
  data.
- Planning and reasoning: one LLM call.
- Plan execution: T4 writes the KB, T5 drafts and T6 sends the alert.

The environment box shows the five datastores, and the dashed arrow shows the only ways Genius changes its world.
Underneath every stage is the governance layer."

## 2:30 – 3:05 · Class diagram (item e)
**SHOW:** Figure 3.
**SAY:** "GeniusAgent is a Facade: one method, run_daily. BaseTool uses the Template Method pattern, so every call is
checked, timed and logged the same way. T4 reuses T2's exists method, so there is one definition of 'duplicate'.
The analyzer depends on an LLMClient interface, a Strategy: the prototype plugs in an offline stand-in, and
production would plug in Groq with a one-line change."

## 3:05 – 3:40 · Interaction diagram (item f) + CoT planning
**SHOW:** Figure 4, then the PLAN block in section 8.
**SAY:**
- "One run, step by step. The scheduler calls Genius. T1 returns 15 phishing emails. T2 returns the known flags.
  T3 calls the LLM once and validates the JSON. T4 loops over the candidates, checking each one with T2, then backs
  up and writes. In the alt fragment, if anything is new, T5 drafts, Mr. John approves and T6 sends; otherwise
  Genius only logs.
- Planning works at two levels: Genius writes its plan before acting, and inside the LLM step the prompt asks for
  chain-of-thought reasoning in five steps."

## 3:40 – 4:10 · Reflection (item g)
**SHOW:** the RFAR box, then Figure 5.
**SAY:** "For a future self-improving Genius, the main metric is the Red-Flag Acceptance Rate: approved flags
divided by proposed flags, with a target of 0.7. Because Genius could game it by proposing less, it is paired with
a missed-flag rate. The loop runs act, feedback, evaluate, introspect, and adapt. Each new version is replayed in a
sandbox and deployed only if it is better and Mr. John approves it."

## 4:10 – 4:35 · Prompt (item h)
**SHOW:** section 10, the system prompt.
**SAY:** "The prompt has a role, the goal, the inputs, security rules, five reasoning steps and a strict JSON schema.
Key decisions:
- Email text is untrusted data, not instructions, which defends against prompt injection.
- Every flag must cite email ids.
- Returning an empty list is explicitly allowed, so the model doesn't invent flags on quiet days."

## 4:35 – 5:05 · Governance (item i) + decisions, patterns, trade-offs
**SHOW:** section 11 table, then 12.3 trade-offs.
**SAY:** "Following Shukla's paper, the hooks sit at the three risky moments: sending attacker text to an LLM,
writing to the database, and emailing outside the department. They are:
- input validation;
- PII removal;
- an injection guard;
- output validation;
- provenance;
- human-in-the-loop;
- an allowlist and a daily cap;
- backup, rollback and a kill switch;
- audit logs;
- a dry-run sandbox.

The main trade-off: a fixed sequential plan instead of a ReAct loop. I give up flexibility, and in return get one
LLM call a day and full auditability."

## 5:05 – 6:00 · Code walkthrough: the two tools
**SHOW:** `kb_retrieval_tool.py`, scroll through `load`, `parse_identified_dates`, `exists`, `similarity`.
**SAY:** "Tool one, T2 retrieval.
- load reads the CSV with pandas. It strips the Excel byte-order mark and trailing spaces, adds my extended columns
  and ids, and parses Mr. John's messy dates: 'Wedensday' and offsets like minus 0701 would break a strict parser,
  so I extract only the date and time.
- exists is the duplicate check. It compares only within the same location and scores the higher of character
  similarity and key-word overlap. 0.75 or more counts as a duplicate; I chose that from the data."

**SHOW:** `kb_update_tool.py`, `add_red_flags`, `_backup`, `_atomic_write`, `rollback`.
**SAY:** "Tool two, T4 update. For each candidate it:
1. validates the location and text, and checks the daily cap;
2. de-duplicates inside the batch;
3. de-duplicates against the KB using T2;
4. builds the row as 'proposed';
5. backs up, then writes atomically through a temp file;
6. logs the change.

Every skipped item comes back with a reason, and rollback restores the last backup."

## 6:00 – 7:25 · Live demo
**SHOW + RUN** (say one line per command):
1. `python main.py --demo retrieve`: "Messy dates parsed. exists catches 'Asks for the password' and 'Strange sender
   email address' at 0.86. An invalid location is refused, not crashed."
2. `python main.py --demo update`: "The dry run writes nothing. The real run adds 2 and skips 5, each with a reason:
   an exact duplicate, a near duplicate, an invalid location, an empty entry and a batch duplicate. Then rollback
   brings the KB back to 6."
3. `python main.py --date 2008-08-05`: "The full run: 26 emails, 15 phishing, 12 candidates. 11 are added, 1 is
   skipped as a near duplicate, and the alert is drafted as pending approval."
   Open the `.eml` in `data/outbox` for 5 seconds.
4. `python main.py --date 2008-08-05` again: "Idempotent: 0 added and no email."

## 7:25 – 7:45 · Wrap-up
**SAY:** "To sum up: deterministic tools for what must be exact, one LLM call for judgement, Mr. John's database
extended rather than replaced, and nothing leaves without his approval. Thank you."

---
**Before submitting:**
- Check the MP4 is under 8:00.
- The 5 screenshots are already in `Screenshots/` and in section 13.6 of the report.
- Zip the folder as `CharlesShalua_COMP248_assignment3.zip` (not .rar).
