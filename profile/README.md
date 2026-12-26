# BlockVectra

Benchmark-verified lowest-cost multi-chain RPC, unpruned `eth_getLogs` across 31 high-speed mainnets, full HyperCore historical data with 1–100× Replay, and AI-agent-native MCP & Python SDKs.

## Quick Links

- **Website:** https://blockvectra.com?ref=gh-org-profile
- **Docs:** https://docs.blockvectra.com?ref=gh-org-profile
- **Console:** https://console.blockvectra.com?ref=gh-org-profile ([Get a free API key](https://blockvectra.com/get-api-key/?ref=gh-org-profile))
- **PyPI (`blockvectra`):** https://pypi.org/project/blockvectra/
- **npm (`@blockvectra/mcp`):** https://www.npmjs.com/package/@blockvectra/mcp
- **Supported Chains & Live Status:** [Chains](https://blockvectra.com/en/chains/?ref=gh-org-profile) · [Status](https://blockvectra.com/en/status/?ref=gh-org-profile)

## Why BlockVectra

- **Lowest-cost multi-chain RPC:** Transparent compute-unit pricing designed for high-throughput indexing, analytics, trading bots, and AI agents.
- **31 high-speed mainnets with unpruned `eth_getLogs`:** Full historical log access and archive state queries without arbitrary pruning gaps.
- **HyperCore full history & 1–100× Replay:** Deterministic historical market-data replay at 1× to 100× speed for backtesting, strategy validation, and research.
- **AI-agent-native tooling:** Connect via Streamable HTTP MCP (`https://docs.blockvectra.com/mcp` for full tools, `https://docs.blockvectra.com/mcp/docs` for keyless docs) or the zero-dependency Python SDK with programmatic SIWE onboarding and HTTP 402 top-up guidance.

## Core Repositories

- [`mcp`](https://github.com/blockvectra/mcp) — Official `@blockvectra/mcp` stdio bridge and Streamable HTTP MCP server for multi-chain EVM JSON-RPC, indexed Data API, billing tools, and docs ([npm](https://www.npmjs.com/package/@blockvectra/mcp))
- [`blockvectra-python`](https://github.com/blockvectra/blockvectra-python) — Zero-dependency Python SDK for multi-chain JSON-RPC, Data API, SIWE onboarding, Web3.py, and AI agent toolkits ([PyPI](https://pypi.org/project/blockvectra/))
- [`data-api-js`](https://github.com/blockvectra/data-api-js) — TypeScript client for the BlockVectra indexed Data API
- [`skills`](https://github.com/blockvectra/skills) — Reusable AI agent skills for multi-chain RPC, Data API, and programmatic onboarding

## Starters & Reference Implementations

- [`agent-quickstart`](https://github.com/blockvectra/agent-quickstart) — Keyless public read quickstart plus wallet/SIWE onboarding and keyed Data API examples
- [`multichain-viem`](https://github.com/blockvectra/multichain-viem) — Multi-chain `viem` RPC starter template
- [`hyperevm-backfill`](https://github.com/blockvectra/hyperevm-backfill) / [`hyperevm-getlogs-backfill`](https://github.com/blockvectra/hyperevm-getlogs-backfill) — High-throughput HyperEVM event and `eth_getLogs` backfill utilities
- [`evm-log-backfill-checkpoints`](https://github.com/blockvectra/evm-log-backfill-checkpoints) — Deterministic offline test fixtures covering log backfill checkpoints, timestamp-start estimation, and writer fencing
- [`robinhood-stock-tokens`](https://github.com/blockvectra/robinhood-stock-tokens) / [`robinhood-testnet-starter`](https://github.com/blockvectra/robinhood-testnet-starter) — Tokenized-stock activity dashboard and TypeScript + `viem` starter
