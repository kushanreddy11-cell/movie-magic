# Movie Magic: Smart Movie Ticket Booking System

Cloud-based movie ticket booking web app — Flask + boto3 on Amazon EC2, DynamoDB storage,
SNS booking-confirmation emails, IAM least-privilege role. Gunicorn + Nginx in production.

## Features
- Register / login (hashed passwords, session auth)
- Search & filter movies by title, genre, location
- Interactive seat map (10×10) with real-time availability from DynamoDB
- Booking with double-booking protection → SNS confirmation email
- Booking history page

## Architecture
Browser → Nginx (port 80) → Gunicorn/Flask (EC2) → IAM role → DynamoDB (`mm_users`, `mm_movies`, `mm_bookings`) + SNS topic → email

## Run locally
```bash
pip install -r requirements.txt
python app.py        # http://localhost:5000
```
Without AWS credentials it runs in LOCAL mode with sample data; with AWS configured
(`aws configure`, region ap-south-1) it connects to DynamoDB automatically.
Copy `.env.example` to `.env` and set `SNS_TOPIC_ARN` after running `python setup_aws.py`.

## AWS setup
See [DEPLOY.md](DEPLOY.md) — step-by-step for DynamoDB, SNS, IAM role, EC2, Gunicorn/Nginx, testing.

Team: Kushan Kumar Reddy (Leader), Kiran Kumar Pottipati, Karthik Yerragolla, Kalpana R.
