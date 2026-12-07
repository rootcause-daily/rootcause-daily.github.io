# Publishing Root Cause (infrastructure as code)

Everything that exists in Azure and GitHub is defined in Terraform. After a one-time bootstrap,
deploying is `git push`.

```
infra/bootstrap   run once, by you        state storage · GitHub OIDC identity · budget alert · repo variables
infra/app         run by GitHub Actions   the Static Web App (Free plan) · optional custom domain
pipeline.yml      every push / PR         test → terraform fmt/validate/test → plan (PR) or apply + publish (main)
```


## Easiest: GitHub Pages (free, no cloud account)

You edit and commit locally, `git push`, and GitHub runs the tests and publishes `site/`.
Free for public repos; there is nothing that can bill you.

```bash
cd ~/ticketdle
gh auth login                      # once, as krichards64 (owner of the rootcause-daily org)
gh auth setup-git                  # once: lets plain `git push` use your gh login
gh repo create rootcause-daily/rootcause-daily.github.io --public --source . --remote origin --push
gh api -X POST "repos/rootcause-daily/rootcause-daily.github.io/pages" -f build_type=workflow
gh workflow run pipeline.yml --ref main && gh run watch
```

Because the repo is named `rootcause-daily.github.io`, the site is served at the root:
**https://rootcause-daily.github.io/**, which now redirects to the custom domain **https://rootcause.day/**. After that, every push to `main` that passes the tests is live a few minutes later.
Custom domain: see "Custom domain" below.

Pages can't send custom HTTP headers, so the Content-Security-Policy is also in `site/index.html`
as a `<meta>` tag (validate.py keeps the two in sync). The anti-framing header is the only thing
lost compared with Azure; that's fine for this site.

The Azure + Terraform setup below is an optional alternative; it does nothing unless you run it.

## Cost safety: why this can't run up a bill

| Layer | What it does | Hard stop or alert? |
|---|---|---|
| **Free plan** | Microsoft's pricing FAQ: *"In the free plan if your site exceeds the 100 GB quota, we will not be able to serve your site. Standard apps that exceed the 100 GB standard quota will be billed at overage rates."* Overage bandwidth on Free is listed as *Unavailable*. | **Hard stop.** The worst case is downtime until next month, not a bill. |
| **Paid plan safety catch** | `infra/app` refuses `plan = "Standard"` unless `allow_paid_plan = true` is also set, so going paid takes a deliberate code change you'll see in review. Covered by `terraform test`. | Hard stop (in code) |
| **Least-privilege pipeline** | The GitHub identity can only change `rg-ticketdle` and the state container. It can't create resources anywhere else in the subscription. Only `main` can deploy; PRs can only plan. | Hard stop (permissions) |
| **No PR preview sites** | Disabled, so preview copies can't use up the shared quota. | Hard stop |
| **Subscription budget** | Emails you on the first cent of real spend, at 100% of the budget ($5 default), and when spend is *forecast* to pass 100%. | **Alert only.** Azure budgets can't stop pay-as-you-go spending. |

Expected monthly cost: **about $0**. The only billable thing is the Terraform state storage account
(a few KB, a fraction of a cent).

Notes:
- The 100 GB is **per subscription**. Use a dedicated subscription for this project (free to create)
  so nothing else shares the quota or the budget.
- Scale for reference: a first visit downloads about 30 KB compressed (measured), so 100 GB is roughly
  three million first visits a month. Repeat visits mostly come from the browser cache.
- If you outgrow Free, the Standard plan is a monthly fee per app (check current pricing) plus uncapped overage ($0.20/GB).
  That's the point to put a flat-rate CDN in front or reconsider. It is not automatic.
- Microsoft lists 2 custom domains, 250 MB per app and 10 Free apps per subscription for the Free plan.
  The site uses well under 1 MB.

## What you need installed

- `git`, `gh` (logged in: `gh auth login`)
- **Terraform** ≥ 1.9 (the pipeline uses 1.17.3):
  ```bash
  wget -O- https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg
  echo "deb [signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/hashicorp.list
  sudo apt update && sudo apt install terraform
  ```
- **Azure CLI**, only to log in for the one-time bootstrap: `curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash`
- An Azure subscription where you are **Owner**. You need Owner to create role assignments and the budget.

## One-time setup

```bash
cd ~/ticketdle

# 1. GitHub repo (private is fine; the pipeline then runs tests on every push)
gh repo create ticketdle --private --source . --push

# 2. Log in to Azure and pick the subscription
az login
az account set --subscription "<subscription name or id>"

# 3. Bootstrap (creates state storage, deploy identity, budget, GitHub variables)
cd infra/bootstrap
cp terraform.tfvars.example terraform.tfvars      # fill in subscription_id, github_owner, alert_emails
export GITHUB_TOKEN="$(gh auth token)"
terraform init
terraform plan        # read it: 18 resources, all free except a tiny storage account
terraform apply

# 4. First deploy: re-run the pipeline on main (or push any commit)
gh workflow run pipeline.yml --ref main && gh run watch
```

The pipeline's **deploy** job runs `terraform apply` for `infra/app`, publishes `site/`, then checks that
the live site serves the security headers. The URL is in the run summary and in
`terraform -chdir=infra/app output url`.

Back up `infra/bootstrap/terraform.tfstate` (git-ignored), e.g. in a password manager. It holds no
secrets but makes later bootstrap changes easy. Optional: move it into the state storage account by adding
a `backend "azurerm"` block with key `bootstrap.tfstate` and running `terraform init -migrate-state`.

## Day to day

| Task | How |
|---|---|
| Add or change tickets | Edit `site/packs/*.json` → `npm test` → push to `main` |
| Change infrastructure | Edit `infra/app` → open a PR (the pipeline posts a plan) → merge |
| Custom domain | Create the CNAME to `default_host_name`, then `gh variable set CUSTOM_DOMAIN --body ticketdle.example.com` and re-run the pipeline |
| Share links | After the first deploy, put the URL in `site/index.html` → `meta name="ticketdle:share-url"` |
| Check infra locally without Azure | `npm run infra:check` (fmt + validate + mocked guard-rail tests) |
| Preview what Azure will serve | `npm run preview:azure` → http://localhost:4280 |
| Roll back | `git revert <commit>` and push |
| Tear everything down | `terraform -chdir=infra/app destroy` (with backend config), then `terraform -chdir=infra/bootstrap destroy` |

## What has been verified (without an Azure account)

| Check | Status |
|---|---|
| All 85 tickets render; a full game plays in every pack under the production CSP | PASS (`npm test`) |
| Azure's local emulator serves our headers, caching rules and MIME types, and hides the config file | PASS (`npm run preview:azure`) |
| Both Terraform configs pass `fmt`, `init` with locked providers and `validate` (azurerm 4.81, azuread 3.10, github 6.13) | PASS |
| Guard rails: Free by default, Standard refused without opt-in, region check, only `main`/PR can sign in, scoped roles, keyless state, budget alerts | PASS (8 `terraform test` runs, mocked providers) |
| A real `terraform apply` and first deploy | NOT RUN: needs your subscription (step 3 above) |

## Custom domain (optional, only the domain costs money)

Currently set up: **rootcause.day** (HTTPS certificate issued by GitHub). Steps, for reference or a new domain:

1. Buy a domain (Cloudflare Registrar, Porkbun or Namecheap; check the renewal price).
2. DNS at the registrar: `A @` → 185.199.108.153, 185.199.109.153, 185.199.110.153, 185.199.111.153;
   `AAAA @` → 2606:50c0:8000::153, 2606:50c0:8001::153, 2606:50c0:8002::153, 2606:50c0:8003::153;
   `CNAME www` → rootcause-daily.github.io
3. `gh api -X PUT "repos/rootcause-daily/rootcause-daily.github.io/pages" -f cname=yourdomain.com`, then tick **Enforce HTTPS** once the certificate is issued.
4. Verify the domain for the org (org Settings → Pages → Add a domain) to prevent takeovers.
5. Update `<meta name="app:share-url">` in `site/index.html` to the new address.
