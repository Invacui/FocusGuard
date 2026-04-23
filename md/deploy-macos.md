# Deploy on macOS (launchd)

1. Install Python and dependencies.
2. Run:
   - `python -m focusguard.cli service-install --entry-cmd "python -m focusguard.cli run-loop"`
   - `python -m focusguard.cli service-start`
3. Check status with:
   - `launchctl print gui/$(id -u)/com.focusguard.focusguard`

The CLI writes launch agent plist under `~/Library/LaunchAgents`.
