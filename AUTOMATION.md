# Daily tech / AI Instagram Reels

AI Lingo GitHub Actions automation: fresh RSS news or a word from the Ai Lingo list -> Gemini script -> separate editorial check -> Gemini narration -> original motion graphics -> Cloudinary -> official Instagram publishing. Two Reels a day, in English with an everyday analogy: AI news at 9 AM IST and a word-of-the-day lesson at 7 PM IST. No paid API is intentionally used. Free quotas and model availability can change. If a service fails, the run fails rather than buying credits or publishing an invented story.

## 1. Accounts and prerequisites

- GitHub Actions stores previews as artifacts for two days. In a public repository, signed-in readers can download them. Use manual previews unless recurring generation is desired.
- Gemini: create a key in a free-tier project at https://aistudio.google.com/apikey. Do not enable paid billing if you need a strict zero-cost setup. Verify `gemini-3.1-flash-lite` and `gemini-3.8-flash-tts` (and the backups `gemini-3.5-flash-lite` and `gemini-3.8-flash-lite-tts`) are available to your project: https://ai.google.dev/gemini-api/docs/pricing . You can set model IDs through repository variables later. A news preview uses two text requests and one TTS request. If the first draft misses the narration word count, one additional text request revises it before fact-checking. If the fact-check rejects a draft, or a draft can't be used (its narration is still the wrong length after two rewrites, or it repeats a recent topic), a different story is drafted, up to three drafts. Each extra draft uses two to five more text requests. When Gemini is temporarily busy or rate-limited (HTTP 429 or 5xx), each Gemini request is retried after 15 and 45 seconds. If the model is still busy, the run switches to a backup model for the rest of that run (`gemini-3.5-flash-lite` for text, the other 3.8 voice model for narration), which is retried after 15 seconds, 45 seconds and 2 minutes. Cloudinary and Instagram calls are never retried.
- Cloudinary: create a free account at https://cloudinary.com/users/register_free . In the console, get your cloud name, API key and API secret. The upload is public temporarily so Meta can fetch it, and is deleted after confirmed publishing. Do not use this for private material. Check your Cloudinary dashboard for orphan assets after failed runs; free plan credits include upload processing, storage and delivery. Avoid enabling paid plans.
- In the Meta app, open **Instagram API → API setup with Unified login**. Select the Instagram-compatible publishing configuration, the business portfolio and the target professional Instagram account. Authorize `instagram_basic` and `instagram_content_publish`. For the app-role account, accept the tester invitation in Instagram.
- Under **Generate access tokens**, use **Generate token** beside the Instagram account and complete the authorization. Save the resulting business integration system user access token and the Instagram account ID directly in the matching Actions secrets. The publisher uses `graph.facebook.com`. Follow the expiry Meta shows for the selected configuration. [Meta Unified Login guide](https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-unified-login)

## 2. GitHub secrets and variables

Go to Settings -> Secrets and variables -> Actions -> New repository secret. Enter the following **secrets**, not repository variables:

| Secret | Value |
|---|---|
| GEMINI_API_KEY | Free-tier AI Studio key |
| IG_ACCESS_TOKEN | Business integration system user access token from Unified Login |
| IG_USER_ID | Instagram professional user ID |
| CLOUDINARY_CLOUD_NAME | Cloudinary cloud name |
| CLOUDINARY_API_KEY | Cloudinary API key |
| CLOUDINARY_API_SECRET | Cloudinary API secret |

Keep the access token in GitHub Secrets. Renew it before the expiry shown by Meta and replace the secret. No token is written to Git history.

To confirm the secrets, run **Check service connections** from Actions on the default branch. If Meta rejects IG_USER_ID, the run lists the Instagram accounts shared with the token and shows the account ID to save for @techsimplified2025. Meta's error code is reported; the token and Meta's responses are not.

Set GitHub Actions budgets to block paid usage where available, and do not enable metered overages. The Reel job has a 45-minute hard limit; a normal run takes about 10 minutes. If an Ubuntu package mirror stalls while ffmpeg and the fonts install, the step gives up on that mirror after a few minutes and tries two others. Verify your included usage in your account's billing panel. Schedules can be delayed by GitHub.

## 3. Test and enable

1. Run **Daily AI Reel** manually with `voice_demo` checked to hear the evergreen voice test. Leave it unchecked for a news preview. Download the artifact to review the video and caption. The preview job uses only the Gemini secret.
2. Daily routine: two Claude scheduled tasks start **Daily AI Reel**, because GitHub's own schedule has run hours late. At 07:23 IST one starts the news Reel (`reel_type` news), which posts at 9 AM. At 17:23 IST the other starts the lesson (`reel_type` lesson), which posts at 7 PM. Both run with Hindi subtitles and `auto_publish` on. When a preview passes the fact-check, the **ready** job attaches the video to a prerelease and opens a **Posting at 9 AM** or **Posting at 7 PM** issue with the video link, the caption and the run link. GitHub notifies the owner. The **publish** job waits until the posting time (`POST_AT` in the workflow) and posts the Reel with the AI label, then comments on the issue and closes it. To stop a post, cancel that run before its posting time. A run started more than four hours before its posting time doesn't post, and a run started after it posts straight away. Auto-posting needs `ENABLE_PUBLISH=true` and is limited to one news Reel and one lesson a day. Without `auto_publish`, the issue is a **Reel ready** note to post from the Instagram app with the AI label on. Instagram drafts live only on the phone, so no API can create one. Every news story is recorded as `prepared` in state.json, so later previews choose a different one. The fourteen newest videos are kept, and older ready issues are closed. Leave `ENABLE_DAILY_PREVIEWS` unset to avoid a second daily preview from GitHub's schedule. Preview runs without `auto_publish` cannot publish. A run from any branch but the default one stops after the preview, so changes can be tested safely.
3. After reviewing a specific news preview, the repository owner can set `ENABLE_PUBLISH=true` and manually run **Publish reviewed Reel** on the default branch. Enter the numeric artifact ID shown in the preview upload step and check the approval box. The publisher downloads that exact artifact, checks its source workflow and uses its video and caption. The only demo that can be published is the unchanged built-in RAG explainer, in English or with its Hindi subtitles, and only once. One news Reel and one lesson are allowed per IST day; tick **second post today** to allow a second of the same kind, never more. Keep the switch off during setup.
4. Publishing records post history in state.json. The default branch must allow this workflow to push state updates. Optional variables include BRAND_NAME, TTS_VOICE, GEMINI_MODEL, GEMINI_BACKUP_MODEL (set it to the same model as GEMINI_MODEL to turn the backup off), TTS_MODEL and IG_API_VERSION.

## 4. Design and safety details

- 1080×1920 H.264 / AAC video at 30 fps. Each scene uses original moving illustrations and short captions. The RAG demo animates a library-hours lookup. The interoperability explainer illustrates the universal charging cable analogy. News scripts choose visual metaphors for each passage. Scene cuts follow nearby pauses in the narration. Caption timing within a scene is approximate. The animation runs locally with Pillow and FFmpeg.
- The feed entries are treated as untrusted data. Only the preceding 72 hours of dated news are eligible. Script and independent model check use available RSS summaries, not full articles. Source attribution is attached to the caption. AI-assisted checking is not a guarantee of accuracy; test and spot-check periodically. When the independent check rejects a draft, the run log lists its reasons and the sources used. The draft gets one repair of exactly those issues and a fresh independent check. If it still fails, or can't be used, a different story is drafted, up to three drafts per run. Gemini outages still stop the run straight away. If no suitable story or model response is found, no post is created. No hard daily posting guarantee.
- Exact duplicate topic, term, source URL and reuse of a published preview are prevented using history, as is a second news Reel or lesson on the same IST day unless the owner allows it. Similar stories under different titles may still recur.
- Before the irreversible publish call, the bot persists the container ID. If the call is ambiguous, the next run checks whether Meta marks it published. Otherwise the bot stops to avoid duplicates. Check your Instagram account before clearing `pending` manually from `state.json`. If the post actually appeared, add its record to `published` before clearing `pending`. Do not reset history blindly.
- The temporary Cloudinary asset is deleted after confirmed publishing. On upload/container/polling failures it might remain; remove failed assets manually after confirming they are not needed.
- Every post is created with `is_ai_generated=true`, which applies Instagram's "AI info" label. The narration is a realistic AI voice, and Instagram does not recommend unlabelled realistic AI audio to non-followers. News captions also say AI-assisted. Captions keep to five hashtags, Instagram's limit, and do not ask viewers to share or comment. Avoid posting sensitive, speculative, or copyrighted material.
- The Gemini demo completed on 7 December 2026. Cloudinary and Instagram authorization still need verification before live use. Free access is subject to region, quotas and approval. The demo uses exactly the same Gemini voice engine as production. No robotic offline fallback is permitted.

## 5. Evening lessons

Each lesson teaches one word from the [Ai Lingo](Ai%20Lingo) list, in the file's order. A word listed twice is taught once. A word that any Reel has already explained goes to the back of the line, and when every word has been taught the list starts again from the top. A lesson counts as taught only once it has posted, so a word whose post was stopped or failed comes up again the next day. To add a word, add it to that file in the same form: a numbered term, then a Meaning line and an Analogy line.

The script has five scenes: a hook, the analogy, the meaning, an everyday example and a line to remember. It starts from the list's analogy and replaces it only if it would mislead. The independent check rejects a lesson that gets the word wrong, overclaims or leaves jargon unexplained. A rejected draft gets one repair, then a second draft; after that, the next word gets the same two tries. The run log keeps the narration. The caption opens with the word and ends with at most five hashtags.

`lessons.py` reads the list. `lesson_art.py` draws the word card, which is also the cover on the profile grid, the driving and cooking scenes for the analogies, and the on-screen cards with the plain meaning and the line to remember.

## Natural voice preview and configuration

To add Hindi subtitles, select **Add Hindi subtitles and keep the English narration** in **Daily AI Reel**. Hindi captions appear a phrase at a time beneath the animation. The Instagram caption stays in English. News previews use one additional Gemini text request, then check the translations against the narration during editorial review. The voice demo uses a fixed Hindi translation.

Set the repository variable `HINDI_SUBTITLES=true` to use Hindi subtitles for scheduled previews. Set the same environment variable for a local run. The local renderer needs fontconfig, Noto Sans Devanagari and Pillow with RAQM text shaping.

Default voice: `Sulafat` (warm). Other options: `Achird` (friendly), `Aoede` (breezy), `Puck` (upbeat), `Charon` (informative). Audition voices at https://aistudio.google.com/generate-speech. Set repository variable `TTS_VOICE` to the preferred name. The workflow uses the Gemini 3.8 Interactions API with explicit speech style metadata and gentle FFmpeg loudness normalization. No eSpeak fallback. Keep billing disabled to remain on the free tier.

For an evergreen voice test: Actions -> Daily AI Reel -> Run workflow -> check `voice_demo`, then start the run. This requires only `GEMINI_API_KEY`, produces a full sample Reel and never publishes. Download the artifact and listen. The naturalness of synthetic narration is subjective and the audio duration check cannot detect every omitted or repeated word; listen to the preview before enabling live posts.

Local Linux test: set GEMINI_API_KEY in your secure environment, install requirements, ffmpeg, ffprobe and DejaVu Sans, then run `python main.py --demo`. On macOS use GitHub Actions instead. No API key should be committed or shared in chat. Listen to the downloaded preview to review the delivery and pronunciation.
