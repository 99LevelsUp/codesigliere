# Questioner's messages over Telegram

Depth for SKILL.md "Questioner's messages". Applies only to the questioner
agent (codesigliere#70) asking the questions of Needs decision issues; it is
not a format for chatting with the owner. The owner calls the bot
his main interface to codesigliere ("the don and his consigliere").

## Which issues wait for the owner
An issue is waiting when it is a leaf (no open sub-issues, re-checked just
before sending), its Status is Needs decision, its latest step comment has a
`## Decision` section, and no owner decision (SKILL.md, What counts as the
owner's decision) came after that comment. Umbrellas and Needs decision issues
without a `## Decision` (e.g. an outside idea waiting for approval) are not
turned into invented questions; report them to the owner instead.

## One question = one message
Layout the owner approved after several rounds on his phone:

```
❓ <b>#N Agent · n/N</b>
<b>The question?</b>

<context: 1-3 plain sentences>

<blockquote expandable><b>1️⃣ Option title</b>
One sentence: what it means in practice.
🟢 2 · 🔴 1                      (add "· doporučuji" on the recommended one)
🟢 pro ...
🔴 con ...</blockquote>
<blockquote expandable><b>2️⃣ ...</b> ⭐ ... ⭐ Doporučuji: <why>.</blockquote>
```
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

- Context: say only what the owner needs to decide, e.g. "When an issue reaches
  Needs decision, Codesigliere asks you for a decision. ..." then the actual
  problem. Never restate the header (issue, agent), never explain who the
  agent is or which step produced the question: the owner called that "AI slop
  nobody reads". Fuller context only on the FIRST question of an issue, and
  still short.
- A collapsed expandable blockquote always shows its first ~3 lines (client
  behaviour, not configurable), so lines 1-3 must stand alone: title, one-line
  gist, the 🟢/🔴 count. Details go below line 3.
- Text cannot sit between buttons (the keyboard hangs under the whole message,
  labels are one truncated line), and one message per option was rejected:
  keep ONE message per question.
- Option labels: keycap digits 1️⃣ 2️⃣ 3️⃣ (owner's pick over circled digits;
  letter emoji exist only for A and B, regional-indicator letters merge into
  flags).
- After a press: edit the message to show the choice, remove the buttons.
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
me about #39"). Count only issues really in Needs decision. Counts come from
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
the owner's decision): his text verbatim, channel, date, and a sender id
checked against the allow-list. Who besides the owner may decide is still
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
  written to the issue (check that what it wrote is a verbatim relayed answer,
  not a paraphrase).
- Bot setup is the owner's: he creates the bot in @BotFather (username must be
  free, start with a letter and end in `bot`; short generic names are taken and
  reported as "invalid"), runs `hermes gateway setup` -> Telegram -> Manual (the
  QR option creates a NEW bot), enters the token there (never in chat),
  allow-list = his numeric ID from @userinfobot, home channel = that ID, skips
  the service install if he wants manual control. The gateway must then be
  restarted to load the platform, which interrupts a session running inside
  it, so ask him to run `hermes gateway restart`.
