# Instagram DM Automation Tool

Automate Instagram comment replies and DMs based on keywords — ManyChat-style, using only the official Instagram Graph API.

---

## How It Works

1. A user comments a tracked keyword on your post
2. The tool automatically replies to the comment publicly
3. The tool sends the commenter a private DM

---

## Quick Start

```bash
git clone <this-repo>
cd instagram-dm-tool
cp .env.example .env        # fill in your credentials
pip install -r requirements.txt
uvicorn main:app --reload
```

Open `http://localhost:8000` for the dashboard.

---

## Step-by-Step Instagram API Setup

### 1. Convert Your Instagram Account

Go to your Instagram profile → Settings → Account → **Switch to Professional Account** → choose **Creator** or **Business**.

### 2. Create a Facebook Developer App

1. Go to [developers.facebook.com](https://developers.facebook.com) and click **My Apps → Create App**
2. Choose **Business** as the app type
3. Fill in your app name and contact email
4. Under **Add Products**, find **Instagram Graph API** and click **Set Up**

### 3. Add Required Permissions

In your app dashboard → **App Review → Permissions and Features**, request:

- `instagram_manage_comments` — to read comment webhooks and post replies
- `instagram_manage_messages` — to send DMs (**see limitation note below**)
- `pages_manage_metadata` — to subscribe to webhooks
- `pages_read_engagement` — to read page data

For testing, use the **Graph API Explorer** at [developers.facebook.com/tools/explorer](https://developers.facebook.com/tools/explorer).

### 4. Generate a Long-Lived User Access Token

**Short-lived token (expires in 1 hour):**
1. In Graph API Explorer, select your app
2. Click **Generate Access Token** and log in with your Facebook account
3. Grant the required permissions

**Exchange for a long-lived token (expires in 60 days):**
```
GET https://graph.facebook.com/v19.0/oauth/access_token
  ?grant_type=fb_exchange_token
  &client_id={app-id}
  &client_secret={app-secret}
  &fb_exchange_token={short-lived-token}
```

**Refresh before expiry (run this every ~50 days):**
```
GET https://graph.facebook.com/v19.0/oauth/access_token
  ?grant_type=fb_exchange_token
  &client_id={app-id}
  &client_secret={app-secret}
  &fb_exchange_token={current-long-lived-token}
```

The response will contain a fresh 60-day token.

### 5. Get Your Page ID and Instagram Business Account ID

```
GET https://graph.facebook.com/v19.0/me/accounts?access_token={token}
```

This returns your Facebook Pages. Note the `id` (Page ID).

Then:
```
GET https://graph.facebook.com/v19.0/{page-id}?fields=instagram_business_account&access_token={token}
```

The `instagram_business_account.id` is your Instagram Business Account ID.

### 6. Configure the Webhook

1. In your Facebook App dashboard → **Products → Webhooks**
2. Click **Subscribe to this object** → choose **Instagram**
3. **Callback URL:** `https://your-deployment-url.com/webhook/instagram`
4. **Verify Token:** the same value as `WEBHOOK_VERIFY_TOKEN` in your `.env`
5. Subscribe to the **`comments`** field

The app handles the GET challenge automatically.

### 7. Get a Post ID

Using Graph API Explorer:
```
GET https://graph.facebook.com/v19.0/{instagram-account-id}/media?access_token={token}
```

This lists your posts. Copy the `id` of the post you want to track, and paste it into the dashboard when creating a campaign.

---

## Environment Variables

| Variable | Description |
|---|---|
| `INSTAGRAM_ACCESS_TOKEN` | Long-lived User Access Token |
| `INSTAGRAM_BUSINESS_ACCOUNT_ID` | Your IG Business Account ID |
| `FACEBOOK_APP_SECRET` | App Secret (used to verify webhook signatures) |
| `WEBHOOK_VERIFY_TOKEN` | Any random string you set when configuring the webhook |
| `DATABASE_URL` | SQLite by default; swap with a Postgres URL for production |

---

## ⚠️ DM Limitation (Important)

The Instagram Graph API only allows sending DMs to a user **if**:

1. The user has previously sent a message to your business inbox, **OR**
2. You have the `instagram_manage_messages` permission **approved** through Meta's App Review process (required for production use)

For testing, you can DM users who have messaged you first. To unlock DM access for all users, submit your app for **Advanced Access** review via [developers.facebook.com/docs/instagram-api/guides/messaging](https://developers.facebook.com/docs/instagram-api/guides/messaging).

---

## Deployment

### Railway

```bash
railway up
```

Set env vars in the Railway dashboard. The `railway.toml` is already configured.

### Render

Import the repo on [render.com](https://render.com). The `render.yaml` auto-configures the service. Add your env vars in the Render dashboard.

### Docker

```bash
docker build -t instagram-dm-bot .
docker run -p 8000:8000 --env-file .env instagram-dm-bot
```

---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/` or `/dashboard` | Web dashboard |
| `GET` | `/health` | Health check |
| `GET` | `/webhook/instagram` | Webhook verification |
| `POST` | `/webhook/instagram` | Receive comment events |
| `GET/POST` | `/api/config` | Get/save Instagram credentials |
| `GET/POST` | `/api/campaigns` | List/create campaigns |
| `PUT` | `/api/campaigns/{id}` | Update a campaign |
| `PATCH` | `/api/campaigns/{id}/toggle` | Toggle active/inactive |
| `DELETE` | `/api/campaigns/{id}` | Delete a campaign |
| `GET` | `/api/post-preview` | Fetch post thumbnail + caption |
