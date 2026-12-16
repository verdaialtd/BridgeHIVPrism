# Free online trial with generated data

Purpose: prove the online flow (sign in, upload, analytics) on a free host before the real server exists. Use generated data only. Never load real participant data on a free host.

What the free host does: it builds the repository, starts one worker, creates 1500 generated participants on first start and trains the models. The disk is temporary, so everything resets when the service restarts or sleeps. The first page load after a sleep takes about a minute.

## Steps (you do the account steps yourself)

1. Create a free account at render.com using your email, and connect your GitHub account when asked. Allow access to the repository verdaialtd/BridgeHIVPrism only.
2. In Render choose New, then Blueprint, select the repository and branch main. Render reads render.yaml.
3. When asked for PRISM_ADMIN_PASSWORD, type a private passphrase of at least 12 characters. Keep it in your password manager. Do not share it in chat.
4. Choose the free plan and apply. The first build takes several minutes.
5. Open the address Render shows (https://bridge-hiv-prism-trial.onrender.com or similar). Check the address plus /api/health shows ok.
6. Open the portal, choose online mode, paste the address, and sign in as trial.admin@example.org with your passphrase.
7. Run the checks below.

## Checks

| Check | Expected |
|---|---|
| admin@demo.local with the public demo password | Refused |
| Self sign up | Switched off |
| Participants | 1500 generated |
| Data library upload of a blank template | Accepted |
| Associations, Group comparison, Model comparison | Run and return results |
| Real data | Not loaded |

## When the trial passes

Delete the Render service, then follow DEPLOYMENT.md on the university or paid server for real data. Record the trial date in the change log of DEPLOYMENT.md.

## Alternative host: Hugging Face Spaces (free, no card)

Use this if Render is not available. The Space builds the code straight from GitHub.

1. Create a free account at huggingface.co.
2. New Space: name bridge-hiv-prism-trial, SDK Docker (blank template), hardware CPU basic (free), visibility Private.
3. In the Space, Files, Add file, Upload files: upload deploy/huggingface/Dockerfile and deploy/huggingface/README.md from this repository (the README.md replaces the default one). Commit.
4. In Settings, New secret: PRISM_ADMIN_EMAIL (trial.admin@example.org), PRISM_ADMIN_PASSWORD (your private passphrase, at least 12 characters) and PRISM_SECRET (a long random string). Secrets are not visible to others.
5. The Space builds and starts. Open the App tab or the direct address shown under Embed this Space. Continue from step 5 of the Render steps above (health check, portal online mode, sign in, checks).
6. Generated data only. The disk resets on restart.
