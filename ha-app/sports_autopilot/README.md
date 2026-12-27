# Sports Autopilot (Home Assistant app)

Runs the scripts in `tools/mac/` on Home Assistant, so no computer has to stay awake.

**Status:** not yet installed on a real Home Assistant.

## Install

1. After changing `tools/mac/`, run `scripts/sync-ha-app.sh` and raise `version` in `config.yaml`.
2. Add this repository to the Home Assistant app store (or copy this folder to `/addons/sports_autopilot`).
3. Pairing: either let the app pair on first start (choose **Yes** on the TV, then send
   the Apple TV's code with the `hassio.addon_stdin` action), or copy `tv-key` and
   `appletv.json` from `~/.config/sports-autopilot/` on a paired computer to
   `/share/sports-autopilot/`. They are credentials: delete them from `/share` after
   the first start, which keeps its own copy.
4. In Home Assistant, reload the app store, install **Sports Autopilot** and set
   `tv_host` and `apple_tv_host`. Use the same Apple TV address as when pairing.
5. Start it with `dry_run` on and check the log, then turn `dry_run` off.

Stop the copy on the other computer first, or both will press buttons.
