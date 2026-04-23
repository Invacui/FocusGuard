# Deploy on Linux (systemd)

1. Install Python and dependencies.
2. Run:
   - `python -m focusguard.cli service-install --entry-cmd "python -m focusguard.cli run-loop"`
   - `python -m focusguard.cli service-start`
3. Check status with:
   - `systemctl status focusguard.service`

Service install/start generally requires root privileges.
