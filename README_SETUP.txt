Foshol Sathi — Codex First-Prompt Starter Kit

1. Download and extract this ZIP inside the root of your cloned foshol-sathi Git repository. The ZIP contains docs/, prompts/ and README_SETUP.txt at its top level; it does not overwrite README.md or .gitignore.
2. In VS Code, open the foshol-sathi folder and select Codex -> GPT-6 Astra -> High -> Plan.
3. Open prompts/01_feasibility_architecture.md, and paste its whole text as the first Codex prompt (or reference the file explicitly, if your Codex extension supports file references).
4. Optional: put your copy of AIBC_Participants_Guide.pdf in docs/reference/ and explicitly mention this path to Codex. Do not needlessly upload large image datasets to Codex chat.
5. Review the plan. Use the derived Prompt 02 in Agent mode to implement a narrow, tested vertical slice.
6. Do not push raw datasets, credentials, model weights, user photos or private data to Git. Extend .gitignore appropriately before datasets or model downloads.

The data-source file contains verified research leads but no dataset images; the raw datasets and model artifacts are not included in this ZIP.
