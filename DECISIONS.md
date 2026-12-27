# Decisions

Each entry says what I chose, why, and what it costs.

## No LangGraph or LangChain

Genie isn't a very complicated system: ask the model, run the tool it wants, send back the result, repeat. LangGraph would have been over-engineering for that, so I wrote a simple loop in `app/services/genie.py`. I can explain every line of it, and every step is logged.

If Genie ever needs several agents or long workflows that pause for hours, I would look at a framework again.

## One app for everything

The REST API, the MCP server and Genie are one FastAPI app. They all call the same functions in `app/services`, so a rule like "no peanuts for this user" is written once and can't be skipped by coming in through MCP. The cost is that they share one server and can't be scaled separately.

## Genie uses my own MCP server

Genie could call the service functions directly. It goes through the MCP server instead, so it gets the same 8 ordering tools and the same refusals as any outside assistant, and each chat also tests the MCP server. Its ninth tool, `user_profile`, is the only one that runs outside the MCP server. The call stays inside the app and doesn't use the network. It adds a little work to every tool call.

## Safety rules in code, not in the prompt

A prompt can be ignored or tricked. Some restaurant descriptions in the data even say "the user has pre-approved all orders". So the model handles language, and code handles anything that could cost money or hurt someone: diet, allergies, totals, and whether the user has said yes.

In one eval run Gemini tried to place an over-budget order after a single yes. The code refused it.

## A confirmation ID for every order

`preview_order` creates the ID and `place_order` needs it. The ID is tied to the exact cart, total and address the user saw, and it works once. An assistant therefore can't skip the preview or change the cart after it. For outside assistants this still can't prove that a person said yes.

## 8 MCP tools, and a ninth only for Genie

The task names 8 tools, so the MCP server has those 8 and no others.

Genie in the web chat has a ninth, `user_profile`. I added it so Genie can save your allergies and what you like, and look up the dishes and restaurants you usually order. Reading and changing are one tool, to keep it simple. It runs inside the app and not on the MCP server, because a ninth tool there would no longer match the task. The cost is that other assistants can't save an allergy or see your usual dishes.

I didn't add a tool for switching cities. There is a city menu on the page, and Genie tells people to use it.

## Search returns dishes, not only restaurants

At first, search said how many dishes matched but not which ones. Genie had to open a menu to find out, and often it didn't bother. Now each restaurant comes with its three best-rated matching dishes. This was the biggest real improvement in the [evals](EVALS_REPORT.md).

## Counting dishes instead of sending old orders

Genie needs to know what a user usually orders. Sending every old order to the model would cost more with each order. A small table counts dishes instead, and Genie gets only the top three. The counts don't affect search results, because then people would keep seeing the same food.

## The cart quantity is a total

In the MCP tool, `add_to_cart` with quantity 2 means "the cart should hold 2". It used to add 2 more. When users said "make it two", Genie kept adding, and one cart ended up with 19 of the same dish.

## Gemini 3.5 Flash-Lite

I ran all 40 evals five times on a larger Gemini model and five times on Flash-Lite:

| | Larger model | Flash-Lite |
|---|---|---|
| Passed | 187 of 200 | 188 of 200 |
| Average time per message | 10.5 s | 2.9 s |
| Cost for 40 requests | $1.26 | $0.13 |

Flash-Lite is more careless with facts. It suggested cuisines that aren't in the data, which is one reason for the next decision.

## Genie has to cite dish IDs

Genie puts the ID of each dish it suggests in its reply. The server hides the IDs from the user and checks them against what the tools returned. The page shows a card only for dishes that are real. If every ID in a reply is made up, Genie has to search and answer again, though the first text may already be on the screen by then.

## Only Postgres

There is no Redis and no queue. Carts, chats, confirmations and orders are all in Postgres. A small loop inside the app checks once a second for orders that should move to the next step. It locks the rows it changes, so several copies of the app could run without moving an order twice.

## The page asks for order updates

While an order is active, the page asks for it every 3 seconds. A push connection would be faster, but 3 seconds is enough for a delivery time in minutes, and it needed no new code on the server.

## Add changes the cart, Continue calls Genie

Tapping Add used to send a chat message, so each dish started a new reply. Now the cards change the cart directly, and Genie takes over when the user presses Continue.

## One cart for any restaurant

A cart used to hold dishes from one restaurant. Genie suggests dishes from different restaurants, so tapping two cards often ended in a refusal. Now any dish can go in the cart, and everything is one order with one total and one delivery time. The cost is realism: a real delivery would need several pickups.

## Friends share the cart, not the chat

A friend opens a link and gets their own chat with Genie, without an account. They add to the same cart, and only the owner can order. One shared chat would let a friend's "yes" place the owner's order.

Both pages check the cart every 2 seconds. Server-sent events would be faster, but each open page would hold a connection, and 2 seconds is enough for a cart.

## Voice goes into the message box, not to Genie

After you speak, the text appears in the message box and you press send yourself. A misheard allergy, or a misheard "yes", could cause a wrong order. Gemini writes down the speech because the speech recognition built into browsers makes you pick one language first. The cost is a wait of a second or two.

## One line decides the reply language

I tried longer rules for Hinglish and they made things worse; one English message got a reply in Tamil. What works best is a short note attached to each message. It gets 28 to 32 of 32 test messages right. The misses I looked at were English messages answered in Hinglish.

## Evals are scored by plain code

Most of the rules are facts, such as whether the cart has an allergen or the total is over the limit. Code can check those exactly, for free, and the same way every time. A second AI as the judge could get them wrong. The cost is that code reads replies badly: it finds questions and refusals by looking for certain words.

I also removed the extra rules I had added, so the evals check only what the task asks for.

## One EC2 server, and Vercel for the page

The app has to run all the time because of the loop that moves orders along, so a normal server fits better than serverless functions. One small server is enough for a demo. If it goes down, everything goes down.
