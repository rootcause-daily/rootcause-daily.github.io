# Publishing Ticketdle

The site is the static folder `site/`. There is no server code, database or build step, so any
static host works. Below are the two supported paths. **Neither needs a cloud CLI on your machine**:
GitHub Actions does the deploying.

Before either: put the project on GitHub (private is fine).

```bash
cd ~/ticketdle
gh auth login
gh repo create ticketdle --private --source . --push
```

Pushing runs `.github/workflows/deploy.yml`: validate → browser test → deploy. It only deploys once you
set the repo variable `DEPLOY_TARGET`, so nothing goes live by accident.

---

## Path A: Azure Static Web Apps (recommended: free, about 10 minutes)

1. **Azure portal** → *Create a resource* → **Static Web App**.
   - Plan: **Free**. Region: any.
   - Deployment source: **Other** (we use our own workflow, which runs the tests before deploying).
2. Open the new app → **Overview → Manage deployment token** → copy it.
3. Tell GitHub:
   ```bash
   gh secret set AZURE_STATIC_WEB_APPS_API_TOKEN     # paste the token
   gh variable set DEPLOY_TARGET --body azure
   gh workflow run deploy.yml                         # or just push to main
   ```
4. Watch it: `gh run watch`. The site is at the app's *URL* on its Overview page
   (`https://<random-name>.azurestaticapps.net`).

**Custom domain (optional):** app → *Custom domains* → *Add* → create the CNAME it shows at your DNS
provider. Azure issues and renews the TLS certificate for you.

**Deploy from your laptop instead (no GitHub):**
`SWA_CLI_DEPLOYMENT_TOKEN=<token> npm run deploy:azure`

**Preview exactly what Azure will serve (headers included):** `npm run preview:azure` → http://localhost:4280

---

## Path B: AWS (S3 + CloudFront, a few cents a month at small scale)

1. **AWS console** → CloudFormation → *Create stack* → *Upload a template file* →
   `deploy/aws/template.yaml`. Region **us-east-1** (simplest; needed anyway for custom-domain certificates).
   - `GitHubRepo`: `youruser/ticketdle` (creates a deploy role GitHub can assume, with no stored keys).
   - `CreateGitHubOIDCProvider`: `true`, unless your account already has GitHub's OIDC provider
     (IAM → Identity providers → `token.actions.githubusercontent.com`).
   - Leave `DomainName` / `CertificateArn` blank for now.
   - Tick *I acknowledge that AWS CloudFormation might create IAM resources*.
2. When the stack finishes, open **Outputs** and copy `DeployRoleArn` and `SiteUrl`.
3. Tell GitHub:
   ```bash
   gh variable set DEPLOY_TARGET --body aws
   gh variable set AWS_ROLE_ARN  --body arn:aws:iam::123456789012:role/...
   gh variable set AWS_REGION    --body us-east-1
   gh workflow run deploy.yml
   ```
4. The site is at `SiteUrl` (`https://dxxxx.cloudfront.net`).

**Custom domain (optional):** request a certificate in **ACM (us-east-1)** for your domain, validate
it via DNS, then *Update stack* with `DomainName` and `CertificateArn`, and point a CNAME (or a Route 53
alias) at the `CloudFrontDomain` output.

---

## After the first deploy

- Put the public URL in `site/index.html` → `<meta name="ticketdle:share-url" content="https://…/">`
  so shared results link back to the game.
- Content updates: edit `site/packs/*.json` → `npm test` → push. New tickets show up straight away
  (packs and `index.html` are served `no-cache`; CSS/JS cache for 5 minutes).
- Rollback: `git revert` the bad commit and push. On AWS, S3 versioning also keeps 30 days of old files.

## What has been verified locally

| Check | How | Status |
|---|---|---|
| Every ticket renders and a full game works in each pack, under the production CSP | `npm test` (headless Firefox) | PASS |
| Azure applies our headers, caching and MIME types, and doesn't serve the config file | `npm run preview:azure` + `curl -I` | PASS |
| CloudFormation template parses; CSP matches Azure's | `tools/validate.py` | PASS |
| CloudFormation template passes `cfn-lint` | needs `sudo apt install python3-venv`, then `pipx`/venv `cfn-lint` | NOT RUN |
| Real deploy to Azure / AWS | needs your cloud account | NOT RUN |
