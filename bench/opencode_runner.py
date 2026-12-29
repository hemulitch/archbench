"""Headless OpenCode v1 adapter for the ArchBench runner."""

import json

from adr_reads import record_read


VERSION = "1.2.27"
CLOUDRU_API_KEY = "CLOUDRU_API_KEY"
GIGACHAT_MESSAGES_MODELS = {"GigaChat/GigaChat-4-708B-A41"}
CLOUDRU_BASE_URL = "https://foundation-models.api.cloud.ru/v1"
CLOUDRU_CONTEXT = {
    "Qwen/Qwen3-Coder-Next": 262_144,
    "openai/gpt-oss-120b": 131_072,
    "GigaChat/GigaChat-4-708B-A41": 1_000_000,
}
# Explicit entries keep the pilot independent of the model registry bundled with
# OpenCode 1.2.27 (or the network-dependent registry refresh). Cost estimates
# use published USD/M-token rates; the provider's actual bill remains authoritative.
OPENROUTER_MODELS = {
    "qwen/qwen3-coder-next": {
        "name": "Qwen3-Coder-Next", "tool_call": True, "reasoning": False,
        "limit": {"context": 262_144, "output": 8_192},
        "cost": {"input": 0.12, "output": 0.80, "cache_read": 0.07},
    },
    "openai/gpt-6-luna": {
        "name": "GPT-6 Luna", "tool_call": True, "reasoning": True,
        "limit": {"context": 1_050_000, "output": 8_192},
        "cost": {"input": 0.10, "output": 0.50, "cache_read": 0.01, "cache_write": 0.125},
    },
}
CONFIG = {
    "share": "disabled",
    "autoupdate": False,
    "snapshot": False,
    "lsp": False,
    "permission": {
        "*": "deny",
        "read": "allow",
        "glob": "allow",
        "grep": "allow",
        "list": "allow",
        "edit": "allow",
        "bash": {
            "*": "deny",
            **{pattern: "allow" for command in (
                "python", "python3", "pytest", "ls", "cat", "head", "tail", "wc",
                "grep", "find", "sed", "diff", "git", "mkdir", "touch",
            ) for pattern in (command, f"{command} *")},
        },
        "external_directory": "deny",
    },
}


def run_config(model):
    provider, _, model_id = model.partition("/")
    if provider == "openrouter" and model_id in OPENROUTER_MODELS:
        return {
            **CONFIG,
            "provider": {
                "openrouter": {
                    "name": "OpenRouter",
                    "npm": "@openrouter/ai-sdk-provider",
                    "env": ["OPENROUTER_API_KEY"],
                    "options": {"baseURL": "https://openrouter.ai/api/v1"},
                    "models": {model_id: OPENROUTER_MODELS[model_id]},
                },
            },
        }
    if provider != "cloudru":
        return CONFIG
    return {
        **CONFIG,
        "provider": {
            "cloudru": {
                "name": "Cloud.ru Foundation Models",
                # AI SDK uses baseURL ending in /v1 and appends /messages.
                # Cloud.ru provides a native Anthropic endpoint for this GigaChat
                # model; avoid rejected OpenAI tool-result round trips (HTTP 422).
                "npm": "@ai-sdk/anthropic" if model_id in GIGACHAT_MESSAGES_MODELS else "@ai-sdk/openai-compatible",
                "env": [CLOUDRU_API_KEY],
                "options": {"baseURL": CLOUDRU_BASE_URL},
                "models": {
                    model_id: {
                        "tool_call": True,
                        "limit": {
                            "context": CLOUDRU_CONTEXT.get(model_id, 32_768),
                            "output": 8_192,
                        },
                    },
                },
            },
        },
    }


def command(binary, model, variant):
    args = [binary, "run", "--format", "json", "--agent", "build", "--model", model]
    if variant:
        args.extend(["--variant", variant])
    return args


def environment(env, state_dir, config=CONFIG):
    env = {key: value for key, value in env.items() if not key.startswith("OPENCODE_")}
    return {
        **env,
        **{f"XDG_{kind.upper()}_HOME": str(state_dir / kind)
           for kind in ("config", "cache", "data", "state")},
        "OPENCODE_CONFIG_CONTENT": json.dumps(config),
        "OPENCODE_DISABLE_PROJECT_CONFIG": "1",
        "OPENCODE_DISABLE_CLAUDE_CODE": "1",
        "OPENCODE_DISABLE_DEFAULT_PLUGINS": "1",
    }


def summarize(events, native_adrs=(), *, target_adrs=None, workspace=None):
    summary = {"tool_calls": {}, "read_adr": False, "read_diagram": False}
    steps = 0
    usage = {"input": 0, "output": 0, "reasoning": 0, "cache_read": 0, "cache_write": 0}
    costs = []
    messages = []
    for event in events:
        kind = event.get("type")
        part = event.get("part", {})
        if event.get("sessionID"):
            summary["session_id"] = event["sessionID"]
        if kind == "tool_use":
            name, state = part["tool"], part["state"]
            summary["tool_calls"][name] = summary["tool_calls"].get(name, 0) + 1
            if name == "read" and state.get("status") == "completed" and state.get("output"):
                record_read(summary, state.get("input", {}).get("filePath"),
                            native_adrs, target_adrs, workspace)
        elif kind == "step_finish":
            steps += 1
            summary["stop_reason"] = part.get("reason")
            tokens = part.get("tokens") or {}
            for key in ("input", "output", "reasoning"):
                usage[key] += tokens.get(key) or 0
            for key in ("read", "write"):
                usage[f"cache_{key}"] += (tokens.get("cache") or {}).get(key) or 0
            if part.get("cost") is not None:
                costs.append(part["cost"])
        elif kind == "text":
            messages.append(part["text"])
        elif kind == "error":
            summary["error"] = event.get("error")

    failed = "error" in summary or summary.get("stop_reason") == "error"
    finished = steps > 0 and summary.get("stop_reason") not in {"tool-calls", "unknown", "error"}
    if any(value < 0 for value in usage.values()):
        summary["usage_warning"] = "Provider reported inconsistent token accounting; do not use for billing estimates."
    summary.update(
        subtype="error" if failed else "completed" if finished else "incomplete",
        is_error=failed or not finished,
        steps=steps,
        usage=usage if steps else None,
        total_cost_usd=sum(costs) if costs else None,
        final_message="".join(messages) or None,
    )
    return summary
