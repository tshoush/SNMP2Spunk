---
description: Initialize the Splunk QPS calculator project
---

# Project Initialization Workflow

This workflow sets up the python virtual environment and installs the required dependencies to run the QPS calculators in this project.

// turbo
## 1. Create a Python Virtual Environment
We will use `venv` to create a dedicated python environment for this project to keep dependencies separate.

```bash
python3 -m venv venv
```

// turbo
## 2. Install Project Dependencies
Install the required packages such as `splunk-sdk` from the `requirements.txt` file.

```bash
./venv/bin/pip install -r requirements.txt
```
