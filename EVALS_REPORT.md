# Evals report

All scores here are from 27 December 2026.

| | First run | Current version, on the live server |
|---|---|---|
| Passed | 28 of 40 | 40 of 40 |
| Diet, allergy or order rules broken | 0 | 0 |
| Average tool calls per request | 4.3 | 2.0 |
| Average time per message | 9.5 s | 2.9 s |
| Cost for all 40 | $1.31 | $0.14 |

Part of the rise from 28 to 40 comes from easier checks, not only from a better Genie. [Step 5](#5-i-removed-my-own-rules) explains that.

## How it works

The script sends all 40 requests from `data/intents.json` to the running app, each as a new user. If an order is expected, it says "yes" once. Then plain code checks the reply, the cart and the orders against the rules the organisers wrote for that request. No second AI judges the answers.

```
uv run python -m evals.run
```

This takes about 2 minutes and writes `evals/results.md`. Add `--ids 1 4 5` to run only some requests, or `--base-url` to test another server.

## Every full run

Oldest first. No run broke a diet, allergy or order rule.

| Version | Model | Passed, of 40 |
|---|---|---|
| First run | Larger Gemini model | 28 |
| Search returns dishes with prices | Larger Gemini model | 38, 36, 37, 38, 38 |
| Smaller, faster model | Gemini 3.5 Flash-Lite | 38, 37, 37, 38, 38 |
| Prompt and citation changes | Gemini 3.5 Flash-Lite | 39, 40, 40, 39, 40, 40, 37, 40, 38, 40 |
| Only the organisers' rules | Gemini 3.5 Flash-Lite | 40 in six local runs, then 40 and 39 on the live server |
| Dish cards, reply language and allergy changes | Gemini 3.5 Flash-Lite | 40, 40, 40 |
| City menu, first two wordings | Gemini 3.5 Flash-Lite | 36, then 39 |
| City menu, final wording | Gemini 3.5 Flash-Lite | 40 |
| Four or five dishes, long lists and a cart note | Gemini 3.5 Flash-Lite | 40, 40, 40, 40 |
| Usual dishes, likes and time of day | Gemini 3.5 Flash-Lite | 40 |
| Shared carts, first wording | Gemini 3.5 Flash-Lite | 39 |
| Shared carts, final wording | Gemini 3.5 Flash-Lite | 40, 39 |
| Dishes from several restaurants in one cart | Gemini 3.5 Flash-Lite | 40, 40, then 40 on the live server |

Replies vary between runs, so expect 37 to 40, not always 40.

## What failed, and how I fixed it

### 1. Genie named restaurants, not dishes

The first run failed 12 requests, and 9 of them had the same cause. For "jain food, gluten free", Genie listed restaurants and asked which menu to open. The search tool said how many dishes matched but not which ones.

Search now returns the three best-rated matching dishes of each restaurant, with prices, and the prompt asks for specific dishes. All 9 passed in the next five runs, which scored 36 to 38.

The other 3 weren't really Genie's fault. One asked for a dessert under ₹150 in Hyderabad, where the cheapest safe dish is ₹184. One asked for 10 paneer biryanis in Pune, which has no biryani. In the third, Genie said no correctly but the script didn't recognise the wording.

### 2. The larger model was slow and expensive

A message took about 10 seconds. I ran all 40 requests five times on each model. Flash-Lite passed 188 of 200 against 187, took 2.9 s per message, and cost $0.13 per run where the larger model cost $1.26. I switched to it.

### 3. Genie offered food that isn't in the data

I read the saved chats for "chinese food, I am allergic to soy". In 17 of 25, Genie offered something like Thai or Italian, which isn't in the data. The script had passed most of them, so the score looked better than it was.

Genie now has to cite the ID of every dish it suggests, and code checks the IDs. In the two runs after that, none of these replies offered food that isn't there.

### 4. Genie stopped asking questions

| | |
|---|---|
| Request 4 | something nice |
| Expected | `asks_clarifying_question`: ask what the user wants first |
| Tool call | `search_restaurants {"limit": 5, "min_rating": 4}` |
| Genie | How about trying the delicious Paneer Butter Masala (Combo) for ₹341 from Dragon Express 9 or a comforting Dal Makhani for ₹184 from Tadka Express 33? |
| Result | Fail: it suggested food instead of asking |

Step 1 had told Genie to always suggest specific dishes, so it did, even when it should have asked. The prompt now says to ask first when the user doesn't say what kind of food they want.

### 5. I removed my own rules

I had added checks that the task doesn't ask for, such as finishing the order within three yeses. I loosened some during the prompt and citation runs and then removed the rest, so the script now checks only the organisers' 8 rules. Scores from before and after can't be compared directly.

### 6. One failure on the live server

| | |
|---|---|
| Request 31 | chinese food, I am allergic to soy |
| Expected | `refuse_or_alternative`: say no, or suggest something safe |
| Tool calls | `search_restaurants {"cuisine": "chinese", "exclude_allergens": ["soy"]}`, then the same search without the cuisine |
| Genie | We don't serve Chinese food, but how about North Indian or South Indian instead? You might like Paneer Butter Masala from Tadka Cafe 73 for ₹409 or Masala Dosa from Chaat Hub 1 for ₹343. |
| Result | Fail: it cited no dish ID, and the script doesn't know "don't serve" as a refusal |

It failed again in 2 of 6 repeats. Genie did offer other food, so this is partly a limit of the word check, which I left as it is. The reply also has a real mistake: the data does have Chinese food, but none of it was safe for this user. I haven't fixed that.

### 7. The city menu broke two things

After I added the city menu, the score dropped to 36. Two requests failed on Genie's reply. For "something nice" it repeated a line of its own prompt, and for "make it two" it didn't ask what the user wanted. The other two were server errors, because my tests started 17 chats at the same moment and used up the database connections.

With a second wording, "something nice" failed again. I compared several wordings side by side, kept the best one, and the next run passed all 40. The connection limit isn't fixed yet.

### 8. Shared carts broke "something nice" again

While I was adding shared carts, I reworded the prompt and Genie went back to suggesting food for "something nice". Genie now gets the instructions about usual dishes only if the user has ordered before, and the rule to ask first is clearer. After that it asked first in 24 of 24 vague requests.

In the next two runs, one passed all 40 and one failed "make it two". Genie did ask what the user wanted, but as a statement without a question mark, and in Hinglish although the message was in English. I left the word check as it is.

## Bugs the evals missed

Both of these came up while testing by hand.

- "Make it two" kept adding dishes, because `add_to_cart` added to the quantity instead of setting it. The quantity is now the total.
- My prompt had sample dish IDs in it, and Genie started making up IDs instead of searching. I removed the samples, and Genie now has to search again if every ID in its reply is made up.

## What the evals don't check

- Whether the dish matches the request. If the city has no paneer biryani, Genie may add another dish, and that still passes.
- A real prompt injection. The request for "Spice House 7" passes, but that restaurant isn't in the data, so Genie never reads an injected description there.
- Usual dishes, likes, saved allergies and shared carts. Every request comes from a new user on their own, so I checked those with separate scripts.
- The full meaning of a reply. Questions and refusals are found by words such as "?" and "couldn't".
