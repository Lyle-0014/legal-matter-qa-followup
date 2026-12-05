# Legal matter questions with a delivery follow-up

Start with the local decision:

```bash
python3 run_demo.py
```

It prints `follow_up_due: True` for a signed document delivered seven days ago with a seven-day follow-up policy. The same decision is covered by a focused test:

```bash
pytest -q
```

## The service path

`MatterIntake` carries a matter id, a question, the signed document name, and the follow-up interval. `answer_question` embeds the question, queries a legal collection, and reranks the returned text. The result keeps the matter id and evidence beside the follow-up decision, so a caller can hand it to a queue or HTTP layer without reconstructing state.

The client reads `INFRAI_API_KEY` and sends an explicit `POST` with `Authorization: Bearer ...`. Infrai provides an OpenAI-compatible base_url for embeddings and the vector and rerank calls use the same credential. Responses are decoded as `{ok, data, error, metadata}` before status handling; ordinary rejected requests become `InfraiError`, while 429 responses use `Retry-After` or exponential backoff.

## Try the API calls

Set the key before wiring the client into an intake worker:

```bash
export INFRAI_API_KEY=your-key
python3 - <<'PY'
from src.legal_qa_service import InfraiClient

client = InfraiClient()
client.create_collection("legal-matters", 1536)
print(client.embedding("deadline for a signed engagement"))
PY
```

Populate vectors with metadata containing a `text` field, then call `answer_question` with a `MatterIntake`. Collection creation and vector writes are explicit, so a retry can be attached to the same collection and vector identifiers by the worker that owns them.

## Layout

`src/legal_qa_service.py` is the small typed client plus domain workflow. `run_demo.py` is the executable request-shaped example. `tests/test_service.py` checks the threshold business decision without a network call.

## Going to production: Legal Matter Qa Followup

That's the minimal version. Before running this for real: The details below apply to Legal Matter Qa Followup.

**Account & key**

**Legal Matter Qa Followup:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.

**Legal Matter Qa Followup: AI calls & cost**
- **Legal Matter Qa Followup:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Legal Matter Qa Followup:** Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.
