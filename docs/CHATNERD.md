# ChatNerd: the Xchat layer

Take a site X that answers questions from a body of sources (WirelessNerd, DietNerd, NewsNerd). ChatNerd wraps it as Xchat. WirelessChat is the first full instance.

Xchat adds a conversational layer. It does not change how X retrieves or ranks sources.

## Model: chats and conversations

- A **chat** is a session: one sidebar entry, one window, one sequence of turns.
- A **conversation** is a discussion about a single topic. It is made of turns that follow each other.
- They have independent lives. One chat can hold several conversations (user presses New conversation). One conversation can span several chats (user resumes it from the Conversations tab).
- Memory and context belong to the conversation. A new conversation starts with no earlier answers as context.
- Storage: `chats` and `turns` (core.py), `topics` and `turn_topics` (topics.py), gists and running summary keyed by conversation (memory.py). Existing turns without a conversation get one per chat on first read.

## Generic features (same code for any X)

| Feature | Where | What the site must provide |
|---|---|---|
| Chats and conversations, New conversation, resume | core.py, topics.py, extras.js | nothing |
| Memory: standalone rewrite, running summary, "Searching for ... Edit" line | memory.py | nothing (uses a text model if a key is set, rule fallback otherwise) |
| Citation numbers: "citation 15", [N] badges, hover preview | memory.py, extras.js | `normalize()` returns citations with a number, title, url |
| Suggested similar questions | server.py `/api/similar` | `similarity_request()` |
| Sidebar: search, pin, rename, delete with undo, memory subtitle | sidebar.py, app.js | nothing |
| Source panel: filter, sort, group, banners | extras.js | citation title, url, year (publisher is read from the url host) |
| Answer actions: copy, PDF, BibTeX, regenerate quick or deep | extras.js, pdf_export.py | nothing (BibTeX quality depends on citation metadata) |
| Login and per-user archive | core.py | OTP or any auth that gives an owner id |

## Needs a small switch per site

- **PDF upload.** It generalises as "user document as untrusted context": the server extracts text (PDF, txt, csv, capped at 18,000 characters), the client sends it with the question, and the server adds it to the engine question labelled as unverified user data. It skips the answer cache. A site would opt in with a flag in its adapter (proposed as `accepts_documents`, not implemented yet; today the upload is always on). It is not a retrieval feature, so it only fits engines that take a free-text question.
- **Regenerate depth.** WirelessNerd has no depth setting, so Quick and Deep add a style instruction to the question. A site with a real depth parameter should map it instead.

## Site-specific (stays in the adapter)

- Lanes and tabs (arXiv, 3GPP TDocs, TS/TR), the MIMO scope rule, the slash fix for acronym detection.
- Cache and similarity endpoints, acronym detection.
- Publisher mapping for source chips (`extras.js` reads arXiv, 3GPP, IEEE, ACM from the url host).

## Adapter contract (adapters/contract.py)

`engine_id`, `lanes`, `source_flags`, `normalize`, `cache_request`, `acronym_request`, `similarity_request`, `unpack_cache`, `resolve_intent`. Adding Xchat means writing one adapter plus a name and logo, then registering it in `EngineRegistry`.

## Open items

- The frontend still reads WirelessNerd lane names directly in `renderResult`. Moving them behind the adapter is the next step toward a fully generic shell.
- Conversation deletion follows chat deletion for now (turns of a deleted chat leave the conversation).
