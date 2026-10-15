#!/usr/bin/env python3
"""Create missing learner stubs only. Never overwrite learner work."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    stages = json.loads((ROOT / "course_data/stages.json").read_text())
    created = 0
    for stage in stages:
        path = ROOT / "learner/labs" / f"{stage['id']}.cpp"
        if path.exists():
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('#include "blocksmith/lab.hpp"\n#include <stdexcept>\n\n'
                        f'// Stage {stage["id"]}: {stage["title"]}\n'
                        '// Read the lesson and implement this companion exercise.\n'
                        'std::string blocksmith::solve(std::string_view input) {\n'
                        '    (void)input;\n'
                        f'    throw std::logic_error("stage {stage["id"]} is not implemented");\n'
                        '}\n')
        created += 1
    print(f"Created {created} missing lab stubs; existing work preserved.")


if __name__ == "__main__":
    main()
