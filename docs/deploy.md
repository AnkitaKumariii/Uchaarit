# Put Uchaarit online

Visitors can talk for 5 minutes per chat and 90 minutes a day in total, and 4 people can talk at the same time. The
next visitor is asked to try again in a few minutes, because Sarvam's basic plan allows 60 requests a minute.

## With Google Cloud Run

This is where our live site runs. `deploy.sh` puts the app in Mumbai. It needs a Google Cloud project with billing
turned on.

1. Open [Cloud Shell](https://shell.cloud.google.com), a Terminal in your browser that is already signed in to Google.
2. Run:

   ```
   git clone https://github.com/AnkitaKumariii/Uchaarit.git
   cd Uchaarit
   bash deploy.sh your-project-id
   ```

3. Paste your Sarvam key when it asks, then the two values for registration, a Gemini key and the two values from
   Azure. Press Enter to leave one out.
   They are kept in Google's Secret Manager, not in the code.
4. It prints the public address at the end. For registration, add that address to **Authorized JavaScript origins** in
   your [Google client](https://console.cloud.google.com/auth/clients).

To put a newer version online, run `git pull` and `bash deploy.sh your-project-id` again. It keeps the values. To paste
one again, first delete the old one, for example with
`gcloud secrets delete uchaarit-database-url --project your-project-id`.

To change the limits, run it like this:
`CHAT_MINUTES=8 DAILY_MINUTES=200 MAX_CHATS=12 bash deploy.sh your-project-id`. `REGISTRATION=off` works
the same way. To take the website down, run
`gcloud run services delete uchaarit --region asia-south1 --project your-project-id`.

## With Render

Another way: free, with no bank card. `render.yaml` holds the settings.

1. Open [this link](https://render.com/deploy?repo=https://github.com/AnkitaKumariii/Uchaarit) and sign in to Render.
2. Paste your Sarvam key next to `SARVAM_API_KEY`, then approve. The first build takes a few minutes.

To put a newer version online, open the service in Render and choose **Manual Deploy**, then **Deploy latest commit**. To
change the limits, edit them under **Environment**.

The app sleeps after 15 minutes without visitors, and the next one waits about a minute. The daily total also starts again
from zero when it sleeps or restarts.

## Turn on registration

Without these steps, everything stays open to everyone.

1. In [Supabase](https://supabase.com/dashboard), make a free project in Singapore, near India. Use a database
   password with only letters and numbers. Choose **Connect**, then **Session pooler**, copy the address and put your
   password in place of `[YOUR-PASSWORD]`, without the brackets.
2. In [Google Cloud](https://console.cloud.google.com/auth/clients), set up the sign-in screen for **External** users and
   publish it. Then create a client of the type **Web application**, with your website's address, such as
   `https://uchaarit-817395650384.asia-south1.run.app`, under **Authorized JavaScript origins**. Copy its client ID.
3. On Google Cloud Run, run `bash deploy.sh your-project-id` and paste both when it asks. On Render, add them as
   `DATABASE_URL` (the address from step 1) and `GOOGLE_CLIENT_ID` under **Environment**.

The app makes its own tables. To turn registration off again, set `REGISTRATION` to `off`. If the database is down, people
can still talk without an account. Supabase pauses a free project after a week with little use, and you can restore it on
its page.

## Let Gemini write the interview questions

It then also writes the topics for subjects that people type in the 45-second challenge. This is optional. Without a key,
Sarvam writes both.

1. Open [Google AI Studio](https://aistudio.google.com/api-keys), choose **Create API key** and copy it.
2. On Google Cloud Run, run `bash deploy.sh your-project-id` and paste the key when it asks. On Render, add it as
   `GEMINI_API_KEY` under **Environment**. On your computer, put it in `.env`.

To stop using it on Google Cloud Run, run `GEMINI=off bash deploy.sh your-project-id`. On Google's free plan, what we send
may be used to improve Google's products, so we send only the job and a few subjects,
or the subject that someone typed.

## Turn on pronunciation practice

This is optional. Without a key, the page does not offer it.

1. In the [Azure portal](https://portal.azure.com/#create/Microsoft.CognitiveServicesSpeechServices), create a **Speech**
   resource. Choose the pricing tier **Free F0** and the region **Central India**, or the nearest one that your
   subscription allows.
2. Open the resource, then **Keys and Endpoint**. Copy **KEY 1** and the **Location/Region**, such as `centralindia`.
3. On Google Cloud Run, run `bash deploy.sh your-project-id` and paste both when it asks. On Render, add them as
   `AZURE_SPEECH_KEY` and `AZURE_SPEECH_REGION` under **Environment**. On your computer, put them in `.env`, then try them
   with `bash start.sh check pronunciation`.

The free plan has 5 hours of sound a month and checks one recording at a time. The app sends at most 30 minutes a day. You
can change both in `server/config.py`. To turn it off on Google Cloud Run, run `AZURE=off bash deploy.sh your-project-id`.

## Move to a new address

When the new website works, set `MOVED_TO` to its address on the old one. The old one then only sends visitors to the new
one, so links people already have keep working and it uses no Sarvam credits.
