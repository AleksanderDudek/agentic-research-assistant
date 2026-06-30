"""Way 1 - local invocation: python run_cli.py "your topic here" """
import sys
import json

from core.agent import run_research


def main():
    if len(sys.argv) < 2:
        print('Usage: python run_cli.py "your topic"')
        sys.exit(1)
    topic = " ".join(sys.argv[1:])
    result = run_research(topic)
    print("\n=== BRIEF ===\n")
    print(result["brief"])
    print("\n=== (full JSON) ===\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
