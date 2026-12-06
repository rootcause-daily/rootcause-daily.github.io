#!/usr/bin/env bash
# Upload ./site to the S3 bucket created by template.yaml and invalidate CloudFront.
#   STACK=ticketdle AWS_REGION=us-east-1 deploy/aws/deploy.sh
set -euo pipefail
STACK="${STACK:-ticketdle}"
REGION="${AWS_REGION:-us-east-1}"
cd "$(dirname "$0")/../.."

python3 tools/validate.py

out() {
  aws cloudformation describe-stacks --stack-name "$STACK" --region "$REGION" \
    --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text
}
BUCKET="$(out BucketName)"
DIST="$(out DistributionId)"
echo "Deploying to s3://$BUCKET (CloudFront $DIST)"

# Static assets: short cache. index.html + content packs: always revalidate so new tickets show up immediately.
aws s3 sync site/ "s3://$BUCKET/" --delete --region "$REGION" \
  --exclude "staticwebapp.config.json" --exclude "index.html" --exclude "packs/*" \
  --cache-control "public, max-age=300"
aws s3 sync site/ "s3://$BUCKET/" --delete --region "$REGION" \
  --exclude "*" --include "index.html" --include "packs/*" \
  --cache-control "no-cache"

aws cloudfront create-invalidation --distribution-id "$DIST" --paths "/*" --query "Invalidation.Id" --output text
echo "Done: $(out SiteUrl)"
