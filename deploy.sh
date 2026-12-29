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
bucket="$project-uchaarit-usage"
chat_minutes="${CHAT_MINUTES:-5}"
daily_minutes="${DAILY_MINUTES:-90}"
max_chats="${MAX_CHATS:-4}"  # About what Sarvam's basic plan can take: 60 requests a minute.
export CLOUDSDK_CORE_PROJECT="$project"

echo "Turning on the Google Cloud services it needs..."
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com \
  secretmanager.googleapis.com storage.googleapis.com

saved() { gcloud secrets versions describe latest --secret "$1" >/dev/null 2>&1; }

ask() {  # Asks for a value and keeps it in Secret Manager: its name there, what to call it, what it looks like.
  local value
  while true; do
    read -rsp "Paste $2 and press Enter (it stays hidden): " value
    echo
    [ -n "$value" ] || return 1
    [[ "$value" =~ $3 ]] && break
    echo "That does not look like $2. Try again."
  done
  gcloud secrets describe "$1" >/dev/null 2>&1 || gcloud secrets create "$1" --replication-policy automatic
  printf %s "$value" | gcloud secrets versions add "$1" --data-file=-
}

saved sarvam-api-key || ask sarvam-api-key "your Sarvam key" '^[^[:space:]]+$' ||
  { echo "No key was pasted. Run this again."; exit 1; }
secrets=(sarvam-api-key)
env_secrets="SARVAM_API_KEY=sarvam-api-key:latest"

if ! { saved uchaarit-database-url && saved uchaarit-google-client-id; }; then
  echo "Next are two values for registration. To leave registration off, just press Enter."
fi
if { saved uchaarit-database-url ||
     ask uchaarit-database-url "your database address (DATABASE_URL)" '^postgres(ql)?://[^]/@:[[:space:]]+:[^]/@:[[:space:]]+@[^]/@[[:space:]]+/[^[:space:]]+$'; } &&
   { saved uchaarit-google-client-id ||
     ask uchaarit-google-client-id "your Google client ID" '^[^[:space:]]+\.apps\.googleusercontent\.com$'; }; then
  secrets+=(uchaarit-database-url uchaarit-google-client-id)
  env_secrets+=",DATABASE_URL=uchaarit-database-url:latest,GOOGLE_CLIENT_ID=uchaarit-google-client-id:latest"
else
  echo "Registration stays off."
fi

# Optional: Gemini writes the interview questions. GEMINI=off leaves it out, and then Sarvam writes them.
if [ "${GEMINI:-on}" != off ]; then
  saved uchaarit-gemini-api-key || echo "Next is a Gemini key, for interview questions. To let Sarvam write them, just press Enter."
  if saved uchaarit-gemini-api-key || ask uchaarit-gemini-api-key "your Gemini key" '^[A-Za-z0-9._-]{20,}$'; then
    secrets+=(uchaarit-gemini-api-key)
    env_secrets+=",GEMINI_API_KEY=uchaarit-gemini-api-key:latest"
  else
    echo "Sarvam will write the interview questions."
  fi
fi

# Optional: Azure checks pronunciation. AZURE=off leaves the practice out.
if [ "${AZURE:-on}" != off ]; then
  if ! { saved uchaarit-azure-speech-key && saved uchaarit-azure-speech-region; }; then
    echo "Next are two values for pronunciation practice. To leave it out, just press Enter."
  fi
  if { saved uchaarit-azure-speech-key || ask uchaarit-azure-speech-key "your Azure Speech key" '^[A-Za-z0-9]{32,}$'; } &&
     { saved uchaarit-azure-speech-region ||
       ask uchaarit-azure-speech-region "its region, such as centralindia" '^[a-z]+[a-z0-9]*$'; }; then
    secrets+=(uchaarit-azure-speech-key uchaarit-azure-speech-region)
    env_secrets+=",AZURE_SPEECH_KEY=uchaarit-azure-speech-key:latest,AZURE_SPEECH_REGION=uchaarit-azure-speech-region:latest"
  else
    echo "Pronunciation practice stays off."
  fi
fi

# Optional: a Sarvam Voice Agent guides visitors. GUIDE=off leaves it out. The steps to make it are in docs/deploy.md.
if [ "${GUIDE:-on}" != off ]; then
  if ! { saved uchaarit-agent-key && saved uchaarit-agent-org && saved uchaarit-agent-workspace && saved uchaarit-agent-app; }; then
    echo "Next are four values for the voice guide. To leave it out, just press Enter."
  fi
  if { saved uchaarit-agent-org || ask uchaarit-agent-org "your Voice Agents organisation ID" '^[A-Za-z0-9._-]+$'; } &&
     { saved uchaarit-agent-workspace || ask uchaarit-agent-workspace "its workspace ID" '^[A-Za-z0-9._-]+$'; } &&
     { saved uchaarit-agent-app || ask uchaarit-agent-app "the agent's ID" '^[A-Za-z0-9._-]+$'; } &&
     { saved uchaarit-agent-key || ask uchaarit-agent-key "your Voice Agents API key" '^[^[:space:]]+$'; }; then
    secrets+=(uchaarit-agent-org uchaarit-agent-workspace uchaarit-agent-app uchaarit-agent-key)
    env_secrets+=",VOICE_AGENT_ORG_ID=uchaarit-agent-org:latest,VOICE_AGENT_WORKSPACE_ID=uchaarit-agent-workspace:latest"
    env_secrets+=",VOICE_AGENT_APP_ID=uchaarit-agent-app:latest,VOICE_AGENT_API_KEY=uchaarit-agent-key:latest"
  else
    echo "The voice guide stays off."
  fi
fi

# This keeps today's talking time, so that a restart does not reset the daily limit.
gcloud storage buckets describe "gs://$bucket" >/dev/null 2>&1 ||
  gcloud storage buckets create "gs://$bucket" --location "$region" --uniform-bucket-level-access --public-access-prevention

# The app runs as its own account, which can only read those values and write to that bucket.
app="$name-app@$project.iam.gserviceaccount.com"
number="$(gcloud projects describe "$project" --format 'value(projectNumber)')"
builder="$number-compute@developer.gserviceaccount.com"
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
for secret in "${secrets[@]}"; do
  retry gcloud secrets add-iam-policy-binding "$secret" --member "serviceAccount:$app" --role roles/secretmanager.secretAccessor
done
retry gcloud storage buckets add-iam-policy-binding "gs://$bucket" --member "serviceAccount:$app" --role roles/storage.objectUser
retry gcloud projects add-iam-policy-binding "$project" --member "serviceAccount:$builder" --role roles/run.builder --condition None

echo "Building the app and putting it online. This takes a few minutes..."
# One instance only: the limits are counted inside it.
gcloud run deploy "$name" --source . --region "$region" --quiet \
  --service-account "$app" \
  --no-invoker-iam-check \
  --execution-environment gen2 \
  --cpu 1 --memory 512Mi --min-instances 0 --max-instances 1 --concurrency 200 --timeout 3600 \
  --set-secrets "$env_secrets" \
  --set-env-vars "CHAT_MINUTES=$chat_minutes,DAILY_MINUTES=$daily_minutes,MAX_CHATS=$max_chats,REGISTRATION=${REGISTRATION:-on},USAGE_FILE=/usage/today.json" \
  --clear-volumes --clear-volume-mounts \
  --add-volume "name=usage,type=cloud-storage,bucket=$bucket" \
  --add-volume-mount "volume=usage,mount-path=/usage" ||
  { echo "That did not work. New permissions can take a few minutes, so wait a little and run this again."; exit 1; }

echo
# Google gives the website a second address too. Always use this one, because sign-in works per address.
echo "It is online: https://$name-$number.$region.run.app"
