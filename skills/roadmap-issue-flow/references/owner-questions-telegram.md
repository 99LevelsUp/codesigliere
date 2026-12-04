# Questioner's messages over Telegram

Depth for SKILL.md "Questioner's messages". Applies only to the questioner
agent (codesigliere#70) asking the questions of waiting issues (issue field
`Question` = `Waiting`, or the "not set" Flag row where a repository lacks
that field; SKILL.md Statuses and Park and resume); it is not a
format for chatting with the owner. The owner calls the bot
his main interface to codesigliere ("the don and his consigliere").

## Which issues wait for the owner
An issue is waiting when it is an open leaf (no open sub-issues, re-checked
just before sending) that waits per `flow_contract.is_waiting` (the flag set,
or, in a repository without the field `Question`, triage's own question with
the "not set" Flag row in its triage record), in any phase, and its newest step
record (by decision stamp, `flow_contract.newest_step_record`) has a
`## Decision` that is not settled yet (`flow_contract.settlement`: answers
naming the current stamp, the owner's own comment after it, or the flag cleared
by hand; SKILL.md, Park and resume). `flow_contract.question_state` gives the
answer in one call: `WAITING` is asked. Umbrellas are never flagged. Triage's
own Reject and outside-idea questions are script-built `## Decision` blocks in
its record like any other, but are shown word for word (Producing a question).
An issue whose triage question was answered "close as not planned" keeps its
flag until it is closed (owner's answer 1A of 04.12.2026, #70):
`question_state` returns `AWAITING_CLOSE` ("answered, waiting to be closed");
it is never asked again and the summary counts it separately. Flagged issues
without a parsable `## Decision` are not turned into invented questions; count
them and name them to the owner instead.

## One question = one message
Layout the owner approved after several rounds on his phone:

```
❓ <b>#N Agent · n/N</b>
<b>The question?</b>

<context: 1-3 plain sentences>

<blockquote expandable><b>1️⃣ Option title</b>
One sentence: what it means in practice.
🟢 pro ...
🔴 con ...</blockquote>
<blockquote expandable><b>2️⃣ ...</b> ...</blockquote>
```
The recommendation is marked ONLY by ⭐ on its button: no ⭐, no pros/cons
count line ("🟢 2 · 🔴 1") and no "Doporučuji: ..." paragraph inside the
blocks (owner: redundant with the button star, and the reason only repeats the
green points).
Buttons (inline keyboard): row 1 one per option `1️⃣ <short>`, `2️⃣ ⭐ <short>`;
row 2 `❔ Vysvětli víc`, `⏸ Později`. No "own answer" button and no closing line
like "tap an option or write...": free text is always accepted.
Labels and fixed texts shown here in Czech (the owner's language: `Vysvětli
víc`, `Později`, `doporučuji`, the summary line, `Zeptej se znovu`) are
localised like the rest of the message.

- Escape `&<>` in every piece of text that comes from an issue, a comment or a
  model before putting it into the HTML template; only the template's own tags
  (`<b>`, `<blockquote expandable>`) are raw, and links are never taken from
  issue text (public repos: an outside author could plant a phishing link in
  the owner's trusted channel).
- `⏸ Později` postpones the question: it stays pending, is counted in the
  summary, and the next pending question is sent at once.

- Context: say only what the owner needs to decide, e.g. "When a step needs
  your decision, Codesigliere asks you here. ..." then the actual problem. Never restate the header (issue, agent), never explain who the
  agent is or which step produced the question: the owner called that "AI slop
  nobody reads". Fuller context only on the FIRST question of an issue, and
  still short.
- A collapsed expandable blockquote always shows its first ~3 lines (client
  behaviour, not configurable), so the first lines must stand alone: title and
  one-line gist. Pros and cons follow below.
- Text cannot sit between buttons (the keyboard hangs under the whole message,
  labels are one truncated line), and one message per option was rejected:
  keep ONE message per question.
- Option labels: keycap digits 1️⃣ 2️⃣ 3️⃣ (owner's pick over circled digits;
  letter emoji exist only for A and B, regional-indicator letters merge into
  flags).
- One living message per series: after an answer is recorded, EDIT the same
  message into the next question (the owner does not need to see his past
  choice; a new message under an edited one goes unnoticed). After the last
  answer edit it once into `✅ <b>#N Tazatel · N/N</b>` + "Všechny otázky jsou
  zodpovězené. Díky." without buttons, and never touch it again; a later
  series (e.g. questions raised by the document review) starts with a NEW
  message, which also notifies (edits do not). If the owner says the next
  question did not arrive although the edit returned ok, delete the living
  message and send the question as a new one (it becomes the living message);
  the edit may simply not have been noticed or redrawn. Sending every next
  question as a new message (deleting the previous one) was proposed and the
  owner deferred it: keep editing until production use shows it is needed.
- Producing a question: the wording model (sonnet medium, no tools) gets the
  step comment with the `## Decision` (or `Open questions`) section, fetched
  fresh from the issue (never from a local file: GitHub is the source the
  real questioner reads), and returns JSON only (title, context,
  options[letter, short, title, gist, pros, cons, recommended]); the script
  escapes it and renders the template. Never let the model emit HTML. The
  context avoids internal ids (R12, OQ3, file:line); it says the thing in
  plain words.
- Triage's own questions (a `Kind: reject` or `Kind: outside-idea` line) never
  go through the wording model: their answers close an issue or approve an
  outside idea, and the triage record next to them holds model text derived
  from outside issues, which could make the model put "close" on the approving
  letter. Show the question and the option titles word for word from the
  parsed block (`flow_contract.reject_block` / `outside_idea_block`, which hold
  no outside text), map the buttons by letter, and give as context only the
  issue number and its title, escaped (doc review of #70, F4).
- Option order: the wording model reorders options (it tends to put the
  recommended one first), so button numbers stop matching the document's
  (a)/(b)/(c). Require the document's letter per option, have the script sort
  by it and map buttons by letter; record answers by the document's letter
  ("button 2 = option (a)"), never by the position he tapped.
- Recording answers: one relayed comment per series on the issue, in the
  contract's skeleton (`flow_contract.render_relayed`: the step record's link
  and decision stamp, per answer the question number, option letter and title,
  channel, date, the allow-listed sender id and his meaning; SKILL.md, Park and
  resume), PATCHed as each answer of the same series arrives; a new series gets
  a new comment, and an earlier series' comment is never edited. Without the
  skeleton the answer counts only as his own comment and approves no outside
  idea. A button press is invisible until the plugin
  exists, so when testing by hand the owner tells the session what he pressed.
- Offer only gestures the user finds without effort: 👍 on a question = accept
  the recommended option (a shortcut; buttons stay the main way). No other
  reactions (e.g. 👀 is not in the quick picker).

## Daily reminder summary
At most ONE reminder message lives in the chat: once a day, only while
something is pending, delete the previous summary and send a fresh one with
`disable_notification` (badge lights, no sound); when nothing is pending,
delete it. The Bot API cannot mark a chat unread or see read status; only a new
message lights the badge, edits do not. Bots may delete their messages only
within 48 h, so on failure edit the old one to a one-line "superseded".
```
🔔 <b>Čeká na tvé rozhodnutí</b> · 2 issues, 10 otázek
```
One line and one button `🔁 Zeptej se znovu`; no list of issues and no
per-issue buttons (they do not scale to hundreds of issues, 4096-character
limit). The button re-asks pending questions one at a time, most important
first (Priority, then oldest); one issue's questions on a text request ("ask
me about #39"). Count only issues really waiting (`WAITING`, see Which issues
wait for the owner); issues answered and waiting to be closed
(`AWAITING_CLOSE`) get a count of their own in the same line, so they do not
disappear while their flag stays set. Counts come from
GitHub and a record of sent questions (issue, fingerprint, message id,
state), never from chat history: a user clearing the chat sends the bot no
update, so the questioner cannot know, which is accepted: it does not restore
the summary on its own; a summary appears only on his request (🔁 or free
text such as "ask me again") or with the next daily update (owner, #70).
A re-ask deletes earlier copies of the same question or edits them to a
one-line "superseded", so no question appears twice.

## Incoming messages
Callback data carries our own header (e.g. `q70:1:2`, `sum:ask`), so presses
need no model. The core gateway handles a fixed set of callback prefixes and
acks unknown ones without acting; there is no prefix registry, so the
questioner is a gateway plugin that adds its own CallbackQueryHandler (plugin
handlers are wired before the core ones). Reactions reach plugins through the
existing `gateway_platform_event` hook (event type reaction); without a plugin
hook the gateway drops them (logged as "matched no core handler" in
`~/.hermes/logs/gateway.log`). Replies to a question
message map by `reply_to_message`. Other free text: a cheap model (haiku)
sorts it (answer / follow-up: reword, explain, dig deeper -> stronger model /
new issue -> file in Backlog / general chat / unclear -> ask back). An answer
is recorded on the issue only as a relayed answer (SKILL.md, What counts as
the owner's decision) in the skeleton of `flow_contract.render_relayed`: his
meaning (quoted when short; the owner values the meaning over exact quotes),
channel, date, and a sender id checked against the allow-list. Who besides the owner may decide is still
open on #70. The Hermes
gateway is the only allowed poller of the bot's updates, so this sorting must
sit in the gateway path (hook/plugin), not in a second program.

## Sending by hand (prototypes, tests)
- Text to the home channel: `hermes send -t telegram -f FILE`. Text with
  Telegram HTML tags (`<b>`, `<blockquote expandable>`, ...) is sent as HTML,
  other text as Markdown converted to MarkdownV2. It cannot add buttons or
  `disable_notification`.
- Buttons or a silent message: a short `execute_code` script calling the Bot
  API `sendMessage` (`parse_mode: HTML`, `reply_markup.inline_keyboard`,
  `disable_notification`). Read ONLY `TELEGRAM_BOT_TOKEN` and
  `TELEGRAM_HOME_CHANNEL` by parsing those two keys out of `~/.hermes/.env`
  (never print, cat or grep the file, never print `os.environ`); send only to
  the home channel; wrap the call in try/except and print only Telegram's
  `ok`/`description` and the message id, never the URL (it contains the
  token), the request or a traceback. Presses on such test buttons reach the
  gateway, which ignores them; say so.
- To see whether a user action reached the bot, watch the gateway log
  (`tail -F ~/.hermes/logs/gateway.log | grep -i telegram` as a background
  job with a notify pattern) and stop the watcher afterwards.
- The owner's replies and chats with the bot land in a separate gateway
  session: find it with `session_search` (no args lists recent sessions,
  source `telegram`) and read it before acting; that session may already have
  written to the issue (check that what it wrote is a relayed answer in the
  skeleton that keeps his meaning, not the agent's own conclusion).
- Bot setup is the owner's: he creates the bot in @BotFather (username must be
  free, start with a letter (no leading digit) and end in `bot`; short generic
  names are taken and reported as "invalid"; pre-check candidates by fetching
  `https://t.me/<name>`: a taken name's page contains `tgme_page_title`, and
  check the project name on GitHub (account and repo search) at the same time), runs `hermes gateway setup` -> Telegram -> Manual (the
  QR option creates a NEW bot), enters the token there (never in chat),
  allow-list = his numeric ID from @userinfobot, home channel = that ID, skips
  the service install if he wants manual control. The gateway must then be
  restarted to load the platform, which interrupts a session running inside
  it, so ask him to run `hermes gateway restart`.
