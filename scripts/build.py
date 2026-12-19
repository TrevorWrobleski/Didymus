"""Generate the complete static site and all empirical outputs."""

import argparse

from pathlib import Path

from scripts import demo, make_gifs, pooling_check, swebench


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--leaderboard",
        type=Path,
        help="Use a local official leaderboards.json file.",
    )

    parser.add_argument(
        "--skip-public",
        action="store_true",
        help="Skip the public comparison for local development.",
    )

    parser.add_argument(
        "--stills-only",
        action="store_true",
        help="Regenerate PNG figures without animations.",
    )

    args = parser.parse_args()

    if not args.skip_public:
        print("Generating the public benchmark comparison.")
        swebench.build(args.leaderboard)

    print("Generating the simulation study.")
    pooling_check.build()

    print("Generating the interactive examples.")
    demo.build()

    print("Generating the figures.")
    make_gifs.build(animated=not args.stills_only)

    print()
    print("Site data and assets generated.")


if __name__ == "__main__":
    main()
