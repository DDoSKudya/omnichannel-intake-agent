"""Create .env from .env.example when missing (cross-platform)."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    env_path = ROOT / ".env"
    if env_path.exists():
        return

    example_path = ROOT / ".env.example"
    if not example_path.is_file():
        msg = f"Missing template: {example_path}"
        raise SystemExit(msg)

    env_path.write_text(example_path.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    print(f"Created {env_path}")


if __name__ == "__main__":
    main()
