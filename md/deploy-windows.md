# Deploy on Windows

1. Install Python and dependencies.
2. Run:
   - `python -m focusguard.cli service-install --entry-cmd "python -m focusguard.cli run-loop"`
   - `python -m focusguard.cli service-start`
3. Check status:
   - `python -m focusguard.cli service-status`

Use elevated shell when required by service operations.
