# Localization QA Toolkit

A hybrid localization QA tool that combines deterministic rule-based checks with an LLM semantic layer. Supports **XLIFF 1.2**, **XLIFF 2.0**, and **PO/POT** formats.

---

## Features

- **Untranslated string detection** — flags empty or missing targets
- **Placeholder validation** — catches missing or extra placeholders (`{var}`, `%s`, `%(name)s`)
- **Identical source/target detection** — flags strings where source equals target (with an allowlist for known exceptions like `OK`, `PDF`, `PIN`)
- **XLIFF version auto-detection** — parses both 1.2 (`<trans-unit>`) and 2.0 (`<unit>/<segment>`) structures automatically
- **LLM semantic QA** — uses Mistral via Ollama to evaluate Arabic translation adequacy beyond what rules can catch

---

## Files

| File              | Description                                             |
| ----------------- | ------------------------------------------------------- |
| `qa_check.py`     | Deterministic CLI tool — PO/POT and XLIFF 1.2/2.0       |
| `qa_check_llm.py` | LLM layer — semantic adequacy checks via Ollama/Mistral |

---

## Usage

### Deterministic checks

```bash
python qa_check.py <file.po>
python qa_check.py <file.xliff>
```

**Example output:**

```
=============================================
  XLIFF FILE: content/sample_ar_2.0.xliff
=============================================
  Checking unit welcome_message... OK
  Checking unit greeting... OK
  Checking unit sign_out... OK
  Checking unit logo... ISSUE

  ==================================================
  TOTAL ISSUES: 1
  ==================================================

  Unit logo
  Source: Brave
  Target:
  Rule Issues: untranslated_empty
  LLM Notes: LLM check failed
```

### LLM semantic checks

Requires [Ollama](https://ollama.com) running locally with the Mistral model pulled:

```bash
ollama pull mistral
```

Then run:

```bash
python qa_check_llm.py <file.xliff>
```

**Example output:**

```
Checking unit welcome_message... OK
Checking unit greeting... OK
Checking unit sign_out... OK
Checking unit logo... ISSUE

==================================================
TOTAL ISSUES: 1
==================================================

 Unit logo
  Source: Brave
  Target: Brave
  Rule Issues: same_as_source
```

---

## Supported Formats

| Format    | Extension        | Notes                                                 |
| --------- | ---------------- | ----------------------------------------------------- |
| PO/POT    | `.po`            | Full support — translated, untranslated, fuzzy counts |
| XLIFF 1.2 | `.xliff`, `.xlf` | `<trans-unit>` structure                              |
| XLIFF 2.0 | `.xliff`, `.xlf` | `<unit>/<segment>` structure, auto-detected           |

---

## Requirements

```bash
pip install -r requirements.txt
```

Dependencies: `polib`, `lxml`, `requests`

For LLM checks: Ollama running locally on `http://localhost:11434`

---

## Placeholder Patterns Detected

| Pattern           | Example                 |
| ----------------- | ----------------------- |
| Python named      | `%(username)s`          |
| Python positional | `%s`, `%d`              |
| Curly brace       | `{username}`, `{count}` |

---

## Allowlist — Identical Source/Target

Some strings are legitimately the same in Arabic and English. The following are excluded from identical-match flagging:

`OK`, `PDF`, `SMS`, `PIN`, `ID`

To extend the list, edit `SAME_IN_AR` in `qa_check.py`.
