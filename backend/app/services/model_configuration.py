"""Local model policy: configuration and measured selection, with no workflow execution."""

from dataclasses import asdict, dataclass

from app.core.config import Settings


@dataclass(frozen=True)
class ModelConfiguration:
    base_url: str
    active_model: str
    light_model: str
    primary_model: str
    advanced_model: str
    inference_timeout: float
    execution_mode: str
    max_loaded_models: int = 1
    keep_alive: int = 0

    @classmethod
    def from_settings(cls, settings: Settings):
        return cls(
            base_url=settings.ollama_base_url,
            active_model=settings.active_model or settings.ollama_model,
            light_model=settings.light_model,
            primary_model=settings.primary_model,
            advanced_model=settings.advanced_model,
            inference_timeout=settings.inference_timeout
            or settings.ollama_timeout_seconds,
            execution_mode=(
                "ollama"
                if settings.execution_mode == "ollama"
                else "deterministic"
                if not settings.ollama_enabled
                else settings.execution_mode
            ),
        )

    def public_dict(self) -> dict:
        return asdict(self)


def choose_default_model(
    results: list[dict],
    primary: str = "qwen3.5:4b",
    light: str = "qwen3.5:2b",
    advanced: str = "qwen3.5:9b",
    latency_budget: float = 30,
) -> tuple[str | None, str]:
    """Prefer the primary only after both real probes succeed within the latency budget."""
    successful = {
        row["model"]: row
        for row in results
        if row.get("status") == "passed"
        and row.get("text", {}).get("success")
        and row.get("structured", {}).get("success")
    }
    for model in [primary, light, advanced]:
        row = successful.get(model)
        if (
            row
            and max(
                row["text"]["latency_seconds"], row["structured"]["latency_seconds"]
            )
            <= latency_budget
        ):
            return (
                model,
                "Both real text and Pydantic-validated JSON probes passed within the latency budget after the memory preflight.",
            )
    if successful:
        fastest = min(
            successful,
            key=lambda name: max(
                successful[name]["text"]["latency_seconds"],
                successful[name]["structured"]["latency_seconds"],
            ),
        )
        return (
            fastest,
            "Selected the fastest successful measured model; latency exceeds the preferred budget.",
        )
    return (
        None,
        "No model passed both safe real-inference probes; deterministic fallback remains active.",
    )
