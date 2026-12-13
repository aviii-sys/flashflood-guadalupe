"""Write the 08167500 observation replay as CSV to standard output."""

import argparse
import sys
from pathlib import Path

from flashflood.observation_replay import (
    DEFAULT_STALE_AFTER_MINUTES,
    load_observations,
    replay_persistence,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--observations", required=True, type=Path, help="Replay CSV or USGS IV file/directory")
    parser.add_argument("--start", required=True, help="First UTC issue time, on the 15-minute grid")
    parser.add_argument("--end", required=True, help="Last UTC issue time, inclusive")
    parser.add_argument("--simulated-delay-minutes", type=int, help="Required for readings without receipt times")
    parser.add_argument("--stale-after-minutes", type=int, default=DEFAULT_STALE_AFTER_MINUTES,
                        help="Maximum observation age for a forecast (default: %(default)s)")
    args = parser.parse_args()

    try:
        forecasts = replay_persistence(
            load_observations(args.observations), args.start, args.end,
            simulated_delay_minutes=args.simulated_delay_minutes,
            stale_after_minutes=args.stale_after_minutes,
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    forecasts.to_csv(sys.stdout, index=False)


if __name__ == "__main__":
    main()
