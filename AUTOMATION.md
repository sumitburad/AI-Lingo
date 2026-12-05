# Daily tech / AI Instagram Reels

AI Lingo GitHub Actions automation: fresh RSS news -> Gemini script -> separate editorial check -> Gemini narration -> original animated cards -> Cloudinary -> official Instagram publishing. One Reel a day, English, with an everyday analogy. No paid API is intentionally used. Free quotas and model availability can change. If a service fails, the run fails rather than buying credits or publishing an invented story.

## 1. Accounts and prerequisites

- This project is installed in `sumitburad/AI-Lingo`. The repository is currently public: manual previews are supported, but **make it private before enabling live publishing** (Settings → General → Danger Zone → Change repository visibility). The workflow deliberately blocks scheduled/live publishing in a public repository to protect token state. Do not upload `output/` or any credentials.
- Gemini: create a key in a free-tier project at https://aistudio.google.com/apikey. Do not enable paid billing if you need a strict zero-cost setup. Verify `gemini-3.1-flash-lite` and `gemini-3.8-flash-tts` are available to your project: https://ai.google.dev/gemini-api/docs/pricing . You can set model IDs through repository variables later. The workflow calls the text model twice and TTS once per successful video.
- Cloudinary: create a free account at https://cloudinary.com/users/register_free . In the console, get your cloud name, API key and API secret. The upload is public temporarily so Meta can fetch it, and is deleted after confirmed publishing. Do not use this for private material. Check your Cloudinary dashboard for orphan assets after failed runs; free plan credits include upload processing, storage and delivery. Avoid enabling paid plans.
- Instagram: change the target account to Creator or Business (professional). Create a Meta developer app at https://developers.facebook.com/apps/ with Instagram API **with Instagram Login** (not Facebook Login). In the Instagram API setup, add the target professional account to your app/tester roles if required, accept the invitation in Instagram, and authorize `instagram_business_basic` and `instagram_business_content_publish`. Standard access can cover your own app-role account; other accounts may require app review/advanced access. The Instagram Login route does not require a Facebook Page. Meta UI and app eligibility vary. Use the official app dashboard and guide: https://www.postman.com/meta/instagram/overview .
- Generate a valid **long-lived Instagram user access token** and get the account's Instagram user ID from the API setup or `/me?fields=user_id,username` on `graph.instagram.com` (use the selected Graph API version). Do not use a Facebook Page token. If the dashboard gives a short-lived token, exchange it for a long-lived token using Meta's Instagram Login token exchange endpoint (`GET https://graph.instagram.com/access_token`, grant_type=ig_exchange_token, client_secret=Instagram app secret, access_token=short-lived token) in a secure local client. Never paste tokens into chats or public URLs. Verify account ownership and permissions before enabling.

## 2. GitHub secrets and variables

Go to Settings -> Secrets and variables -> Actions -> New repository secret. Enter the following **secrets**, not repository variables:

| Secret | Value |
|---|---|
| GEMINI_API_KEY | Free-tier AI Studio key |
| IG_ACCESS_TOKEN | Fresh long-lived Instagram user access token |
| IG_USER_ID | Instagram professional user ID |
| CLOUDINARY_CLOUD_NAME | Cloudinary cloud name |
| CLOUDINARY_API_KEY | Cloudinary API key |
| CLOUDINARY_API_SECRET | Cloudinary API secret |
| STATE_ENCRYPTION_KEY | A newly generated Fernet key, see below |

To generate the key locally (Python installed):

```sh
python3 -m pip install cryptography
python3 -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())'
```

Keep the generated key private. The bot stores its refreshed Instagram token encrypted in `state.json`, never as plaintext. Keep the repository private. Replacing the initial IG_ACCESS_TOKEN secret resets the stored token on the next publishing run. Do not rotate the encryption key without also replacing the token secret or removing the encrypted token entry from state.json. The bot attempts refresh every 20 days; revoked/expired credentials require reauthorization.

Under Variables add `ENABLE_PUBLISH` with value `false` initially. Optional variables: `BRAND_NAME`, `GEMINI_MODEL`, `TTS_MODEL`, `TTS_VOICE`, `IG_API_VERSION` (default v27.0; change to a version supported by your app). In Settings -> Actions -> General ensure this workflow is allowed to write repository contents; branch protection must permit the bot to update `state.json`. No personal access token needed.

Set GitHub Actions budgets to block paid usage where available, and do not enable metered overages. The job has a 20-minute hard timeout (up to 620 minutes for 31 scheduled runs, excluding manual runs). Verify your included usage in your account's billing panel. Schedules can be delayed by GitHub.

## 3. Test and enable

1. Open Actions -> Daily AI Reel -> Run workflow, leave Publish unchecked. This generates a current-news preview, with no Instagram or Cloudinary calls. Download the run artifact and inspect `reel.mp4`, `script.json`, `caption.txt`. If a feed or free model fails, inspect the logs and adjust. Preview requires Gemini only.
2. Set `ENABLE_PUBLISH=true` only once happy with the preview and Instagram permissions. Manually run with Publish checked to test an actual public Reel. This is a real post, not a sandbox. Verify in your account.
3. The schedule runs daily at 19:07 India time (13:37 UTC) once the workflow is on your default branch, the repository is private, and `ENABLE_PUBLISH=true`. It posts at most once per India calendar day. Change the cron to change posting time. To pause publishing, set `ENABLE_PUBLISH=false` (scheduled jobs are skipped; manual previews still work), or disable the workflow to stop all usage.

## 4. Design and safety details

- 1080x1920, H.264 / AAC MP4, 30 fps, five original animated cards with on-screen narration and a conversational voice. One TTS request per video; timing is approximated by word count rather than exact word-level subtitles. No stock footage, licensed music, generative video service, face or voice cloning.
- The feed entries are treated as untrusted data. Only the preceding 72 hours of dated news are eligible. Script and independent model check use available RSS summaries, not full articles. Source attribution is attached to the caption. AI-assisted checking is not a guarantee of accuracy; test and spot-check periodically. If no suitable story or model response is found, no post is created. No hard daily posting guarantee.
- Exact duplicate topic, term, source URL and same-day post are prevented using history. Similar stories under different titles may still recur.
- Before the irreversible publish call, the bot persists the container ID. If the call is ambiguous, the next run checks whether Meta marks it published. Otherwise the bot stops to avoid duplicates. Check your Instagram account before clearing `pending` manually from `state.json`. If the post actually appeared, add its record to `published` before clearing `pending`. Do not reset history blindly.
- The temporary Cloudinary asset is deleted after confirmed publishing. On upload/container/polling failures it might remain; remove failed assets manually after confirming they are not needed.
- Caption says AI-assisted. Follow Meta's current AI disclosure rules and apply any required in-product labeling; this project does not assume an unsupported API disclosure parameter. Avoid posting sensitive, speculative, or copyrighted material.
- Credentials and APIs have not been tested against your accounts. Free access is subject to region, quotas and approval. The demo uses exactly the same Gemini voice engine as production. No robotic offline fallback is permitted.

## Natural voice preview and configuration

Default voice: `Sulafat` (warm). Other options: `Achird` (friendly), `Aoede` (breezy), `Puck` (upbeat), `Charon` (informative). Audition voices at https://aistudio.google.com/generate-speech. Set repository variable `TTS_VOICE` to the preferred name. The workflow uses the Gemini 3.8 Interactions API with explicit speech style metadata and gentle FFmpeg loudness normalization. No eSpeak fallback. Keep billing disabled to remain on the free tier.

For an evergreen voice test: Actions -> Daily AI Reel -> Run workflow -> check `voice_demo`, leave `publish` unchecked. This requires only `GEMINI_API_KEY`, produces a full sample Reel and never publishes, even if publish is checked. Download the artifact and listen. The naturalness of synthetic narration is subjective and the audio duration check cannot detect every omitted or repeated word; listen to the preview before enabling live posts.

Local Linux test: set GEMINI_API_KEY in your secure environment, install requirements, ffmpeg, ffprobe and DejaVu Sans, then run `python main.py --demo`. On macOS use GitHub Actions instead. No API key should be committed or shared in chat. This updated voice integration is based on official API documentation; a real API call and subjective listening test still need your key.
