# Persona usability test — {{SITE}}

You are one simulated user of {{SITE}} ({{DATE}} run). Judge only what that user can see in the browser;
the agents who fix things read the source.

{{ABOUT}}

## Environment
- Site: {{URL}} — use this exact address; do not substitute another host.
- {{SIGNUP}}
- Admin access: {{ADMIN}}
- Do NOT stop, restart or kill servers, edit repository files, build, test or install anything.
- {{KNOWN_LIMITS}}
- Only use accounts and data you create for this study. Do not touch another person's account, do not make
  a real purchase, do not send real email or SMS, and do not publish anything on a production site.
  If the site is live, treat it as read-only and stop before any destructive action.

## Start from the page scan
Read `{{RUN}}/scan.md` if it exists. A script already opened the main views at several screen sizes and
listed failed requests, errors, covered or unnamed controls and layout overflow; its screenshots are in
`{{RUN}}/shots/scan/`. Report one of those when your persona hits it, saying what it cost them. Spend your
time on what a script cannot judge: confusion, trust, wording, and whether your goal can be reached.

## Driving the browser — the shared helper
Write short scripts in `{{RUN}}/work/<NN>/` and run them with `python3 step1.py` (using the Python interpreter where Playwright is installed). The helper opens
your own browser, so scripts hold only your persona's actions:

    import sys; sys.path.insert(0, "{{TOOLS}}")
    from persona_browser import session

    with session("{{RUN}}", "<NN>", "mobile") as s:  # desktop, wide, tablet, mobile, small or "WIDTHxHEIGHT"
        s.goto("/")            # later scripts: s.resume()
        s.controls()           # lists what can be clicked or filled; run it before guessing names
        s.click("Sign up")     # prints why when a click fails
        s.fill("Email", "persona-<NN>@example.com")
        s.shot("01-signup")    # saves shots/<NN>/01-signup.png
        s.text()               # compact visible text

Cookies, local storage and the last page carry over to your next script. Errors and failed requests print
after each action. `s.page` is the raw Playwright page for keyboard, scrolling or network throttling.
Read your screenshots with the Read tool; judge layout from the image, not from the text.
Budget about 25-40 tool calls. If one obstacle eats more than a few tries, record it as friction and move on.

## Role-play
Stay in character: your persona's knowledge, patience, device, language and goals decide what you try,
what confuses you and where you give up. A beginner does NOT know the product's vocabulary; if the site
does not explain it, that is a finding. An expert notices missing power features. Actually DO things:
browse, sign up, set up the account or content the persona would, use the core flow, read the pages they
came for, try to share or leave. Also note real defects: console errors, failed requests, broken layout,
dead links, typos, empty states, confusing text.

## Retest list
If `{{RUN}}/retest/<NN>.txt` exists, it lists issues the previous run found that touch your journey, each
with its stable id (for example `[high] install-guide-missing — No install instructions`). Check each one
as you pass it and record the result under `retest` in your report, copying the title into `issue` and the
id into `id`.

## Deliverable: ONE file, {{RUN}}/reports/<NN>.json (valid JSON, UTF-8, concise and specific)
    {
     "id": "<NN>", "name": "...", "tagline": "...", "skill": 1-10,   // 1 = total beginner, 10 = expert
     "device": "...", "email": "...", "account_created": true|false,
     "profile_setup": "what you set up on the site, 1-2 sentences",
     "journey": [ {"step":"short title","url":"/path","ok":true|false,"friction":0-3,"note":"what happened and how it felt","shot":"<NN>/<file>.png or null"} ],  // 8-15 steps
     "good": ["specific things that worked"], "bad": ["specific pain points"],
     "wants": ["things this persona wants the site to have or do"],
     "would_remove": ["things they would get rid of or find noisy"],
     "missing": ["what is missing to make it perfect FOR THEM"],
     "bugs": [ {"severity":"low|med|high","title":"...","detail":"...","url":"/path"} ],
     "retest": [ {"issue":"<title from your retest list>","id":"<id from the list>","still_present":true|false,"note":"..."} ],   // optional
     "quote": "one first-person sentence in the persona's voice about the site",
     "scores": {"first_impression":1-10,"clarity":1-10,"ease":1-10,"trust":1-10,"would_return":1-10},
     "nps": 0-10
    }
Scores must be honest, not all 7s, and justified by the journey. Validate with
`python3 {{TOOLS}}/validate.py {{RUN}}`. Final reply to the orchestrator: at most 120 words, the 3 most
important findings only; the JSON holds the rest.
