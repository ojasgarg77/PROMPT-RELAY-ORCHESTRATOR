# Prompt Relay Orchestrator

A command-line AI assistant that improves your prompts before answering them, automatically falls back across multiple models and providers if one fails, can search the web when it needs current information, and keeps its own conversation history manageable through auto-summarization.

## Features

**Two-stage response pipeline**
Every message you send goes through two steps: first, a small/fast "improver" model rewrites your message into a clearer, more focused prompt (using the AI's last question as context, if there was one). Then a second model — chosen based on the priority category you selected — actually answers the improved prompt.

**Provider choice**
Pick between OpenRouter or NVIDIA as your model provider at startup. Each has its own set of free models mapped into the same four priority categories.
Note: If you select a provider whose corresponding API key (OPENROUTER_API_KEY or NVIDIA_API_KEY) is missing from your .env file, the orchestrator will interactively prompt you to fallback to the alternative provider.

**Priority-based model categories**
Choose Speed, Research, Coding, or Business as your priority. Each category maps to a curated list of free models suited to that kind of task, and a model is picked at random from that list for each answer.

**Three-tier retry and fallback**
- *Startup Provider Fallback:* If your selected provider's key is missing from your `.env` file, the CLI interactively prompts you to switch providers rather than crashing.
- *Improver stage:* If the randomly chosen improver model fails or returns glibberish, it's dropped from a per-turn candidate list and another is tried. If every model in the primary provider's improver list fails, the tool falls back to a set of free Groq models. If `GROQ_API_KEY` is missing, the script pauses and prompts you to press Enter to continue without Groq fallback.
- *Answering stage:* If the randomly chosen answering model fails, it's dropped from a per-turn candidate list (the shared category list itself is never permanently modified) and another model from the same category is tried.
- *Global fallback:* If every model in the chosen priority category fails, the tool automatically switches to a broader, provider-wide pool of fallback models before giving up entirely.

**Garbage-output detection**
The improver step checks for tool-call-style garbage tokens in its output and retries the same model (up to a few times) before giving up on it entirely.

**Structured decision-making with Pydantic**
Rather than parsing free-text signals, the answering model returns a validated, structured decision using Pydantic models. The tool checks for your Tavily API key dynamically on every turn. If the key is present, it uses FinalLlmAnswer (a Union of SearchRequest and DirectAnswer) to let the AI route the query. If the key is missing, it automatically skips the router union and binds the model strictly to DirectAnswer to force a direct, internal knowledge-base response without failing.

**Conversation memory with auto-summarization**
The tool tracks conversation history across turns. Once the history grows past a threshold, it's automatically summarized (split into "user questions" and "AI responses" sections) and replaced with a condensed summary, keeping later prompts from growing unmanageably long.

**Token and timing tracking**
Every turn reports how many tokens were used (including any extra tokens spent on web search follow-up calls) and how long the response took.

## Requirements

- Python 3.10 or newer
- At least one of: a free OpenRouter account, or a free NVIDIA Build account
- A free Groq account (used as the improver-stage fallback)(optional)
- A free Tavily account (used for web search)(optional)
- A mandatory `.env` file in the project root (the script will check for this and exit on startup if it's missing)

You don't need every single provider to try the tool — but the improver fallback and the web search feature won't work without Groq and Tavily keys respectively.

## 1. Clone the repository

```bash
git clone https://github.com/ojasgarg77/PROMPT-RELAY-ORCHESTRATOR
cd prompt-relay-orchestrator
```

## 2. Create and activate a virtual environment

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```
If PowerShell blocks the script, run this once first:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

## 3. Install dependencies

```bash
pip install -r requirements.txt
```

## 4. Create your `.env` file

Create a file named exactly `.env` in the project root with the following four lines:

```
OPENROUTER_API_KEY=your_openrouter_key_here
NVIDIA_API_KEY=your_nvidia_key_here
GROQ_API_KEY=your_groq_key_here(optional)
TAVILY_API_KEY=your_tavily_key_here(optional)
```
**Note:** The script automatically checks for the existence of this file right when it launches. If the `.env` file is missing from the project root, the program will print a critical error and exit immediately.

### Getting an OpenRouter API key
1. Sign up at [openrouter.ai](https://openrouter.ai).
2. Go to **Keys** in your account settings.
3. Click **Create Key**, name it, and copy it.
4. Paste it as `OPENROUTER_API_KEY`.

### Getting an NVIDIA API key
1. Sign up at [build.nvidia.com](https://build.nvidia.com).
2. Open any model's page and click **Get API Key**, or find it in account settings.
3. Click **Generate Key** — it starts with `nvapi-`.
4. Paste it as `NVIDIA_API_KEY`.

### Getting a Groq API key
1. Sign up at [console.groq.com](https://console.groq.com) (email verification required).
2. Go to [console.groq.com/keys](https://console.groq.com/keys).
3. Click **Create API Key**, name it, and copy it immediately — it's shown only once.
4. Paste it as `GROQ_API_KEY`.

### Getting a Tavily API key
1. Sign up at [app.tavily.com](https://app.tavily.com) — no credit card required, includes 1,000 free credits/month.
2. Copy an API key from your dashboard (it starts with `tvly-`).
3. Paste it as `TAVILY_API_KEY`.

## 5. Run the program

Ensure both `orchestrator.py` and `configration.py` are in the project root directory, then run:

```bash
python orchestrator.py
```

Choose your provider, choose your priority category, and start chatting. The tool will handle prompt improvement, model selection, retries, and web search automatically as the conversation goes on.

## Project status

This project is under active development, written entirely by hand while I'm still learning Python — so parts of it are a work in progress rather than a finished, polished tool. Planned future work includes integrating Selenium/Playwright for browser control as an additional AI-triggerable action.

The category-list mutation bug and the missing global fallback wiring (previously listed here as known issues) have both been fixed: the answering stage now works from a per-turn copy of its model list, and a genuine global fallback pool kicks in if an entire category fails.

**Planned Enhancements / To-Do:**
- **Structured JSONL Fallback & Attempt Logging:** Implement an append-only JSONL event logger per attempt to streamline debugging. 
Each turn will be assigned a unique `run_id`, recording the stage, provider/model, attempt number, failure class (`malformed_output`, `rate_limit`, `timeout`, `auth/config`), retryability flag, and subsequent fallback action, along with timestamps and durations while explicitly excluding raw prompts, responses, and API keys for privacy and security.

Known open item:
- After a search-based turn, the follow-up question isn't tracked the way it is after a direct answer (`DirectAnswer` includes a structured `question_asked` field; `SearchRequest` currently doesn't have an equivalent).

## Notes

- If a model repeatedly fails, check that the corresponding API key is valid and that you haven't exceeded that provider's free-tier rate limits.
- Web search functionality requires a valid TAVILY_API_KEY. If it is absent, the engine seamlessly routes queries straight to local knowledge execution via DirectAnswer to ensure uninterrupted use.

## License

Copyright 2026 ojasgarg77

This project is licensed under the Mozilla Public License 2.0 (MPL-2.0). See the [LICENSE](LICENSE) file for details.

