# Movie Magic — AWS Setup & Deployment Guide (follow in order)

Region for everything: **ap-south-1 (Mumbai)** — top-right of AWS console. Keep it same everywhere.
Stack: Flask + boto3 on EC2 (t2.micro, free tier) · DynamoDB · SNS · IAM role (least privilege) · Gunicorn + Nginx. Goal cost: ~$0 if you STOP the EC2 after demo (DynamoDB pay-per-request & SNS email are free at this scale).

---

## Milestone 1 — Local Flask app (Week 1)
Already done in this folder: `app.py` + templates (register, login, search/filter, seat map, booking, my-bookings).
Test locally before touching AWS:
```
pip install -r requirements.txt
python app.py
```
Open http://localhost:5000 — without AWS keys it runs in LOCAL mode with 6 sample movies (console prints "running in LOCAL mode"). Register → login → select seats → book → check My Bookings. That proves the code works.

## Milestone 2 — AWS account + DynamoDB (Week 1)
1. Sign in to AWS console (you already have account — screenshot shows you're logged in).
2. Search **DynamoDB** → Create table (3 times), Billing mode = Pay-per-request:
   - `mm_users` — Partition key: `email` (String)
   - `mm_movies` — Partition key: `movie_id` (String)
   - `mm_bookings` — Partition key: `booking_id` (String)
3. Connect locally: install AWS CLI → `aws configure` (Access Key + Secret from IAM → Users → Security credentials; region `ap-south-1`). Or quicker: run the seed step from EC2 later using the IAM role — no keys needed.
4. Seed + create SNS topic in one go:
   ```
   pip install boto3
   python setup_aws.py
   ```
   It creates tables if missing, seeds the 6 movies, creates SNS topic `movie-magic-bookings`, prints `SNS_TOPIC_ARN=...`.
5. Copy `.env.example` → `.env`, paste the ARN. Restart `python app.py` — console should now say "Connected to DynamoDB". Register a user and confirm rows appear in DynamoDB console → Tables → Explore items. 📸 Screenshot these tables for Deliverable #2.

## Milestone 3 — SNS email notifications (Week 1)
1. Console → **SNS** → Topics → `movie-magic-bookings` → Create subscription → Protocol: **Email** → your team's email → Create.
2. Open that inbox, click **Confirm subscription** (status must become Confirmed). 📸 Screenshot.
3. Make a booking on the app → you should receive "Movie Magic - Booking Confirmed" email with movie/seats/total. 📸 Screenshot the email for Deliverable #3.

## Milestone 4 — IAM role + EC2 (Week 2)
### IAM role (least privilege — this is graded, explain it in viva)
1. Console → **IAM** → Roles → Create role → AWS service **EC2** → Next.
2. Attach policies: custom policy for DynamoDB (only these 3 table ARNs: `GetItem, PutItem, Scan, Query`) + `AmazonSNSPublish` scoped to the topic... simplest accepted approach: attach managed policies `AmazonDynamoDBFullAccess` is NOT least-privilege — instead create inline policy:
   ```json
   {"Version":"2012-10-17","Statement":[
     {"Effect":"Allow","Action":["dynamodb:GetItem","dynamodb:PutItem","dynamodb:Scan","dynamodb:Query"],
      "Resource":["arn:aws:dynamodb:ap-south-1:*:table/mm_users","arn:aws:dynamodb:ap-south-1:*:table/mm_movies","arn:aws:dynamodb:ap-south-1:*:table/mm_bookings"]},
     {"Effect":"Allow","Action":"sns:Publish","Resource":"<SNS_TOPIC_ARN>"}
   ]}
   ```
   Replace `*` account id / topic ARN with yours. Name role `movie-magic-ec2-role`.
3. 📸 Screenshot role + policy JSON (Deliverable #4).

### EC2 instance
1. Console → **EC2** → Launch instance: Name `movie-magic`, Amazon Linux 2023, **t2.micro**, Create new key pair (`movie-key`) → **Download .pem NOW** (only chance).
2. IAM instance profile: select `movie-magic-ec2-role`.
3. Security group (this is the "Analyze" objective — only open what's needed):
   - `22/TCP` SSH — source: My IP only
   - `80/TCP` HTTP — source: 0.0.0.0/0 (public website via Nginx)
   - No 5000 (Flask/Gunicorn stays private behind Nginx — better security story for viva)
4. Launch → wait running → copy Public IPv4. 📸 Screenshot instance + security group rules.

## Milestone 5 — Deploy on EC2 (Week 2)
SSH in (PowerShell): `ssh -i movie-key.pem ec2-user@<PUBLIC_IP>`
```bash
sudo dnf install -y git python3-pip nginx
git clone https://github.com/<your-user>/movie-magic.git   # push this folder to GitHub first (Deliverable #1)
cd movie-magic && pip3 install -r requirements.txt
cp .env.example .env   # paste SNS_TOPIC_ARN, set SECRET_KEY
# production server (Gunicorn) — test first:
gunicorn -w 2 -b 127.0.0.1:5000 app:app
```
Keep it as a service so it survives logout/reboot:
```bash
sudo tee /etc/systemd/system/movie-magic.service >/dev/null <<'EOF'
[Unit]
Description=Movie Magic Flask app
After=network.target
[Service]
User=ec2-user
WorkingDirectory=/home/ec2-user/movie-magic
ExecStart=/usr/local/bin/gunicorn -w 2 -b 127.0.0.1:5000 app:app
EnvironmentFile=/home/ec2-user/movie-magic/.env
Restart=always
[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload && sudo systemctl enable --now movie-magic
```
Nginx reverse proxy (port 80 → Gunicorn 5000):
```bash
sudo tee /etc/nginx/conf.d/movie-magic.conf >/dev/null <<'EOF'
server {
    listen 80;
    server_name _;
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
EOF
sudo nginx -t && sudo systemctl restart nginx
```
Open `http://<PUBLIC_IP>` — live app. 📸 Screenshots of home, movie, seat map (Deliverable #5). Note: no AWS keys on EC2 — IAM role supplies credentials automatically (that's the security point vs hardcoding keys).

## Milestone 6 — Testing & documentation (Week 2)
Test end-to-end and record results in a table (Deliverable #6):
| # | Test | Expected | Result |
|---|------|----------|--------|
| 1 | Register new user | Account created in mm_users | |
| 2 | Login wrong/right password | Reject / dashboard | |
| 3 | Search by title/genre/location | Filtered movies | |
| 4 | Book 2 seats | Booking in mm_bookings, seats become unavailable | |
| 5 | Double-book same seat | Rejected with conflict message | |
| 6 | SNS email | Confirmation email received | |
| 7 | Bookings persistence | Survives app restart (DynamoDB) | |

Monitoring: Console → **CloudWatch** → Logs → `/aws/ec2/...` / EC2 metrics (CPU, network). 📸 Screenshot dashboard + metrics graph showing traffic during your tests. App logs: `journalctl -u movie-magic -f`.

## Architecture (for report + viva)
Browser → Nginx (80) → Gunicorn/Flask on EC2 → boto3 + IAM role → DynamoDB (users/movies/bookings) and SNS topic → email subscription. Data flow: booking POST → validate seats vs DynamoDB → PutItem booking → sns.publish → email. Security: SG least ports, IAM least actions, password hashed (Werkzeug), no keys in code.

## Deliverables checklist (upload in portal)
1. GitHub repo link (Flask source) — Week 1
2. DynamoDB screenshots (tables + sample items) — Week 1
3. SNS screenshots (topic, confirmed subscription, received email) — Week 1
4. IAM role policy + EC2 + security group screenshots — Week 2
5. Live public URL/IP + page screenshots — Week 2
6. Testing report PDF + this guide + architecture diagram + demo video — Week 2

⚠️ Cost guard: after demo, **Stop** the EC2 instance (don't terminate if you still need it). t2.micro free-tier = 750 hrs/month only for first 12 months of a *new* account; stopped instances cost $0. DynamoDB/SNS at this volume ≈ $0.
