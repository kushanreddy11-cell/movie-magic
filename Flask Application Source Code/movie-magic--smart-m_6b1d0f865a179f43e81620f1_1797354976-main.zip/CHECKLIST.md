# Movie Magic — Team Checklist (screenshot 📸 = deliverable evidence)

Region everywhere: **ap-south-1 (Mumbai)**

## Week 1
- [ ] Install Python 3.12 + Git on your laptop; `pip install -r requirements.txt`; `python app.py` → test register/login/search/seat-book locally (LOCAL mode)
- [ ] Create GitHub repo `movie-magic`, push this folder (Deliverable #1)
- [ ] AWS: DynamoDB create `mm_users` (email), `mm_movies` (movie_id), `mm_bookings` (booking_id), Pay-per-request 📸
- [ ] `aws configure` (region ap-south-1) → `python setup_aws.py` → seeds movies + SNS topic, prints ARN
- [ ] `.env`: paste SNS_TOPIC_ARN; restart app → "Connected to DynamoDB"; register user → verify item in DynamoDB 📸
- [ ] SNS: topic `movie-magic-bookings` → email subscription → Confirm in inbox 📸; make a booking → confirmation email arrives 📸

## Week 2
- [ ] IAM: role `movie-magic-ec2-role` (EC2 service) + least-privilege policy (DynamoDB Get/Put/Scan + SNS Publish only) 📸
- [ ] EC2: t2.micro, Amazon Linux 2023, key pair `movie-key` (download .pem!), attach IAM role, SG: 22 (My IP) + 80 (0.0.0.0/0) 📸
- [ ] SSH in, clone repo, install deps, create systemd service + Nginx proxy (see DEPLOY.md) → open http://PUBLIC_IP 📸
- [ ] End-to-end tests (table in DEPLOY.md) + CloudWatch logs/metrics screenshots 📸
- [ ] Final report: architecture diagram + test table + screenshots + demo video; upload all 6 deliverables in portal
- [ ] ⚠️ After demo: STOP EC2 instance (cost guard)

## Division of work (4 members)
- Leader (Kushan): EC2 + IAM + deployment + GitHub
- Member 2: DynamoDB tables + seed data + verification screenshots
- Member 3: SNS topic/subscription/email testing
- Member 4: Testing report, CloudWatch, documentation/video
Swap as needed — the app code is already written, your job is AWS setup + evidence.
