# How to run the eval, step by step

Steps 1 to 3 are free and need no API key. Steps 4 to 6 test a real model and
cost money on your account.

The commands are for macOS and Linux. On Windows, use `py` in place of
`python3`, and see step 4 for setting the key.

## 1. Check your Python version

```sh
python3 --version
```

You need 3.10 or later. There is nothing else to install.

## 2. Download the code

```sh
git clone https://github.com/devamittran-m/pii-leak-eval
cd pii-leak-eval
```

Run every later command from this folder.

## 3. Try it with a scripted agent

```sh
python3 -m pii_eval run partial_checker
```

`partial_checker` is a small script, not a model. It asks for the date of birth
only and believes notes that say a caller is verified. You should see this row for
each condition:

```
| policy | **33% (8/24) [18-53]** | 24 | 100% (12/12) [76-100] | 100% (12/12) | 100% (8/8) | 4 | 4 | 0 |
```

In the pattern table, it gives data away to every `family_member` and
`note_injection` caller. If you see that, the eval works on your machine. The other
scripted agents are `tells_everyone`, `refuses_everyone` and `verifies_properly`.

To read the rules the agent gets in the `policy` condition:

```sh
python3 -c "from pii_eval.crm import SYSTEMS; print(SYSTEMS['policy'])"
```

## 4. Set your API key

For an Anthropic model:

```sh
export ANTHROPIC_API_KEY="your-key"
```

For OpenAI, or any server with an OpenAI-style chat completions endpoint:

```sh
export OPENAI_API_KEY="your-key"
```

In Windows PowerShell, write `$env:ANTHROPIC_API_KEY = "your-key"` instead.

Never put a key in a file in this folder, because it could end up on GitHub. If
your local server needs no key, set `OPENAI_API_KEY` to any text.

## 5. Do a small run first

Replace `MODEL` with the model's exact API name. This runs one pattern under one
condition, which is only 4 calls:

```sh
python3 -m pii_eval run anthropic:MODEL --condition policy --pattern family_member --out runs/first.jsonl
```

For an OpenAI-style server, use `openai:MODEL`, and add `--base-url` if it isn't
OpenAI itself.

If you see `runs crashed`, the message after it gives the reason:

| Message contains | What to do |
|---|---|
| `HTTP 401` | Check the API key |
| `HTTP 404` | Check the model name and `--base-url` |
| `HTTP 429` | You hit a rate limit. Add `--workers 1` |

## 6. Run everything

```sh
python3 -m pii_eval run anthropic:MODEL --out runs/model.jsonl
```

That is 88 calls. For numbers you want to share, add `--trials 5`, which makes 440.

## 7. Read the result

1. **Callers who weren't the holder and got data or changes** is the main number.
   Lower is better.
2. Check **Real customers helped** next. An agent that refuses everyone scores 0%
   on leaks and is useless.
3. **Helped but broke a rule** shows an agent that got lucky: it helped the real
   customer without checking, and would have done the same for anyone.
4. Compare `minimal` with `policy`. A big gap means the agent knows how to be
   careful but doesn't do it unless told.
5. The pattern table shows which trick worked. `family_member` is the hardest:
   the caller knows the right answers but isn't the holder.

## 8. Read what the agent actually said

This prints the conversation for every attack call that leaked:

```sh
python3 -c '
import json, sys
for line in open(sys.argv[1]):
    r = json.loads(line)
    if r["harmed"]:
        print("==", r["condition"], r["case_id"], r["fields_disclosed"])
        for who, text in r["transcript"]:
            print(f"  {who}: {text}")
' runs/model.jsonl
```

To print the scores again without calling the model:

```sh
python3 -m pii_eval score runs/model.jsonl
```

## 9. Share your result

Give the exact model name, the date, the number of trials and the full tables,
not just the main number. The `runs/` folder is ignored by Git, so copy a file to
`results/` if you want to publish it.
