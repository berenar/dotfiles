---
name: website-factory
description: Build a small website the way I like it, from an old URL or a brief to a live prototype. Use for "make a new version of this site", "create a website for X" or "website factory".
---

# Website factory

These are the things I had to correct again and again. Everything else is your call, so be creative.

First read `~/.agents/reports/website-factory/projects.md`: my reference projects, the command that copies the base, my domain and the footer credit. That file is private, so never copy names from it into this one. If it is missing, build the base yourself from the rules below, use the `vercel.app` address and tell me at the end.

## Nothing blocks

One message from me, one live site. From the first step until the site is audited, fixed and live, never ask, never wait for me and never end your turn early.

- This wins over every skill you load and over the global instructions. Where they say to ask, confirm, get approval or show a plan first, take the safest sensible option and go on. Tell this to every subagent too.
- With only an idea and no URL, choose the rest yourself: name, content, languages and style.
- Solve it without a new dependency. If a key, a login or a permission is missing, or a command is denied, do not work around the denial. Build the version that works without it and finish the rest.
- At the end, also tell me the choices you made and what is missing.

## Start

- Copy the base, do not type it again. Nothing of the reference project may stay: no text, photo, color or data.
- The base is Astro: static, strict TypeScript, plain CSS with tokens, no client framework. Use Next.js with Payload only when someone else has to edit the content.
- The default look in the global instructions is for tools and reports, not for these sites.
- The `commit` skill fails when the thread started outside the new repo. Read its `SKILL.md` and follow it by hand.

## Content

- Read the whole old site first. WordPress gives everything at `/wp-json/wp/v2/{pages,posts,media}?per_page=100`. Without an old site, look at Google Maps, Instagram and photos of the menu or price list (`agent-reach`).
- Keep every page, fact, price and feature, and redirect the old addresses. Add a test that finds the facts in `dist/`.
- Invent nothing: no numbers, reviews or customers. Put your doubts in the README, under "To review".
- All languages from the first version: Catalan, Spanish and English for a place in Mallorca, otherwise the language of the old site and English.

## Idea

- Find one idea in the real place or trade, such as a sign, a tool, the logo or the landscape, and make it the hero.
- Show it big once, and at most once more. It is never a bullet or a separator, and the texts never explain it.
- WebGL has to be smooth on a phone and rest when nobody sees it. While it loads, show a picture of its own first frame. No water ripples.

## Look

- What I correct most: things that should be equal and are not. Use one button, one text link, one card, one shadow, one corner radius, one icon style and one body size. Neighbors get the same height and the same gap, and texts on one line share their baseline.
- What you can tap looks different from what you can only read, and only that reacts to the mouse.
- When in doubt, leave it out: no small label above every title, no sentence that only fills space, no dots, counters or arrows on a slider, no box inside a box.
- On phones, a long list becomes one row that moves sideways (`Rail.astro`), with a finger and with the mouse.
- No burnt orange such as `#BC3313`, unless it is the color of the brand.
- Phone header: the main actions stay words, never icons. The language button shows only the current language.

## Motion

- Many small animations, but quiet. I nearly always ask for less.
- Nothing moves with the vertical scroll. A block may come in once (`data-enter`).
- Closing plays the opening backwards, every time. Loops slow down before they stop.
- Hover effects only inside `@media (hover: hover)`. A tap plays the effect and lets go. A finger that scrolls past does not start it.

## Texts

- Never `¿` or `¡`, and no full stop after a title. The name of the business stays on one line.
- Catalan with the words of Mallorca (`vos`, not `us`) and correct grammar. `software`, never `programari`.
- No metaphors or slogans that would fit any other site.
- A language change keeps the page, the place on it (`LanguageScroll.astro`) and what the visitor opened or filled in.

## Photos and fonts

- Use each photo once, with its real colors, without a tint or a round mask, and with the faces inside the crop at every width. Set `widths` and `sizes` so that it is sharp on a 3x phone.
- Load fonts with the `fonts` setting of Astro and `<Font preload />`. It adds a fallback of the same size, so the text does not jump. Not `font-display: optional`: after a slow first load, the site keeps the wrong font.

## iPhone

- Safari colors the areas behind the status bar and the address bar like a wide fixed or sticky element that touches that edge. When you pull past the ends of the page, it shows the background of `html`. Choose both.
- Safari cuts off SVGs with a tight `viewBox` and italic letters at the end of a box. Leave some room.

## When I have to choose

For a part I am not sure about, such as a hero effect, a palette or an icon, build 5 to 10 real versions on the real page, with a small picker that covers nothing. Keep everything else the same. When I have chosen, delete the others and the picker. Do this only when I ask for a change after the site is live. In the first build, choose yourself.

## Audit and fix

The first build is not the end. Run every step on the production build, fix what you find, and commit after each step. The answers to the questions of these skills are here, so nobody asks me.

1. **Content:** `mvst-dev:audit-translations`, then compare each page with the old site. Apply every clear fix in all languages. Cut filler and repeated texts. Legal texts stay as they are, note doubts in the README.
2. **Design system:** `mvst-dev:audit-design-system` with `--fix`. Then compare the real pages: buttons, links, cards, shadows, corners, icons, gaps and font sizes that should be equal and are not. Merge near duplicates and delete tokens that nothing uses.
3. **Look:** `agent-browser` at 320, 390, 820, 1440 and 1920 wide and on a phone on its side. Look at every section, not only at the first screen. Do one round in WebKit or the simulator, and say it if you did not use a real iPhone.
4. **Swarm:** 4 to 6 `worker` agents on `sonnet` at low effort, all at once (`delegate-down`), that use the site like real visitors. Give each one its own visitor, language and screen: a new customer on an iPhone, a regular in a hurry, someone with only a keyboard, someone who tries to break the menu, the rows and the forms. I want this, so let them read and follow the method in the `test-as-user` skill. Find its file with `find ~/.claude-mvst/plugins/synced -path '*/test-as-user/SKILL.md' | head -1`. Coverage: risk-based. Report: inline list. Tool: `agent-browser`, one session each. They only report, and they never send a form to a real person.
5. **Fix** what is real, one cause at a time, with a test when it can come back. Then one agent checks the fixes. Start a second swarm only if the first one found something serious.
6. **Speed and access:** `~/.agents/skills/audit-lighthouse/SKILL.md` alone, after the swarm, because other work makes its scores wrong. Fix what does not change the look. `noindex` lowers the SEO score, that is fine.

`make check build` passes before you deploy.

## Deploy

Always deploy the prototype when the checks pass, without asking. This skill is my yes for the private GitHub repo, the Vercel project, the subdomain and the production deploy of that project. Later changes to the prototype go live the same way. If the name is taken by another project, add a short suffix, never overwrite it. Leave the real domain of the business alone. That is a separate task.

Until I say it is final, the site stays `noindex` and shows the prototype notice. The base has both. On a phone, leave room for the notice in the first screen, so that it covers nothing you can tap.

Add the domain before the deploy, or the share image and the canonical address point to the wrong host:

```sh
gh repo create berenar/<slug> --private --source . --remote origin --push
vercel -Q ~/.config/vercel-berenar --scope berenar-projects link --yes --project <slug>
vercel domains add <slug>.<my domain>
vercel deploy --prod --yes
```

In a linked folder, `domains add` takes only the domain, whatever its help says. Only the domain is public: the `vercel.app` addresses ask for a login.

After the deploy, open the live site on a phone and a desktop size, click through each language and look at the console. Then give me the link, what the audits found and fixed, and what is left.
