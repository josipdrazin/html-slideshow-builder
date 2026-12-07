#region slide:setup
def load_lesson(topic: str, level: int = 1) -> dict:
    """Initialize a classroom lesson module."""
    config = {
        "topic": topic.strip().title(),
        "level": max(1, min(5, level)),
        "interactive": True,
    }
    print("DEBUG: loading config", config)  # line 9 (excluded in slide)
    return config
#endregion

def run_simulation(steps: int) -> list[int]:
    results = []
    for i in range(1, steps + 1):
        results.append(i * i)
    return results