# Lab 8 · Research and summary pipeline

`SequentialAgent` runs `researcher` and then `summarizer`. The researcher writes its answer to the session's `research_findings` key. The summarizer reads that key when composing the final answer.

The default research tool uses Wikipedia article introductions and URLs. The course's Google Search grounding is available by setting `LAB8_USE_GOOGLE_SEARCH=1` when using a Gemini project that supports it. Gemini API Free Tier pricing excludes Google Search grounding on the starter model. [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing) · [Wikipedia search API](https://www.mediawiki.org/wiki/API:Search)

## Results

The recorded run compared eclipses and transits. The researcher made two `search_wikipedia` calls and saved its findings under `research_findings`. The summarizer then produced a sourced comparison. All three links in its final response matched URLs returned by the tool. [Agent handoff trace](agent-run-evidence.txt)

## Reproduction

```bash
uv pip install -r Lab8-multiagents-simple/requirements.txt
GEMINI_MODEL=gemini-3.6-flash adk web Lab8-multiagents-simple
```
