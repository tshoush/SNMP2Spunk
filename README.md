# 04_05_SNMP Splunk Integration Suite

This repository aggregates various Python-based tooling engineered to interface with Infoblox DDI appliances via SNMP. It is primarily built to track hardware system metrics and calculate dynamic DNS QPS parameters directly into a format suitable for Splunk.

By wrapping standard OS binaries (`snmpget`), it successfully avoids Python library version fragmentation (e.g. issues with `pysnmp`) across different OS environments including Ubuntu, Redhat, Mac, and WSL2.

## Documentation Navigation
- [QUICK_START](QUICK_START.md) - Immediate guide on how to configure and execute the plugins.
- [Architecture](Architecture.md) - Details on data flow, Splunk bridging without native access, and component separation.
