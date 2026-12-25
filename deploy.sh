#!/bin/bash
# Puts the app online with Google Cloud Run, in Mumbai. Safe to run again.
#   bash deploy.sh your-project-id
# Run it in https://shell.cloud.google.com, or anywhere gcloud is signed in.
set -euo pipefail
cd "$(dirname "$0")"

project="${1:-}"
[ -n "$project" ] || { echo "Add your Google Cloud project ID: bash deploy.sh your-project-id"; exit 1; }

region=asia-south1  # Mumbai
name=uchaarit
secret=sarvam-api-key
bucket="$project-uchaarit-usage"
chat_minutes="${CHAT_MINUTES:-5}"
daily_minutes="${DAILY_MINUTES:-120}"
max_chats="${MAX_CHATS:-4}"  # About what Sarvam's basic plan can take: 60 requests a minute.
export CLOUDSDK_CORE_PROJECT="$project"

echo "Turning on the Google Cloud services it needs..."
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com \
  secretmanager.googleapis.com storage.googleapis.com

if ! gcloud secrets versions describe latest --secret "$secret" >/dev/null 2>&1; then
  read -rsp "Paste your Sarvam key and press Enter (it stays hidden): " key
  echo
  [ -n "$key" ] || { echo "No key was pasted. Run this again."; exit 1; }
  gcloud secrets describe "$secret" >/dev/null 2>&1 || gcloud secrets create "$secret" --replication-policy automatic
  printf %s "$key" | gcloud secrets versions add "$secret" --data-file=-
  unset key
fi

# This keeps today's talking time, so that a restart does not reset the daily limit.
gcloud storage buckets describe "gs://$bucket" >/dev/null 2>&1 ||
  gcloud storage buckets create "gs://$bucket" --location "$region" --uniform-bucket-level-access --public-access-prevention

# The app runs as its own account, which can only read the key and write to that bucket.
app="$name-app@$project.iam.gserviceaccount.com"
builder="$(gcloud projects describe "$project" --format 'value(projectNumber)')-compute@developer.gserviceaccount.com"
gcloud iam service-accounts describe "$app" >/dev/null 2>&1 ||
  gcloud iam service-accounts create "$name-app" --display-name "Uchaarit website"

retry() {  # A new account or permission can take a minute or two to work.
  for _ in 1 2 3 4 5; do
    "$@" >/dev/null && return
    echo "Not ready yet. Trying again in 20 seconds..."
    sleep 20
  done
  "$@" >/dev/null
}
retry gcloud secrets add-iam-policy-binding "$secret" --member "serviceAccount:$app" --role roles/secretmanager.secretAccessor
retry gcloud storage buckets add-iam-policy-binding "gs://$bucket" --member "serviceAccount:$app" --role roles/storage.objectUser
retry gcloud projects add-iam-policy-binding "$project" --member "serviceAccount:$builder" --role roles/run.builder --condition None

echo "Building the app and putting it online. This takes a few minutes..."
# One instance only: the limits are counted inside it.
gcloud run deploy "$name" --source . --region "$region" --quiet \
  --service-account "$app" \
  --no-invoker-iam-check \
  --execution-environment gen2 \
  --cpu 1 --memory 512Mi --min-instances 0 --max-instances 1 --concurrency 200 --timeout 3600 \
  --set-secrets "SARVAM_API_KEY=$secret:latest" \
  --set-env-vars "CHAT_MINUTES=$chat_minutes,DAILY_MINUTES=$daily_minutes,MAX_CHATS=$max_chats,USAGE_FILE=/usage/today.json" \
  --clear-volumes --clear-volume-mounts \
  --add-volume "name=usage,type=cloud-storage,bucket=$bucket" \
  --add-volume-mount "volume=usage,mount-path=/usage" ||
  { echo "That did not work. New permissions can take a few minutes, so wait a little and run this again."; exit 1; }

echo
echo "It is online: $(gcloud run services describe "$name" --region "$region" --format 'value(status.url)')"
