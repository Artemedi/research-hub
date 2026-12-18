# Awesome ChatGPT Trading — agentic trading desk and learning toolkit

- **Источник:** [51bodila/awesome-chatgpt-trading @ 7e7beae](https://github.com/51bodila/awesome-chatgpt-trading/tree/7e7beaeffc283f8b3f93e5bc888138cc217ea233); latest observed commit 2026-12-12.
- **Kind:** engineering.
- **Лицензия:** code MIT; written content CC BY 4.0, according to the repository LICENSE. This is not a license audit.
- **Назначение (AUTHOR_STATED):** educational quant-trading materials plus a multi-agent desk combining backtesting, bull/bear review, risk rules and paper/live Alpaca paths; the README states that dry-run and paper trading are the defaults and live trading is gated.
- **Статус:** SCREENING_ONLY / NO_DOCUMENTED_ASSESSMENT. The repository description and README were screened; source files, tests, runtime and model/provider claims have not yet been audited.
- **Ограничения:** financial-risk domain; external model/API costs and provider drift; Alpaca and any live-trading path require a separate safety gate; README claims are not independent evidence; target project is not present in the pinned project-registry revision used by the current intake.
- **Следующий шаг:** [датированный intake](../reviews/awesome-chatgpt-trading/2026-12-13-intake.md). No integration, paper order or live order is authorized by this card.

## Supplemental screening

- The pinned tree visibly contains a desk CLI, six Codex/agent skills, 13 runnable strategy scripts and a tests directory. This makes source/test audit worthwhile; it is not evidence that the execution path works.
- `.codex/config.toml` keeps Alpaca MCP disabled by default, passes credentials through environment variables, sets `ALPACA_PAPER_TRADE=true` and requests approval before tool calls. If enabled, declared toolsets include `trading`; this is not read-only by configuration.
- The desk documentation claims explicit dry-run/paper/live gates, but these controls remain untested source claims. `install.sh` is not reproducible because it upgrades pip and installs the current `vibe-trading-ai`; all external artifacts must be pinned and hashed before any execution.
- Repository popularity and the pinned SSH signature marked unverified by GitHub are provenance context, not validation or a maliciousness finding.
